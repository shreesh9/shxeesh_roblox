"""After the Blender render: burn flashes + captions, contact sheets, MP4.

Caption look measured on the references (groceries f150, shower f60, at 540x960):
  title  white semibold (Builder Sans-like; we use Segoe UI Variable Semibold Display, tracked -3.5 %), black
         stroke 3 px, faint soft shadow; cap height 22.5 px (4.17 % of width), first baseline at 20 % of height,
         line pitch 39 px, wrapped at 72 % of width. Never animates.
  sub    speaker line "Name: two words": same style at 0.7x cap height, baseline 33.5 px under the title's last
         baseline (or at the single-line position when there is no title). Hard cuts.
  voice  spoken-word caption (slap video): bold grotesk (Arial Bold), white, pop-in 0.78 -> 1.0 in 3 frames
  scream same, red #e8303a
  big    large centre-low text (legacy)
Flash effects (S.effect(t, "flash", color="#ffffff", half=3, peak=1.0)): one full frame at t, then an exponential
fade with a half-life of `half` 30-fps frames (slap f278: 170 -> 157 -> 147 -> 131 ...).
"""
import glob
import math
import os
import subprocess

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
WINF = os.environ.get("WINDIR", r"C:\Windows") + r"\Fonts"
TITLE_FONTS = [(os.path.join(WINF, "SegUIVar.ttf"), "Semibold Display"), (os.path.join(WINF, "seguisb.ttf"), None),
               (os.path.join(ROOT, "assets", "fonts", "Montserrat-800.ttf"), None)]
VOICE_FONTS = [(os.path.join(WINF, "arialbd.ttf"), None)] + TITLE_FONTS
# sizes relative to frame width (W) / height (H), from the 540x960 measurements
STYLES = {
    "title": dict(fonts=TITLE_FONTS, cap=22.5 / 540, base=192.5 / 960, pitch=39 / 960, stroke=3 / 540,
                  track=-0.035, wrap=0.72, color=(255, 255, 255)),
    "sub": dict(fonts=TITLE_FONTS, cap=16.0 / 540, base=226.0 / 960, below=33.5 / 960, pitch=30 / 960,
                stroke=2.6 / 540, track=-0.03, wrap=0.8, color=(255, 255, 255)),
    "voice": dict(fonts=VOICE_FONTS, cap=30.0 / 540, base=228 / 960, pitch=50 / 960, stroke=2.5 / 540, track=0.0,
                  wrap=0.8, color=(255, 255, 255), pop=True),
    "scream": dict(fonts=VOICE_FONTS, cap=34.0 / 540, base=230 / 960, pitch=54 / 960, stroke=2.5 / 540,
                   track=0.0, wrap=0.8, color=(232, 48, 58), pop=True),
    "big": dict(fonts=TITLE_FONTS, cap=30.0 / 540, base=0.64, pitch=56 / 960, stroke=4 / 540, track=-0.02,
                wrap=0.85, color=(255, 255, 255)),
}
# "word": one spoken word at a time, lowercase, rounded heavy (user reference "nobody", 2026-11-18):
# Fredoka Bold, white, thick black stroke, soft drop shadow, pops in.
WORD_FONTS = [(os.path.join(ROOT, "assets", "fonts", "Fredoka-var.ttf"), (700, 100))] + TITLE_FONTS
STYLES["word"] = dict(fonts=WORD_FONTS, cap=34.0 / 540, base=0.61, pitch=56 / 960, stroke=5.0 / 540, track=0.0,
                      wrap=0.9, color=(255, 255, 255), pop=True)
_font_cache = {}


def _setvar(f, var):
    if isinstance(var, (list, tuple)):
        f.set_variation_by_axes(list(var))
    elif var:
        f.set_variation_by_name(var)


def _font(style, cap_px):
    """Font whose capital H is cap_px tall."""
    key = (style, cap_px)
    if key in _font_cache:
        return _font_cache[key]
    for path, var in STYLES[style]["fonts"]:
        if not os.path.exists(path):
            continue
        try:
            f = ImageFont.truetype(path, 100)
            _setvar(f, var)
            b = f.getbbox("H")
            size = max(6, int(round(100 * cap_px / (b[3] - b[1]))))
            f = ImageFont.truetype(path, size)
            _setvar(f, var)
            _font_cache[key] = f
            return f
        except Exception:
            continue
    raise RuntimeError("no caption font found")


def _advances(font, text, track_px):
    """x offset of every character (kerning from prefix lengths) plus tracking."""
    xs = []
    for i in range(len(text)):
        xs.append(font.getlength(text[:i]) + i * track_px)
    width = font.getlength(text) + max(0, len(text) - 1) * track_px
    return xs, width


def _wrap(font, text, track_px, max_w):
    lines = []
    for para in text.split("\n"):
        words, cur = para.split(" "), ""
        for w in words:
            t = (cur + " " + w).strip()
            if cur and _advances(font, t, track_px)[1] > max_w:
                lines.append(cur)
                cur = w
            else:
                cur = t
        lines.append(cur)
    return lines


def _layout(img, text, style, baseline_px=None, scale=1.0):
    """-> list of (line, x, baseline_y, font, track_px, stroke) and the last baseline."""
    W, H = img.size
    st = STYLES[style]
    cap = st["cap"] * W * scale
    font = _font(style, round(cap * 4) / 4)
    track = st["track"] * font.size
    sw = max(1, int(round(st["stroke"] * W * scale)))
    lines = _wrap(font, text, track, st["wrap"] * W)
    y = baseline_px if baseline_px is not None else st["base"] * H
    out = []
    for i, ln in enumerate(lines):
        w = _advances(font, ln, track)[1]
        out.append((ln, (W - w) / 2, y + i * st["pitch"] * H, font, track, sw))
    return out, out[-1][2] if out else y


def _render(img, items, color, shadow=True):
    W, H = img.size
    if shadow:
        sh = Image.new("RGBA", img.size, (0, 0, 0, 0))
        d = ImageDraw.Draw(sh)
        for ln, x, y, font, track, sw in items:
            xs, _ = _advances(font, ln, track)
            for ch, cx in zip(ln, xs):
                d.text((x + cx + sw * 0.5, y + sw * 1.2), ch, font=font, anchor="ls", fill=(0, 0, 0, 110),
                       stroke_width=sw, stroke_fill=(0, 0, 0, 110))
        img.alpha_composite(sh.filter(ImageFilter.GaussianBlur(max(1.0, sw * 1.1))))
    d = ImageDraw.Draw(img)
    for pass_ in ("stroke", "fill"):           # all strokes first so neighbouring letters' strokes never cover fills
        for ln, x, y, font, track, sw in items:
            xs, _ = _advances(font, ln, track)
            for ch, cx in zip(ln, xs):
                if pass_ == "stroke":
                    d.text((x + cx, y), ch, font=font, anchor="ls", fill=(0, 0, 0, 255), stroke_width=sw,
                           stroke_fill=(0, 0, 0, 255))
                else:
                    d.text((x + cx, y), ch, font=font, anchor="ls", fill=color + (255,))


_GOLD_WORDS = {
    "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "hundred", "thousand",
    "million", "billion", "rizz", "castle", "boom", "undefeated", "gold", "win", "rich", "forever",
    "shxeesh", "diamond", "legend", "boss", "crown",
}
_HOT_WORDS = {
    "zero", "love", "dead", "die", "died", "trap", "trapped", "panic", "sink", "sinks", "sank", "fall", "falls",
    "rumbling", "shrank", "goblin", "debt", "never", "stop", "scream", "terror", "fail", "cry", "freeze",
    "freezes", "froze", "cursed", "doom", "doomed",
}


def _cap_cfg():
    import sys
    if ROOT not in sys.path:
        sys.path.insert(0, ROOT)
    import settings
    return settings.load().get("captions") or {}


def _word_accent(text, style, default_color):
    """Highlight numeric/hype words in gold and twist/danger words in vivid red for viral word captions."""
    if style != "word":
        return default_color, 1.0
    cfg = _cap_cfg()
    if not cfg.get("keyword_highlight", True):
        return default_color, 1.0
    import re
    clean = re.sub(r"[^a-z0-9:]", "", text.lower())
    if not clean:
        return default_color, 1.0
    hi_scale = float(cfg.get("highlight_scale", 1.12))
    if clean in _HOT_WORDS:
        col = tuple(int(c) for c in cfg.get("hot_color", (255, 72, 82)))
        return col, hi_scale
    if any(ch.isdigit() for ch in clean) or clean in _GOLD_WORDS:
        col = tuple(int(c) for c in cfg.get("gold_color", (250, 204, 21)))
        return col, hi_scale
    return default_color, 1.0


def _draw_caps(img, live, t, fps):
    """live: [(t0, t1, text, style)] -> draws title(s) first, then subs under the last title line."""
    last_title_base = None
    order = {"title": 0, "big": 1, "voice": 2, "scream": 2, "sub": 3}
    for t0, t1, text, style in sorted(live, key=lambda c: order.get(c[3], 9)):
        style = style if style in STYLES else "title"
        st = STYLES[style]
        scale = 1.0
        if st.get("pop"):
            k = (t - t0) * 30.0                    # 30-fps frames since the caption appeared
            if k < 3:
                u = min(1.0, max(0.0, k / 3.0))
                scale = 0.78 + 0.22 * (1 - (1 - u) ** 2)
        color, accent_scale = _word_accent(text, style, st["color"])
        scale *= accent_scale
        base = None
        if style == "sub" and last_title_base is not None:
            base = last_title_base + st["below"] * img.size[1]
        items, lb = _layout(img, text, style, base, scale)
        if style == "title":
            last_title_base = lb
        _render(img, items, color)


def _flash_alpha(effects, t):
    a, col = 0.0, (255, 255, 255)
    for e in effects:
        if e.get("kind") != "flash":
            continue
        dt = (t - e["t"]) * 30.0
        if dt < -1e-6:
            continue
        v = e.get("peak", 1.0) * 0.5 ** (dt / max(0.1, e.get("half", 3.0)))
        if dt > e.get("frames", 30):
            v = 0.0
        if v > a:
            a, c = v, e.get("color", "#ffffff").lstrip("#")
            col = tuple(int(c[i:i + 2], 16) for i in (0, 2, 4))
    return (a if a >= 0.02 else 0.0), col


_wm_cache = {}


def _watermark_spec(size):
    """Build and cache the small watermark stamp image, top-left (x, y), and timing config."""
    key = size
    if key in _wm_cache:
        return _wm_cache[key]
    import sys
    if ROOT not in sys.path:
        sys.path.insert(0, ROOT)
    import settings
    cfg = settings.load().get("watermark") or {}
    rel = cfg.get("path") or ""
    path = rel if os.path.isabs(rel) else os.path.join(ROOT, rel)
    if not rel or not os.path.exists(path):
        _wm_cache[key] = None
        return None
    W, H = size
    src = Image.open(path).convert("RGBA")
    bbox = src.getbbox()
    if bbox:
        src = src.crop(bbox)
    tw = max(32, int(round(W * float(cfg.get("width_frac", 0.16)))))
    th = max(10, int(round(tw * src.height / max(1, src.width))))
    src = src.resize((tw, th), Image.Resampling.LANCZOS)
    opacity = max(0.0, min(1.0, float(cfg.get("opacity", 0.36))))
    r, g, b, a = src.split()
    a = a.point(lambda p: int(round(p * opacity)))
    src = Image.merge("RGBA", (r, g, b, a))
    sh = Image.merge("RGBA", (Image.new("L", src.size, 0), Image.new("L", src.size, 0),
                              Image.new("L", src.size, 0), a.point(lambda p: int(round(p * 0.55)))))
    pad = max(2, W // 360)
    margin = pad * 3
    stamp = Image.new("RGBA", (tw + margin * 2, th + margin * 2), (0, 0, 0, 0))
    stamp.alpha_composite(sh.filter(ImageFilter.GaussianBlur(pad)), (margin + pad, margin + pad))
    stamp.alpha_composite(src, (margin, margin))
    x = (W - tw) // 2 - margin
    y = int(round(H * float(cfg.get("y_frac", 0.90)))) - margin
    spec = (stamp, (x, y), cfg)
    _wm_cache[key] = spec
    return spec


def _watermark_vis(t, cfg):
    """Periodic appear/disappear multiplier in [0.0, 1.0] so the watermark isn't statically traceable."""
    cycle = float(cfg.get("cycle_sec", 0.0) or 0.0)
    show = float(cfg.get("show_sec", cycle) or 0.0)
    if cycle <= 0.0 or show >= cycle:
        return 1.0
    if show <= 0.0:
        return 0.0
    fade = max(0.0, min(float(cfg.get("fade_sec", 0.0) or 0.0), show * 0.45))
    u = t % cycle
    if u >= show:
        return 0.0
    if fade > 0.0:
        if u < fade:
            return u / fade
        if u > show - fade:
            return max(0.0, (show - u) / fade)
    return 1.0


def _watermark_layer(size, t=0.0):
    spec = _watermark_spec(size)
    if spec is None:
        return None
    stamp, pos, _cfg = spec
    layer = Image.new("RGBA", size, (0, 0, 0, 0))
    layer.alpha_composite(stamp, pos)
    return layer


def captions(fdir, data, watermark=True):
    """Burn flash effects, captions, and (optionally) global-time watermark into the rendered frames (in place)."""
    caps = data.get("captions") or []
    flashes = [e for e in (data.get("effects") or []) if e.get("kind") == "flash"]
    frames = sorted(glob.glob(os.path.join(fdir, "*.png")))
    if not frames:
        return
    sample_sz = Image.open(frames[0]).size
    wm_spec = _watermark_spec(sample_sz) if watermark else None
    if not caps and not flashes and wm_spec is None:
        return
    fps = data["fps"]
    t_offset = float(data.get("t0", 0.0) or 0.0)
    for f in frames:
        t = t_offset + (int(os.path.basename(f)[:-4]) - 1) / fps
        live = [c for c in caps if c[0] <= t + 1e-6 < c[1]]
        fa, fcol = _flash_alpha(flashes, t)
        wm_vis = _watermark_vis(t, wm_spec[2]) if wm_spec is not None else 0.0
        if not live and fa <= 0 and wm_vis <= 0.01:
            continue
        img = Image.open(f).convert("RGBA")
        if fa > 0:
            img = Image.blend(img, Image.new("RGBA", img.size, fcol + (255,)), min(1.0, fa))
        if live:
            _draw_caps(img, live, t, fps)
        if wm_spec is not None and wm_vis > 0.01:
            stamp, pos, _cfg = wm_spec
            if wm_vis < 0.999:
                r, g, b, a = stamp.split()
                stamp = Image.merge("RGBA", (r, g, b, a.point(lambda p: int(round(p * wm_vis)))))
            img.alpha_composite(stamp, pos)
        img.convert("RGB").save(f)


def sheet(fdir, out, fps, per=None, cols=6, w=180):
    files = sorted(glob.glob(os.path.join(fdir, "*.png")))
    per = per or fps
    for s in range(0, len(files), per):
        chunk = files[s:s + per]
        tiles = []
        for f in chunk:
            im = cv2.imread(f)
            h = int(im.shape[0] * w / im.shape[1])
            im = cv2.resize(im, (w, h), interpolation=cv2.INTER_AREA)
            n = int(os.path.basename(f)[:-4])
            bar = np.zeros((14, w, 3), np.uint8)
            cv2.putText(bar, "%d %.2fs" % (n, (n - 1) / fps), (2, 11), cv2.FONT_HERSHEY_PLAIN, 0.8, (80, 255, 255), 1)
            tiles.append(np.vstack([bar, im]))
        while len(tiles) % cols:
            tiles.append(np.zeros_like(tiles[0]))
        rows = [np.hstack(tiles[i:i + cols]) for i in range(0, len(tiles), cols)]
        cv2.imwrite(os.path.join(out, "sheet_%02d.jpg" % (s // per + 1)), np.vstack(rows), [cv2.IMWRITE_JPEG_QUALITY, 85])


def encode(fdir, mp4, fps):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", str(fps), "-i", os.path.join(fdir, "%04d.png"),
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "17", "-preset", "medium", mp4], check=True)
