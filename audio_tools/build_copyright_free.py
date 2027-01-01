"""Generate 100% original, zero-copyright BG music loops and viral Shorts SFX.

All audio here is procedurally synthesized in-house (NumPy + SciPy DSP + FFmpeg) with zero
third-party samples or copyrighted recordings, making every file 100% safe for monetized
YouTube Shorts, TikTok, and Instagram Reels.

Run:
    python audio_tools/build_copyright_free.py
"""
import os
import subprocess
import numpy as np
import soundfile as sf
from scipy.signal import butter, sosfilt

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_DIR = os.path.join(ROOT, "sound effects and songs")
SFX_DIR = os.path.join(OUT_DIR, "sound effect", "copyright_free")
MUSIC_DIR = os.path.join(OUT_DIR, "songs")
SR = 48000


def _lp(x, hz):
    sos = butter(4, min(hz, SR * 0.45) / (SR / 2), btype="low", output="sos")
    return sosfilt(sos, x)


def _hp(x, hz):
    sos = butter(2, max(20.0, hz) / (SR / 2), btype="high", output="sos")
    return sosfilt(sos, x)


def _bp(x, lo, hi):
    return _lp(_hp(x, lo), hi)


def _reverb(x, rt60=0.35, wet=0.18, seed=11):
    rng = np.random.RandomState(seed)
    n_ir = int(rt60 * SR)
    t = np.arange(n_ir) / SR
    ir = rng.randn(n_ir) * np.exp(-6.9 * t / rt60)
    ir = _lp(ir, 4200)
    ir[0] += 1.0
    # FFT convolution via numpy
    L = len(x) + len(ir) - 1
    n_fft = 1 << (L - 1).bit_length()
    y = np.fft.irfft(np.fft.rfft(x, n_fft) * np.fft.rfft(ir, n_fft), n_fft)[:len(x)]
    return (1.0 - wet) * x + wet * y / (np.max(np.abs(ir)) + 1e-9)


def _midi_hz(m):
    return 440.0 * (2.0 ** ((m - 69) / 12.0))


def _place(buf, sig, t_sec, gain=1.0):
    i = int(round(t_sec * SR))
    if i < 0:
        sig = sig[-i:]
        i = 0
    if i >= len(buf) or len(sig) == 0:
        return
    m = min(len(sig), len(buf) - i)
    buf[i:i + m] += sig[:m] * gain


def _env_perc(n, att_s=0.004, dec_s=0.18):
    t = np.arange(n) / SR
    return np.minimum(1.0, t / max(1e-4, att_s)) * np.exp(-t / max(1e-4, dec_s))


# ---- Drums & Instruments
def _kick(dur=0.28, f0=145.0, f1=44.0, drive=1.8):
    n = int(dur * SR)
    t = np.arange(n) / SR
    freq = f1 + (f0 - f1) * np.exp(-t / 0.028)
    ph = 2 * np.pi * np.cumsum(freq) / SR
    body = np.sin(ph) * np.exp(-t / 0.11)
    click = _lp(np.random.RandomState(3).randn(n), 2800) * np.exp(-t / 0.006) * 0.45
    return np.tanh((body + click) * drive) * 0.85


def _snare(dur=0.18, tight=1.0, seed=5):
    n = int(dur * SR)
    t = np.arange(n) / SR
    nz = _bp(np.random.RandomState(seed).randn(n), 900, 7500) * np.exp(-t / (0.065 / tight))
    tone = np.sin(2 * np.pi * 185 * t * np.exp(-t / 0.04)) * np.exp(-t / 0.04) * 0.6
    return np.tanh((nz + tone) * 1.4) * 0.7


def _hat(dur=0.06, open_hat=False, seed=9):
    n = int(dur * SR)
    t = np.arange(n) / SR
    nz = _hp(np.random.RandomState(seed).randn(n), 5500)
    dec = 0.055 if open_hat else 0.016
    return nz * np.exp(-t / dec) * 0.45


def _pluck(midi, dur=0.35, bright=2800):
    f = _midi_hz(midi)
    n = int(dur * SR)
    t = np.arange(n) / SR
    # Harmonic rich pluck filtered down over time
    sig = (
        1.0 * np.sin(2 * np.pi * f * t)
        + 0.55 * np.sin(2 * np.pi * 2 * f * t) * np.exp(-t / 0.10)
        + 0.30 * np.sin(2 * np.pi * 3 * f * t) * np.exp(-t / 0.06)
        + 0.18 * np.sin(2 * np.pi * 4 * f * t) * np.exp(-t / 0.04)
    )
    return _lp(sig, bright) * _env_perc(n, 0.003, dur * 0.42) * 0.5


def _epiano(midi, dur=0.8):
    f = _midi_hz(midi)
    n = int(dur * SR)
    t = np.arange(n) / SR
    mod = np.sin(2 * np.pi * f * 2.0 * t) * 1.4 * np.exp(-t / 0.25)
    sig = np.sin(2 * np.pi * f * t + mod) + 0.25 * np.sin(2 * np.pi * f * 0.5 * t)
    fade_out = np.linspace(1, 0, min(n, int(0.05 * SR)))
    env = np.minimum(1.0, t / 0.012) * np.exp(-t / (dur * 0.85))
    env[-len(fade_out):] *= fade_out
    return sig * env * 0.32


def _bell_fm(midi, dur=0.75, mod_ratio=2.41):
    f = _midi_hz(midi)
    n = int(dur * SR)
    t = np.arange(n) / SR
    mod = np.sin(2 * np.pi * f * mod_ratio * t) * 2.6 * np.exp(-t / 0.18)
    sig = np.sin(2 * np.pi * f * t + mod) * np.exp(-t / (dur * 0.38))
    return sig * 0.45


def _sub808(midi, dur=0.45, drive=1.6):
    f = _midi_hz(midi)
    n = int(dur * SR)
    t = np.arange(n) / SR
    pitch_drop = 1.0 + 1.2 * np.exp(-t / 0.025)
    ph = 2 * np.pi * np.cumsum(f * pitch_drop) / SR
    sig = np.tanh(np.sin(ph) * drive) * np.minimum(1.0, t / 0.005) * np.exp(-t / (dur * 0.65))
    return _lp(sig, 320) * 0.75


def _cowbell(midi, dur=0.22):
    f = _midi_hz(midi)
    n = int(dur * SR)
    t = np.arange(n) / SR
    # Classic phonk-like metallic fifth/detuned pulse filtered smoothly
    s = np.sign(np.sin(2 * np.pi * f * t)) + 0.65 * np.sign(np.sin(2 * np.pi * f * 1.498 * t))
    return _bp(s, 450, 3400) * _env_perc(n, 0.002, 0.085) * 0.42


def _save_master(path_wav, x, make_mp3=False, target_peak=0.88):
    x = np.nan_to_num(x)
    x = _hp(x, 28.0)
    mx = np.max(np.abs(x)) + 1e-9
    x = np.tanh((x / mx) * 1.15)
    x = x / (np.max(np.abs(x)) + 1e-9) * target_peak
    os.makedirs(os.path.dirname(path_wav), exist_ok=True)
    sf.write(path_wav, x.astype(np.float32), SR)
    if make_mp3:
        mp3 = os.path.splitext(path_wav)[0] + ".mp3"
        subprocess.run(
            ["ffmpeg", "-v", "error", "-y", "-i", path_wav, "-b:a", "192k", mp3],
            check=True,
        )
        os.remove(path_wav)
        return mp3
    return path_wav


# ==============================================================================
# 1. 100% ORIGINAL COPYRIGHT-FREE VIRAL SFX
# ==============================================================================
def build_sfx():
    # 1. vine_boom: chest-punching sub boom + filtered dark decay
    t = np.arange(int(1.45 * SR)) / SR
    f_sweep = 40.0 + 130.0 * np.exp(-t / 0.032)
    ph = 2 * np.pi * np.cumsum(f_sweep) / SR
    sub = np.tanh(np.sin(ph) * 2.5) * np.exp(-t / 0.36)
    thump = _lp(np.random.RandomState(1).randn(len(t)), 900) * np.exp(-t / 0.025) * 0.7
    _save_master(os.path.join(SFX_DIR, "vine_boom.wav"), _reverb(sub + thump, 0.45, 0.12), target_peak=0.95)

    # 2. blast: shockwave impact + crunchy mid + sweeping air burst
    n = int(1.25 * SR); t = np.arange(n) / SR; rng = np.random.RandomState(2)
    boom = np.tanh(np.sin(2 * np.pi * np.cumsum(38 + 190 * np.exp(-t / 0.025)) / SR) * 2.8) * np.exp(-t / 0.28)
    crack = _bp(rng.randn(n), 300, 5200) * np.exp(-t / 0.09) * 1.1
    tail = _lp(rng.randn(n), 1400) * np.exp(-t / 0.38) * 0.65
    _save_master(os.path.join(SFX_DIR, "blast.wav"), boom + crack + tail, target_peak=0.95)

    # 3. rumble: seismic earth tremor + gritty low rock texture
    n = int(2.0 * SR); t = np.arange(n) / SR; rng = np.random.RandomState(3)
    trem = np.tanh((_lp(rng.randn(n), 140) * 3.5 + 0.6 * np.sin(2 * np.pi * 46 * t)) * (0.65 + 0.35 * np.sin(2 * np.pi * 11 * t)))
    grit = _bp(rng.randn(n), 180, 900) * (0.5 + 0.5 * np.sin(2 * np.pi * 17 * t)) * 0.25
    env = np.minimum(1.0, t / 0.08) * np.exp(-t / 1.45)
    _save_master(os.path.join(SFX_DIR, "rumble.wav"), (trem + grit) * env, target_peak=0.92)

    # 4. sad_trombone: classic descending wah-wah-waaaah comedic brass
    notes = [(62, 0.00, 0.30), (61, 0.34, 0.30), (60, 0.68, 0.30), (59, 1.02, 0.85)]
    buf = np.zeros(int(2.0 * SR))
    for i, (m, ts, d) in enumerate(notes):
        nn = int(d * SR); tt = np.arange(nn) / SR
        f0 = _midi_hz(m)
        vib = 1.0 + (0.022 * np.sin(2 * np.pi * 6.5 * tt) if i == 3 else 0.0)
        glide = (1.0 - 0.04 * (tt / d)) if i == 3 else 1.0
        ff = f0 * vib * glide
        saw = sum(np.sin(2 * np.pi * h * np.cumsum(ff) / SR) / (h ** 0.9) for h in range(1, 9))
        # "wah" resonant cutoff sweep
        wah = _bp(saw, 220, 1400) * (0.6 + 0.4 * np.sin(np.pi * tt / d))
        env = np.minimum(1.0, tt / 0.025) * np.minimum(1.0, (d - tt) / 0.06)
        _place(buf, wah * env, ts)
    _save_master(os.path.join(SFX_DIR, "sad_trombone.wav"), _reverb(buf, 0.30, 0.14), target_peak=0.90)

    # 5. doom_bell: dark church/clock gong
    n = int(1.9 * SR); t = np.arange(n) / SR
    partials = [(110, 1.0, 0.85), (220, 0.65, 0.60), (262, 0.50, 0.45), (330, 0.38, 0.35), (496, 0.25, 0.22)]
    gong = sum(a * np.sin(2 * np.pi * f * t) * np.exp(-t / dec) for f, a, dec in partials)
    _save_master(os.path.join(SFX_DIR, "doom_bell.wav"), _reverb(np.tanh(gong * 1.4), 0.75, 0.28), target_peak=0.90)

    # 6. tick_beep: crisp countdown timer blip
    n = int(0.18 * SR); t = np.arange(n) / SR
    b = (np.sin(2 * np.pi * 1480 * t) + 0.35 * np.sin(2 * np.pi * 2960 * t)) * _env_perc(n, 0.002, 0.055)
    _save_master(os.path.join(SFX_DIR, "tick_beep.wav"), b, target_peak=0.88)

    # 7. alarm_neg: urgent double-drop fail buzzer
    buf = np.zeros(int(0.8 * SR))
    for i, hz in enumerate((420.0, 290.0)):
        nn = int(0.28 * SR); tt = np.arange(nn) / SR
        s = _lp(np.sign(np.sin(2 * np.pi * hz * tt)) + 0.5 * np.sin(2 * np.pi * hz * 1.41 * tt), 2200)
        _place(buf, s * np.minimum(1.0, tt / 0.006) * np.minimum(1.0, (0.28 - tt) / 0.04), i * 0.26)
    _save_master(os.path.join(SFX_DIR, "alarm_neg.wav"), buf, target_peak=0.90)

    # 8. hype_horn: original punchy brass hype stabs (safe comedic/hype alternative)
    buf = np.zeros(int(0.95 * SR))
    for ts, d in ((0.0, 0.14), (0.16, 0.14), (0.33, 0.45)):
        nn = int(d * SR); tt = np.arange(nn) / SR
        h = sum((np.sin(2 * np.pi * 466.16 * k * tt) + 0.7 * np.sin(2 * np.pi * 469.0 * k * tt)) / k for k in range(1, 7))
        _place(buf, _bp(h, 280, 4800) * np.minimum(1.0, tt / 0.008) * np.exp(-tt / (d * 1.4)), ts)
    _save_master(os.path.join(SFX_DIR, "hype_horn.wav"), _reverb(buf, 0.30, 0.18), target_peak=0.90)

    # 9. record_scratch: tight vinyl-zip freeze sound
    n = int(0.42 * SR); t = np.arange(n) / SR
    f = 950 * np.exp(-t / 0.12) + 180 * np.sin(2 * np.pi * 16 * t)
    s = np.tanh(np.sin(2 * np.pi * np.cumsum(f) / SR) * 2.2) + 0.35 * _bp(np.random.RandomState(8).randn(n), 800, 4200)
    _save_master(os.path.join(SFX_DIR, "record_scratch.wav"), s * _env_perc(n, 0.004, 0.14), target_peak=0.88)

    # 10. snap: crispy finger snap
    n = int(0.22 * SR); t = np.arange(n) / SR
    s = _bp(np.random.RandomState(12).randn(n), 1400, 6200) * np.exp(-t / 0.015) + np.sin(2 * np.pi * 2450 * t) * np.exp(-t / 0.012) * 0.7
    _save_master(os.path.join(SFX_DIR, "snap.wav"), _reverb(s, 0.22, 0.16), target_peak=0.88)

    # 11. bone_break: crisp multi-transient crack
    buf = np.zeros(int(0.42 * SR)); rng = np.random.RandomState(14)
    for dt in (0.0, 0.032, 0.058):
        nn = int(0.08 * SR); tt = np.arange(nn) / SR
        c = _bp(rng.randn(nn), 700, 6800) * np.exp(-tt / 0.012) + np.sin(2 * np.pi * 920 * tt * np.exp(-tt / 0.02)) * np.exp(-tt / 0.015)
        _place(buf, c, dt)
    _save_master(os.path.join(SFX_DIR, "bone_break.wav"), buf, target_peak=0.92)

    # 12. gasp: quick startled breath inhale + resonant sting
    n = int(0.50 * SR); t = np.arange(n) / SR
    inhale = _bp(np.random.RandomState(16).randn(n), 600, 3200) * (np.maximum(0.0, np.sin(np.pi * t / 0.50)) ** 0.7)
    _save_master(os.path.join(SFX_DIR, "gasp.wav"), _reverb(inhale, 0.2, 0.12), target_peak=0.85)


# ==============================================================================
# 2. 100% ORIGINAL COPYRIGHT-FREE MOOD MUSIC LOOPS
# ==============================================================================
def build_music():
    # Track 1: sneaky_quirk (120 BPM, 16 bars = 32s, playful pizzicato mystery)
    bpm = 120.0; beat = 60.0 / bpm; bars = 16; dur = bars * 4 * beat
    buf = np.zeros(int(round(dur * SR)))
    bass_pat = [48, None, 55, None, 51, None, 55, 54, 48, None, 55, None, 53, None, 51, 50]
    lead_pat = [72, 75, 79, None, 78, 75, 72, None, 72, 74, 75, 79, 84, None, 79, None]
    for step in range(bars * 8):
        t = step * (beat / 2)
        b = bass_pat[step % len(bass_pat)]
        if b:
            _place(buf, _pluck(b, 0.34, 1100), t, 0.85)
        l = lead_pat[step % len(lead_pat)]
        if l:
            _place(buf, _pluck(l + (12 if (step // 32) % 2 else 0), 0.26, 3600), t, 0.52)
        if step % 2 == 0:
            _place(buf, _hat(open_hat=(step % 8 == 6)), t, 0.24)
        if step % 4 == 2:
            _place(buf, _snare(0.12, tight=1.6), t, 0.32)
        if step % 4 == 0:
            _place(buf, _kick(0.18, 120, 52, 1.2), t, 0.42)
    _save_master(os.path.join(MUSIC_DIR, "shxeesh_sneaky_quirk.wav"), _reverb(buf, 0.32, 0.16), make_mp3=True)

    # Track 2: tense_horror (126 BPM, 16 bars = ~30.5s, moody 808 + dark bells + tick)
    bpm = 126.0; beat = 60.0 / bpm; bars = 16; dur = bars * 4 * beat
    buf = np.zeros(int(round(dur * SR)))
    roots = [45, 45, 48, 44]  # Am -> C -> G# tension
    for bar in range(bars):
        tb = bar * 4 * beat
        rt = roots[bar % 4]
        _place(buf, _epiano(rt + 12, 4 * beat * 0.95), tb, 0.48)
        _place(buf, _epiano(rt + 19, 4 * beat * 0.95), tb, 0.35)
        for s in range(8):
            ts = tb + s * (beat / 2)
            _place(buf, _hat(open_hat=False), ts, 0.22 if s % 2 else 0.35)
            if s in (0, 3, 6):
                _place(buf, _sub808(rt, 0.42, 1.8), ts, 0.72)
            if s in (0, 4):
                _place(buf, _kick(0.24, 130, 42, 1.7), ts, 0.65)
            if s == 4:
                _place(buf, _snare(0.16, tight=1.4), ts, 0.45)
        _place(buf, _bell_fm(rt + 36 if bar % 2 == 0 else rt + 31, 0.9), tb + (2 * beat if bar % 2 else 0), 0.36)
    _save_master(os.path.join(MUSIC_DIR, "shxeesh_tense_horror.wav"), _reverb(buf, 0.48, 0.22), make_mp3=True)

    # Track 3: hype_phonk (138 BPM, 16 bars = ~27.8s, cowbell melody + punchy 808)
    bpm = 138.0; beat = 60.0 / bpm; bars = 16; dur = bars * 4 * beat
    buf = np.zeros(int(round(dur * SR)))
    hook = [64, None, 67, None, 71, 67, 64, None, 67, None, 72, None, 71, 67, 64, 62]
    for bar in range(bars):
        tb = bar * 4 * beat
        rt = 40 if bar % 4 < 3 else 43
        for s in range(8):
            ts = tb + s * (beat / 2)
            h = hook[(bar * 8 + s) % len(hook)]
            if h:
                _place(buf, _cowbell(h, 0.22), ts, 0.56)
            _place(buf, _hat(), ts, 0.28)
            if s in (0, 3, 5):
                _place(buf, _kick(0.24, 155, 44, 2.0), ts, 0.80)
                _place(buf, _sub808(rt, 0.38, 2.1), ts, 0.82)
            if s in (2, 6):
                _place(buf, _snare(0.15, tight=1.5), ts, 0.55)
    _save_master(os.path.join(MUSIC_DIR, "shxeesh_hype_phonk.wav"), _reverb(buf, 0.28, 0.14), make_mp3=True)

    # Track 4: comedy_chase (144 BPM, 16 bars = ~26.7s, bouncy chaotic pursuit)
    bpm = 144.0; beat = 60.0 / bpm; bars = 16; dur = bars * 4 * beat
    buf = np.zeros(int(round(dur * SR)))
    notes = [60, 64, 67, 72, 71, 67, 64, 62]
    for step in range(bars * 8):
        t = step * (beat / 2)
        n0 = notes[step % len(notes)] + (2 if (step // 16) % 2 else 0)
        _place(buf, _pluck(n0, 0.18, 4200), t, 0.58)
        if step % 2 == 0:
            _place(buf, _pluck(n0 - 24, 0.22, 950), t, 0.72)
            _place(buf, _kick(0.18, 130, 50, 1.4), t, 0.55)
        else:
            _place(buf, _hat(), t, 0.32)
        if step % 4 == 2:
            _place(buf, _snare(0.12, tight=1.8), t, 0.45)
    _save_master(os.path.join(MUSIC_DIR, "shxeesh_comedy_chase.wav"), _reverb(buf, 0.24, 0.12), make_mp3=True)

    # Track 5: dreamy_twist (104 BPM, 12 bars = ~27.7s, warm electric piano & shimmer)
    bpm = 104.0; beat = 60.0 / bpm; bars = 12; dur = bars * 4 * beat
    buf = np.zeros(int(round(dur * SR)))
    chords = [
        [60, 64, 67, 71],  # Cmaj7
        [57, 60, 64, 67],  # Am7
        [53, 57, 60, 64],  # Fmaj7
        [55, 59, 62, 67],  # G6
    ]
    for bar in range(bars):
        tb = bar * 4 * beat
        ch = chords[bar % 4]
        for m in ch:
            _place(buf, _epiano(m, 3.8 * beat), tb, 0.35)
        _place(buf, _sub808(ch[0] - 12, 1.6 * beat, 1.1), tb, 0.55)
        _place(buf, _bell_fm(ch[3] + 12, 1.1), tb + 2 * beat, 0.28)
        for s in range(8):
            ts = tb + s * (beat / 2)
            if s % 4 == 0:
                _place(buf, _kick(0.22, 110, 48, 1.1), ts, 0.45)
            if s == 4:
                _place(buf, _hat(open_hat=True), ts, 0.18)
    _save_master(os.path.join(MUSIC_DIR, "shxeesh_dreamy_twist.wav"), _reverb(buf, 0.55, 0.24), make_mp3=True)


def write_license():
    md = """# 100% Original Copyright-Free Audio Pack (shxeesh)

Every music loop in `songs/` and every sound effect in `sound effect/copyright_free/` was
100% procedurally synthesized in-house using `audio_tools/build_copyright_free.py` (NumPy + SciPy + FFmpeg).

- **Zero copyrighted recordings, zero third-party samples, zero attribution required.**
- **100% safe for commercial monetization** on YouTube Shorts, TikTok, and Instagram Reels.
"""
    os.makedirs(MUSIC_DIR, exist_ok=True)
    open(os.path.join(MUSIC_DIR, "README_LICENSE.md"), "w", encoding="utf8").write(md)


if __name__ == "__main__":
    build_sfx()
    build_music()
    write_license()
    print("BUILT copyright-free sfx:", sorted(os.listdir(SFX_DIR)))
    print("BUILT copyright-free music:", sorted(os.listdir(MUSIC_DIR)))
