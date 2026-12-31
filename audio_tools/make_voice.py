"""Make the narration for a video: <clip>/audio/vo_raw.(mp3|wav), from the clip's script.txt.

    python audio_tools/make_voice.py <clip_dir>                 use the voice picked in settings.json
    python audio_tools/make_voice.py <clip_dir> --provider kokoro --voice am_puck
    python audio_tools/make_voice.py --list [provider]          show some voices you can pick

Three ways to make the voice (pick one in settings.json -> "voice" -> "provider"):

    edge        FREE. Microsoft's online voices (no account, no key). Needs internet.     (default)
    kokoro      FREE. Runs on your own computer, works offline. Downloads ~340 MB the first time.
    elevenlabs  The best voices. Needs an ElevenLabs key in keys.env (free plan: about 10 minutes a month).

If the picked one fails, the free ones are tried next, so you always get a voice.
"""
import argparse
import asyncio
import json
import os
import sys
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import settings  # noqa: E402

DEFAULT_VOICE = {"edge": "en-US-AndrewNeural", "kokoro": "am_puck", "elevenlabs": "TX3LPaxmHKxFdv7VOQHJ"}
SOME_VOICES = {
    "edge": ["en-US-AndrewNeural (young man, default)", "en-US-BrianNeural (relaxed man)",
             "en-US-ChristopherNeural (deep man)", "en-US-EricNeural (bright man)", "en-US-AvaNeural (young woman)",
             "en-US-JennyNeural (friendly woman)", "en-US-AnaNeural (kid girl)", "en-GB-RyanNeural (British man)",
             "...all of them: python -m edge_tts --list-voices"],
    "kokoro": ["am_puck (young man, default)", "am_michael (man)", "am_adam (deep man)", "am_echo (man)",
               "af_heart (woman)", "af_bella (woman)", "af_nicole (soft woman)", "bm_george (British man)"],
    "elevenlabs": ["TX3LPaxmHKxFdv7VOQHJ (Liam, default)", "pNInz6obpgDQGcFmaJgB (Adam)",
                   "ErXwobaYiN019PkySvjV (Antoni)", "...or paste any voice id from elevenlabs.io/app/voice-library"],
}
KOKORO_DIR = os.path.join(ROOT, ".cache", "kokoro")
KOKORO_FILES = {
    "kokoro-v1.0.onnx": "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/kokoro-v1.0.onnx",
    "voices-v1.0.bin": "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/voices-v1.0.bin",
}


def edge(text, voice, speed, out_dir, pitch="+0Hz"):
    import edge_tts
    rate = "%+d%%" % round((speed - 1.0) * 100)
    path = os.path.join(out_dir, "vo_raw.mp3")
    asyncio.run(edge_tts.Communicate(text, voice, rate=rate, pitch=pitch).save(path))
    if os.path.getsize(path) < 2000:
        raise RuntimeError("Microsoft sent back an empty voice file")
    return path


def kokoro_ready():
    return all(os.path.exists(os.path.join(KOKORO_DIR, f)) for f in KOKORO_FILES)


def kokoro_download():
    os.makedirs(KOKORO_DIR, exist_ok=True)
    for name, url in KOKORO_FILES.items():
        dst = os.path.join(KOKORO_DIR, name)
        if not os.path.exists(dst):
            print("downloading the free Kokoro voice model (%s, one time only)..." % name)
            urllib.request.urlretrieve(url, dst + ".part")
            os.replace(dst + ".part", dst)


def _pitch_shift(path, semitones):
    """Shift pitch by `semitones` without changing speed (via ffmpeg asetrate + atempo)."""
    if not semitones:
        return path
    import subprocess
    import wave
    with wave.open(path, "rb") as w:
        sr = w.getframerate()
    r = 2.0 ** (float(semitones) / 12.0)
    # Chain atempo if needed (each stage must be in 0.5..2.0)
    inv, tempos = 1.0 / r, []
    while inv < 0.5:
        tempos.append("atempo=0.5"); inv *= 2.0
    while inv > 2.0:
        tempos.append("atempo=2.0"); inv /= 2.0
    tempos.append("atempo=%.6f" % inv)
    af = "asetrate=%d*%.6f,aresample=%d,%s" % (sr, r, sr, ",".join(tempos))
    tmp = path + ".pitched.wav"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", path, "-af", af, "-ar", str(sr), "-ac", "1", tmp], check=True)
    os.replace(tmp, path)
    return path


def _resolve_kokoro_style(tts, voice_spec):
    """Resolve a Kokoro voice ID, 'mix:va:vb:wa', or 'mix:va:wa,vb:wb,...' weighted blend."""
    s = str(voice_spec)
    if s.startswith("mix:") and "," in s:
        acc = None
        for item in s[4:].split(","):
            vn, wt = item.split(":", 1)
            emb = tts.get_voice_style(vn.strip()) * float(wt)
            acc = emb if acc is None else (acc + emb)
        return acc
    if s.startswith("mix:"):
        _, va, vb, wa = s.split(":", 3)
        w = float(wa)
        return tts.get_voice_style(va) * w + tts.get_voice_style(vb) * (1.0 - w)
    return voice_spec


def normalize_tts_text(text):
    """Normalize custom channel names in ANY context so shxeesh always pronounces smoothly as one word 'sheesh'."""
    import re
    return re.sub(r"shxeesh", "sheesh", str(text), flags=re.I)


def _warm_close_mic_eq(path, deep_seductive=False):
    """Warm close-mic studio filter for calm/seductive female dialogue (smooth lows, tame harsh sibilance)."""
    import subprocess
    tmp = path + ".warm.wav"
    if deep_seductive:
        af = ("highpass=f=75,equalizer=f=185:t=q:w=1.1:g=3.2,"
              "equalizer=f=2900:t=q:w=1.4:g=-1.6,equalizer=f=6000:t=q:w=1.5:g=-3.0")
    else:
        af = "equalizer=f=220:t=q:w=1.2:g=2.4,equalizer=f=5800:t=q:w=1.5:g=-2.2,highpass=f=85"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", path, "-af", af, tmp], check=True)
    os.replace(tmp, path)
    return path


_FEMALE_SPEAKERS = {"mia", "zoe", "lily", "mom", "grandma", "female", "girl", "crush", "princess", "seductive"}
_HERO_SPEAKERS = {"shxeesh", "harish", "hero"}


def _role_for_speaker(sp):
    s = str(sp or "narrator").lower().strip()
    if s in _FEMALE_SPEAKERS:
        return "female"
    if s in _HERO_SPEAKERS:
        return "hero"
    return "narrator"


def _kokoro_tts_instance():
    from kokoro_onnx import Kokoro
    kokoro_download()
    return Kokoro(os.path.join(KOKORO_DIR, "kokoro-v1.0.onnx"), os.path.join(KOKORO_DIR, "voices-v1.0.bin"))


def _kokoro_synth_one(tts, text, voice_spec, speed, out_wav, pitch_st=0.0, warm_eq=False, deep_seductive=False):
    import numpy as np
    import soundfile as sf
    style = _resolve_kokoro_style(tts, voice_spec)
    spoken = normalize_tts_text(text)
    samples, sr = tts.create(spoken, voice=style, speed=float(speed), lang="en-us")
    sf.write(out_wav, np.asarray(samples, dtype=np.float32), sr)
    _pitch_shift(out_wav, pitch_st)
    if warm_eq:
        _warm_close_mic_eq(out_wav, deep_seductive=deep_seductive)
    return out_wav


def kokoro(text, voice, speed, out_dir, pitch_st=0.0, warm_eq=False):
    tts = _kokoro_tts_instance()
    path = os.path.join(out_dir, "vo_raw.wav")
    return _kokoro_synth_one(tts, text, voice, speed, path, pitch_st=pitch_st, warm_eq=warm_eq)


def elevenlabs(text, voice, speed, out_dir):
    key = settings.key("ELEVENLABS_API_KEY")
    if not key:
        raise RuntimeError("no ELEVENLABS_API_KEY in keys.env")
    req = urllib.request.Request(
        "https://api.elevenlabs.io/v1/text-to-speech/%s" % voice,
        data=json.dumps(dict(text=text, model_id="eleven_multilingual_v2",
                             voice_settings=dict(stability=0.45, similarity_boost=0.8,
                                                 speed=max(0.7, min(1.2, speed))))).encode(),
        headers={"xi-api-key": key, "Content-Type": "application/json", "Accept": "audio/mpeg"})
    path = os.path.join(out_dir, "vo_raw.mp3")
    try:
        data = urllib.request.urlopen(req, timeout=300).read()
    except urllib.error.HTTPError as e:
        raise RuntimeError("ElevenLabs said no (HTTP %d): %s" % (e.code, e.read()[:300].decode("utf8", "replace")))
    open(path, "wb").write(data)
    return path


PROVIDERS = dict(edge=edge, kokoro=kokoro, elevenlabs=elevenlabs)


def _parse_multi_voice(clip, script_text):
    """Detect optional multi-speaker lines via plan.json beats['speaker'] or inline '[speaker: ...]' tags.
    Returns list of (speaker_role, text) or None if single-narrator."""
    import re
    pp = os.path.join(clip, "plan.json")
    if os.path.exists(pp):
        beats = (json.load(open(pp, encoding="utf8")).get("beats") or [])
        if any(b.get("speaker") for b in beats):
            segs = []
            for b in beats:
                sp = str(b.get("speaker") or "narrator").lower().strip()
                tx = str(b.get("text") or "").strip()
                if tx:
                    role = _role_for_speaker(sp)
                    if segs and segs[-1][0] == role:
                        segs[-1] = (role, segs[-1][1] + " " + tx)
                    else:
                        segs.append((role, tx))
            return segs if segs else None
    # Also support [mia: text...], [shxeesh: ...], [harish: ...] inline blocks in script.txt
    if re.search(r"\[(mia|zoe|lily|mom|grandma|female|girl|narrator|shxeesh|harish|hero)\s*:", script_text, re.I):
        parts = re.split(r"(\[(?:mia|zoe|lily|mom|grandma|female|girl|narrator|shxeesh|harish|hero)\s*:[^\]]+\])", script_text, flags=re.I)
        segs = []
        for p in parts:
            p = p.strip()
            if not p:
                continue
            m = re.match(r"^\[([a-z]+)\s*:\s*(.+)\]$", p, flags=re.I | re.S)
            if m:
                sp, tx = m.group(1).lower(), m.group(2).strip()
                role = _role_for_speaker(sp)
            else:
                role, tx = "narrator", p
            if tx:
                if segs and segs[-1][0] == role:
                    segs[-1] = (role, segs[-1][1] + " " + tx)
                else:
                    segs.append((role, tx))
        return segs if segs else None
    return None


def make(clip, provider=None, voice=None, speed=None):
    cfg = settings.load()["voice"]
    provider = provider or cfg.get("provider", "edge")
    speed = float(speed or cfg.get("speed", 1.1))
    text = open(os.path.join(clip, "script.txt"), encoding="utf8").read().strip()
    out_dir = os.path.join(clip, "audio")
    os.makedirs(out_dir, exist_ok=True)
    for old in ("vo_raw.mp3", "vo_raw.wav"):
        if os.path.exists(os.path.join(out_dir, old)):
            os.remove(os.path.join(out_dir, old))

    multi = _parse_multi_voice(clip, text) if provider == "kokoro" else None
    if multi:
        import numpy as np
        import soundfile as sf
        tts = _kokoro_tts_instance()
        male_v = (voice or cfg.get("kokoro_voice") or DEFAULT_VOICE["kokoro"]).split(" ")[0]
        male_st = float(cfg.get("pitch_semitones", 0.0))
        fem_v = str(cfg.get("female_voice", "af_nicole")).split(" ")[0]
        fem_sp = float(cfg.get("female_speed", 0.96))
        fem_st = float(cfg.get("female_pitch_semitones", -0.5))
        fem_eq = bool(cfg.get("female_warm_eq", True))
        fem_deep = bool(cfg.get("female_deep_seductive", True))
        hero_v = str(cfg.get("hero_voice", "mix:am_adam:0.55,am_fenrir:0.45")).split(" ")[0]
        hero_sp = float(cfg.get("hero_speed", 1.12))
        hero_st = float(cfg.get("hero_pitch_semitones", 2.0))
        chunks, target_sr = [], 24000
        tmp_seg = os.path.join(out_dir, "_mv_seg.wav")
        for idx, (role, seg_text) in enumerate(multi):
            if role == "female":
                _kokoro_synth_one(tts, seg_text, fem_v, fem_sp, tmp_seg, pitch_st=fem_st,
                                  warm_eq=fem_eq, deep_seductive=fem_deep)
            elif role == "hero":
                _kokoro_synth_one(tts, seg_text, hero_v, hero_sp, tmp_seg, pitch_st=hero_st, warm_eq=False)
            else:
                _kokoro_synth_one(tts, seg_text, male_v, speed, tmp_seg, pitch_st=male_st, warm_eq=False)
            data, sr = sf.read(tmp_seg, dtype="float32")
            target_sr = sr
            # RMS normalize each speaker turn gently (~0.14) so female lines sit cleanly alongside main narrator
            rms = float(np.sqrt(np.mean(data ** 2) + 1e-9))
            if rms > 1e-4:
                data = np.clip(data * (0.14 / rms), -0.95, 0.95)
            chunks.append(data)
            if idx < len(multi) - 1:
                chunks.append(np.zeros(int(sr * 0.08), dtype=np.float32))
        if os.path.exists(tmp_seg):
            os.remove(tmp_seg)
        path = os.path.join(out_dir, "vo_raw.wav")
        sf.write(path, np.concatenate(chunks), target_sr)
        print("multi-voice made with kokoro (%s + %s, %d turns) -> %s" % (male_v, fem_v, len(multi), path))
        return path

    spoken_single = normalize_tts_text(text)
    order = [provider] + [p for p in ("edge", "kokoro") if p != provider]
    for i, p in enumerate(order):
        v = (voice or cfg.get(p + "_voice")) if i == 0 else cfg.get(p + "_voice")
        v = (v or DEFAULT_VOICE[p]).split(" ")[0]
        try:
            if p == "edge":
                path = edge(spoken_single, v, speed, out_dir, pitch=cfg.get("edge_pitch", "+0Hz"))
            elif p == "kokoro":
                path = kokoro(spoken_single, v, speed, out_dir, pitch_st=float(cfg.get("pitch_semitones", 0.0)))
            else:
                path = PROVIDERS[p](spoken_single, v, speed, out_dir)
            print("voice made with %s (%s) -> %s" % (p, v, path))
            return path
        except Exception as e:  # noqa: BLE001  (try the next free one)
            print("the %s voice did not work: %s" % (p, e))
    sys.exit("No voice could be made. Check your internet, or record yourself and save it as "
             + os.path.join(out_dir, "vo_raw.mp3"))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("clip", nargs="?")
    ap.add_argument("--provider", choices=list(PROVIDERS))
    ap.add_argument("--voice")
    ap.add_argument("--speed", type=float)
    ap.add_argument("--list", nargs="?", const="all")
    a = ap.parse_args()
    if a.list:
        for p, vs in SOME_VOICES.items():
            if a.list in ("all", p):
                print(p + ":")
                for v in vs:
                    print("   " + v)
        return
    if not a.clip:
        ap.error("give the clip folder, e.g. bounce/clips/my_video")
    make(a.clip, a.provider, a.voice, a.speed)


if __name__ == "__main__":
    main()
