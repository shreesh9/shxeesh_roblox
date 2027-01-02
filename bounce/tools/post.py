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
import threading
from concurrent.futures import ThreadPoolExecutor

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
# "word": bold ALL-CAPS geometric grotesk with overshoot pop + subtle tilt + coupled handle watermark
WORD_FONTS = [
    (os.path.join(ROOT, "assets", "fonts", "Montserrat-900.ttf"), None),
    (os.path.join(ROOT, "assets", "fonts", "Montserrat-800.ttf"), None),
    (os.path.join(ROOT, "assets", "fonts", "Fredoka-var.ttf"), (700, 100)),
] + TITLE_FONTS
STYLES["word"] = dict(fonts=WORD_FONTS, cap=36.0 / 540, base=0.61, pitch=56 / 960, stroke=5.2 / 540, track=-0.012,
                      wrap=0.88, color=(255, 255, 255), pop=True)
HANDLE_FONTS = [
    (os.path.join(ROOT, "assets", "fonts", "Montserrat-800.ttf"), None),
    (os.path.join(WINF, "seguisb.ttf"), None),
] + TITLE_FONTS
STYLES["handle"] = dict(fonts=HANDLE_FONTS, cap=6.4 / 540, base=0.90, pitch=14 / 960, stroke=0.0, track=0.0,
                        wrap=0.9, color=(255, 255, 255), pop=False)
_font_cache = {}
_font_lock = threading.Lock()


def _setvar(f, var):
    if isinstance(var, (list, tuple)):
        f.set_variation_by_axes(list(var))
    elif var:
        f.set_variation_by_name(var)


def _font(style, cap_px):
    """Font whose capital H is cap_px tall (thread-safe cache)."""
    key = (style, cap_px)
    with _font_lock:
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
    sw = int(round(st["stroke"] * W * scale)) if st["stroke"] > 0 else 0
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
        sw0 = items[0][5] if items else 0
        blur_r = max(1.0, (sw0 * 1.1) if sw0 > 0 else max(1.5, img.size[0] * 0.0022))
        ox = sw0 * 0.5 if sw0 > 0 else max(1.0, img.size[0] * 0.0012)
        oy = sw0 * 1.2 if sw0 > 0 else max(1.5, img.size[0] * 0.0018)
        for ln, x, y, font, track, sw in items:
            xs, _ = _advances(font, ln, track)
            for ch, cx in zip(ln, xs):
                d.text((x + cx + ox, y + oy), ch, font=font, anchor="ls", fill=(0, 0, 0, 125 if sw > 0 else 95),
                       stroke_width=sw, stroke_fill=(0, 0, 0, 125 if sw > 0 else 95))
        img.alpha_composite(sh.filter(ImageFilter.GaussianBlur(blur_r)))
    d = ImageDraw.Draw(img)
    passes = ("stroke", "fill") if any(item[5] > 0 for item in items) else ("fill",)
    for pass_ in passes:           # all strokes first so neighbouring letters' strokes never cover fills
        for ln, x, y, font, track, sw in items:
            xs, _ = _advances(font, ln, track)
            for ch, cx in zip(ln, xs):
                if pass_ == "stroke":
                    if sw > 0:
                        d.text((x + cx, y), ch, font=font, anchor="ls", fill=(0, 0, 0, 255), stroke_width=sw,
                               stroke_fill=(0, 0, 0, 255))
                else:
                    d.text((x + cx, y), ch, font=font, anchor="ls", fill=color + (255,))


_GOLD_WORDS = {
    "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "hundred", "thousand",
    "million", "billion", "rizz", "castle", "boom", "undefeated", "gold", "win", "rich",
    "shxeesh", "shreesh", "diamond", "legend", "boss", "crown", "king", "queen", "wait", "actually",
}
_HOT_WORDS = {
    "zero", "bitch", "hell", "shut", "bullshit", "rigged",
    "dead", "die", "died", "trap", "trapped", "panic", "sink", "sinks", "sank", "fall", "falls",
    "rumbling", "shrank", "goblin", "debt", "never", "stop", "scream", "terror", "fail", "cry", "freeze",
    "freezes", "froze", "frozen", "vanish", "vanished", "stuck", "cursed", "doom", "doomed", "nah", "what",
}
_PINK_WORDS = {
    "love", "kiss", "crush", "marry", "married", "princess", "princesses", "girlfriend", "boyfriend",
    "date", "cute", "heart", "mine", "beautiful", "mia", "zoe", "lily", "said", "hey", "honestly",
    "forever", "husband", "wife", "wedding", "smile", "blush", "darling",
}

_CAP_CFG_VAL = None


def _cap_cfg():
    global _CAP_CFG_VAL
    if _CAP_CFG_VAL is not None:
        return _CAP_CFG_VAL
    import sys
    if ROOT not in sys.path:
        sys.path.insert(0, ROOT)
    import settings
    _CAP_CFG_VAL = settings.load().get("captions") or {}
    return _CAP_CFG_VAL


def _word_accent(text, style, default_color):
    """Highlight romantic/crush words pink, numbers/hype words gold, and danger words vivid red."""
    if style != "word":
        return default_color, 1.0
    cfg = _cap_cfg()
    if not cfg.get("keyword_highlight", True):
        return default_color, 1.0
    import re
    clean = re.sub(r"[^a-z0-9:]", "", text.lower())
    if not clean:
        return default_color, 1.0
    hi_scale = float(cfg.get("highlight_scale", 1.10))
    if clean in _PINK_WORDS:
        col = tuple(int(c) for c in cfg.get("pink_color", (255, 120, 180)))
        return col, hi_scale
    if clean in _HOT_WORDS:
        col = tuple(int(c) for c in cfg.get("hot_color", (255, 72, 82)))
        return col, hi_scale
    if any(ch.isdigit() for ch in clean) or clean in _GOLD_WORDS:
        col = tuple(int(c) for c in cfg.get("gold_color", (250, 204, 21)))
        return col, hi_scale
    return default_color, 1.0


def _word_bounce_and_tilt(t, t0, text, cfg):
    """Compute spring overshoot scale and deterministic alternating subtle tilt (deg)."""
    k = max(0.0, (t - t0) * 30.0)
    if cfg.get("overshoot_bounce", True):
        # f0: 1.28 -> f1.5: 1.08 -> f2.5: 0.96 -> f4+: 1.00 (elastic overshoot snap)
        if k < 1.5:
            u = k / 1.5
            scale = 1.28 - 0.20 * (u * u)
        elif k < 2.8:
            u = (k - 1.5) / 1.3
            scale = 1.08 - 0.12 * u
        elif k < 4.2:
            u = (k - 2.8) / 1.4
            scale = 0.96 + 0.04 * (1.0 - (1.0 - u) ** 2)
        else:
            scale = 1.0
    else:
        if k < 3.0:
            u = min(1.0, k / 3.0)
            scale = 0.78 + 0.22 * (1.0 - (1.0 - u) ** 2)
        else:
            scale = 1.0
    max_tilt = float(cfg.get("tilt_deg", 4.2))
    if max_tilt <= 0.05:
        return scale, 0.0
    h = sum((i + 1) * ord(c) for i, c in enumerate(f"{t0:.3f}:{text}"))
    sign = -1.0 if (h % 2) else 1.0
    mag = max_tilt * (0.55 + 0.45 * ((h // 7) % 5) / 4.0)
    return scale, sign * mag


def _draw_caps(img, live, t, fps, wm_spec=None, wm_vis=0.0):
    """Draw active captions; couple bouncing @shxeesh.roblox watermark directly beneath active word when enabled."""
    cfg = _cap_cfg()
    last_title_base = None
    coupled_drawn = False
    follow_wm = (
        wm_spec is not None and wm_vis > 0.01
        and wm_spec[2].get("follow_subtitle", True)
        and wm_spec[2].get("handle")
    )
    order = {"title": 0, "big": 1, "voice": 2, "scream": 2, "word": 2, "sub": 3}
    for t0, t1, text, style, *tint in sorted(live, key=lambda c: order.get(c[3], 9)):
        style = style if style in STYLES else "title"
        st = STYLES[style]
        render_text = text.upper() if (style == "word" and cfg.get("uppercase", True)) else text
        color, accent_scale = _word_accent(text, style, st["color"])
        if tint and color == st["color"]:            # a speaker's own colour, unless the word is a highlight
            color = tuple(int(tint[0][i:i + 2], 16) for i in (1, 3, 5))
        scale = 1.0
        tilt = 0.0
        if st.get("pop"):
            scale, tilt = _word_bounce_and_tilt(t, t0, render_text, cfg)
        scale *= accent_scale
        base = None
        if style == "sub" and last_title_base is not None:
            base = last_title_base + st["below"] * img.size[1]

        if style == "word" and (abs(tilt) > 0.05 or follow_wm):
            # Render word (+ synced @shxeesh.roblox handle below) onto a clean local layer, then rotate together
            W, H = img.size
            layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            items, lb = _layout(layer, render_text, style, base, scale)
            _render(layer, items, color)
            if follow_wm and not coupled_drawn:
                coupled_drawn = True
                wm_cfg = wm_spec[2]
                handle = str(wm_cfg.get("handle", "@shxeesh.roblox"))
                wm_alpha = max(0, min(255, int(round(255 * float(wm_cfg.get("opacity", 0.62)) * wm_vis))))
                # Place small outline-free watermark cleanly below word stroke with zero overlap
                word_cap_px = STYLES["word"]["cap"] * W * scale
                wm_y = lb + max(28.0, word_cap_px * 0.44)
                h_items, _ = _layout(layer, handle, "handle", baseline_px=wm_y, scale=max(0.85, min(1.22, scale)))
                h_layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
                _render(h_layer, h_items, (248, 250, 252), shadow=True)
                if wm_alpha < 255:
                    hr, hg, hb, ha = h_layer.split()
                    h_layer = Image.merge("RGBA", (hr, hg, hb, ha.point(lambda p: (p * wm_alpha) // 255)))
                layer.alpha_composite(h_layer)
            if abs(tilt) > 0.05:
                cy = int(round(st["base"] * H))
                layer = layer.rotate(tilt, resample=Image.Resampling.BICUBIC, center=(W // 2, cy))
            img.alpha_composite(layer)
        else:
            items, lb = _layout(img, render_text, style, base, scale)
            if style == "title":
                last_title_base = lb
            _render(img, items, color)
    return coupled_drawn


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
    handle = str(cfg.get("handle") or "").strip()
    rel = cfg.get("path") or ""
    path = rel if os.path.isabs(rel) else os.path.join(ROOT, rel)
    if not handle and (not rel or not os.path.exists(path)):
        _wm_cache[key] = None
        return None
    W, H = size
    opacity = max(0.0, min(1.0, float(cfg.get("opacity", 0.58))))
    if handle:
        # Clean outline-free small subtle fallback stamp of @shxeesh.roblox
        pad = max(4, W // 180)
        cap_px = max(9.0, 6.4 / 540.0 * W)
        font = _font("handle", round(cap_px * 4) / 4)
        _, tw = _advances(font, handle, 0.0)
        bw = int(math.ceil(tw + pad * 4))
        bh = int(math.ceil(cap_px * 2.2 + pad * 2))
        stamp = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
        sh = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
        sd = ImageDraw.Draw(sh)
        bx, by = pad * 2, bh - pad * 2
        sd.text((bx + 2, by + 2), handle, font=font, anchor="ls", fill=(0, 0, 0, int(110 * opacity)))
        stamp.alpha_composite(sh.filter(ImageFilter.GaussianBlur(max(1.5, W * 0.0022))))
        d = ImageDraw.Draw(stamp)
        d.text((bx, by), handle, font=font, anchor="ls", fill=(248, 250, 252, int(255 * opacity)))
        x = (W - bw) // 2
        y = int(round(H * float(cfg.get("y_frac", 0.90)))) - bh // 2
        spec = (stamp, (x, y), cfg)
        _wm_cache[key] = spec
        return spec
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


def _hex_rgb(c, default=(255, 255, 255)):
    if not c:
        return default
    h = str(c).lstrip("#")
    if len(h) != 6:
        return default
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


_VIG_CACHE = {}
_BANNER_CACHE = {}
_FX_LOCK = threading.Lock()


def _vignette_layer(size, color_hex, strength):
    key = (size, color_hex, round(float(strength), 3))
    with _FX_LOCK:
        if key in _VIG_CACHE:
            return _VIG_CACHE[key]
        W, H = size
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        nx = (xx / W - 0.5) * 2.0
        ny = (yy / H - 0.5) * 2.0
        r = np.sqrt(nx * nx + ny * ny)
        # Keep center clean (r <= 0.52 untouched), smooth ramp out to corners
        m = np.clip((r - 0.52) / 0.85, 0.0, 1.0)
        alpha = ((m * m * (3.0 - 2.0 * m)) * min(0.95, float(strength)) * 255.0).astype(np.uint8)
        rc, gc, bc = _hex_rgb(color_hex, (6, 10, 22))
        arr = np.zeros((H, W, 4), dtype=np.uint8)
        arr[..., 0] = rc
        arr[..., 1] = gc
        arr[..., 2] = bc
        arr[..., 3] = alpha
        im = Image.fromarray(arr, "RGBA")
        _VIG_CACHE[key] = im
        return im


def _apply_vignette(img, vignettes, t):
    for e in vignettes:
        t0 = float(e.get("t0", e.get("t", 0.0)))
        t1 = float(e.get("t1", t0 + float(e.get("dur", 1.5))))
        if not (t0 <= t <= t1):
            continue
        fade = min(0.25, (t1 - t0) * 0.25)
        env = 1.0
        if fade > 1e-4:
            if t - t0 < fade:
                env = (t - t0) / fade
            elif t1 - t < fade:
                env = (t1 - t) / fade
        strength = float(e.get("strength", 0.48)) * env
        if e.get("pulse"):
            strength *= 0.65 + 0.35 * math.sin((t - t0) * float(e.get("freq", 7.0)))
        if strength > 0.01:
            img.alpha_composite(_vignette_layer(img.size, e.get("color", "#050814"), strength))


def _apply_speed_lines(img, speeds, t, fps):
    """Smooth anime radial kinetic wind streaks: soft feathered multi-octave polar rays + bright core (no blocky triangles)."""
    W, H = img.size
    for e in speeds:
        t0 = float(e.get("t0", e.get("t", 0.0)))
        t1 = float(e.get("t1", t0 + float(e.get("dur", 0.8))))
        if not (t0 <= t <= t1):
            continue
        fade = min(0.14, (t1 - t0) * 0.25)
        env = 1.0
        if fade > 1e-4:
            if t - t0 < fade:
                env = (t - t0) / fade
            elif t1 - t < fade:
                env = (t1 - t) / fade
        strength = max(0.0, min(1.0, float(e.get("alpha", 0.44)) * env))
        if strength <= 0.02:
            continue
        col = np.array(_hex_rgb(e.get("color", "#ffffff")), dtype=np.float32)
        white = np.array((255.0, 255.0, 255.0), dtype=np.float32)
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        cx = float(e.get("cx", 0.50)) * W
        cy = float(e.get("cy", 0.45)) * H
        nx = (xx - cx) / (W * 0.52)
        ny = (yy - cy) / (H * 0.46)
        r = np.sqrt(nx * nx + ny * ny)
        ang = np.arctan2(ny, nx)
        phase = t * 14.0
        n_rays = max(16.0, float(e.get("density", 28)))
        # Multi-frequency tapering anime wind needles with staggered inner cut-ins & silky edge fade
        w1 = np.maximum(0.0, np.cos(ang * n_rays + phase * 1.3 + 0.7 * np.sin(ang * 5.0))) ** 16.0
        w2 = np.maximum(0.0, np.cos(ang * (n_rays * 1.65) - phase * 1.9 + 1.1 * np.cos(ang * 7.0))) ** 22.0
        jitter = 0.62 + 0.38 * np.sin(ang * 9.0 + r * 3.5 - phase * 2.2)
        r_in = 0.52 + 0.14 * np.sin(ang * 13.0 + phase * 0.9)
        radial_env = np.clip((r - r_in) / 0.42, 0.0, 1.0)
        radial_env = radial_env * radial_env * (3.0 - 2.0 * radial_env)
        outer_rim = np.clip((r - 0.60) / 0.85, 0.0, 1.0) * 0.18
        mask = np.clip((w1 * 0.72 + w2 * 0.58) * jitter * radial_env + outer_rim * (w1 + w2 * 0.5), 0.0, 1.0) * strength
        # White-hot needle center blending out to accent glow halo
        core_mix = np.clip(mask / max(0.15, strength), 0.0, 1.0)[..., None] * 0.55
        rgb_layer = col[None, None, :] * (1.0 - core_mix) + white[None, None, :] * core_mix
        arr = np.zeros((H, W, 4), dtype=np.uint8)
        arr[..., :3] = np.clip(rgb_layer, 0, 255).astype(np.uint8)
        arr[..., 3] = np.clip(mask * 235.0, 0, 255).astype(np.uint8)
        layer = Image.fromarray(arr, "RGBA").filter(ImageFilter.GaussianBlur(max(0.8, W / 900.0)))
        img.alpha_composite(layer)


def _apply_glitch(img, glitches, t, fps):
    W, H = img.size
    for e in glitches:
        t0 = float(e.get("t0", e.get("t", 0.0)))
        t1 = float(e.get("t1", t0 + float(e.get("dur", 0.14))))
        if not (t0 <= t <= t1):
            continue
        strength = float(e.get("strength", 1.0))
        shift = max(3, int(round(W * 0.012 * strength)))
        arr = np.array(img)
        out = arr.copy()
        out[:, shift:, 0] = arr[:, :-shift, 0]    # subtle red shift right
        out[:, :-shift, 2] = arr[:, shift:, 2]    # subtle blue shift left
        fr_idx = int(round(t * fps))
        rng = np.random.default_rng(101 + fr_idx)
        for _ in range(3):
            y0 = int(rng.integers(int(H * 0.12), int(H * 0.85)))
            bh = int(rng.integers(max(6, H // 90), max(14, H // 36)))
            dx = int(rng.integers(-shift * 2, shift * 2 + 1))
            y1 = min(H, y0 + bh)
            out[y0:y1] = np.roll(out[y0:y1], dx, axis=1)
        img = Image.fromarray(out, "RGBA")
    return img


def _banner_stamp(W, H, title, subtitle, accent_hex):
    key = (W, H, title, subtitle, accent_hex)
    with _FX_LOCK:
        if key in _BANNER_CACHE:
            return _BANNER_CACHE[key]
        f_title = _font("title", round(W * 0.036))
        f_sub = _font("sub", round(W * 0.028)) if subtitle else None
        tw = _advances(f_title, title, -0.02 * f_title.size)[1]
        sw = _advances(f_sub, subtitle, -0.015 * f_sub.size)[1] if f_sub else 0.0
        pad_x = max(18, int(round(W * 0.032)))
        pad_y = max(10, int(round(H * 0.011)))
        bar_w = max(6, int(round(W * 0.010)))
        bw = min(int(W * 0.86), int(round(max(tw, sw) + pad_x * 2 + bar_w)))
        bh = int(round(f_title.size + (f_sub.size * 1.35 if f_sub else 0) + pad_y * 2.1))
        rad = max(12, bh // 5)
        stamp = Image.new("RGBA", (bw + 20, bh + 20), (0, 0, 0, 0))
        d = ImageDraw.Draw(stamp)
        ac = _hex_rgb(accent_hex, (250, 204, 21))
        # Soft drop shadow
        sh = Image.new("RGBA", stamp.size, (0, 0, 0, 0))
        sd = ImageDraw.Draw(sh)
        sd.rounded_rectangle((12, 14, bw + 12, bh + 14), radius=rad, fill=(0, 0, 0, 140))
        stamp.alpha_composite(sh.filter(ImageFilter.GaussianBlur(max(4, W // 180))))
        d = ImageDraw.Draw(stamp)
        d.rounded_rectangle((10, 10, bw + 10, bh + 10), radius=rad, fill=(10, 15, 28, 216),
                            outline=ac + (235,), width=max(2, W // 360))
        # Accent left bar inside badge
        d.rounded_rectangle((16, 16, 16 + bar_w, bh + 4), radius=max(3, bar_w // 2), fill=ac + (255,))
        tx = 16 + bar_w + pad_x * 0.55
        ty = 10 + pad_y * 0.85 + f_title.size * 0.82
        d.text((tx, ty), title, font=f_title, anchor="ls", fill=ac + (255,))
        if f_sub:
            d.text((tx, ty + f_sub.size * 1.32), subtitle, font=f_sub, anchor="ls", fill=(248, 250, 252, 245))
        _BANNER_CACHE[key] = (stamp, (W - bw) // 2 - 10, int(round(H * 0.082)) - 10)
        return _BANNER_CACHE[key]


def _apply_rule_banners(img, banners, t):
    W, H = img.size
    for e in banners:
        t0 = float(e.get("t0", e.get("t", 0.0)))
        t1 = float(e.get("t1", t0 + float(e.get("dur", 2.4))))
        if not (t0 <= t <= t1):
            continue
        fade = 0.14
        vis = 1.0
        if t - t0 < fade:
            vis = (t - t0) / fade
        elif t1 - t < fade:
            vis = (t1 - t) / fade
        vis = max(0.0, min(1.0, vis))
        if vis <= 0.02:
            continue
        stamp, bx, by = _banner_stamp(W, H, e.get("title", "TOWN RULE"), e.get("subtitle", ""),
                                      e.get("accent", "#facc15"))
        if vis < 0.999:
            r, g, b, a = stamp.split()
            stamp = Image.merge("RGBA", (r, g, b, a.point(lambda p: int(round(p * vis)))))
        img.alpha_composite(stamp, (bx, by))


def _apply_impact_frames(img, impacts, t, fps):
    """Sakuga anime impact frames: denoised crisp manga ink silhouettes, jagged lightning cracks, crimson invert & speed spikes."""
    W, H = img.size
    for e in impacts:
        t0 = float(e.get("t0", e.get("t", 0.0)))
        dur = max(0.10, min(0.36, float(e.get("dur", 0.24))))
        t1 = float(e.get("t1", t0 + dur))
        if not (t0 <= t <= t1):
            continue
        style = str(e.get("style", "anime")).lower()
        fr_idx = max(0, int(round((t - t0) * fps)))
        bgr = cv2.cvtColor(np.asarray(img.convert("RGB")), cv2.COLOR_RGB2BGR)
        # Edge-preserving smooth before threshold so ink blocks read crisp and bold like Sakuga anime cels (no pixel grit)
        smooth = cv2.bilateralFilter(bgr, 7, 45, 45)
        lum = cv2.cvtColor(smooth, cv2.COLOR_BGR2GRAY).astype(np.float32)
        hi = lum > float(np.percentile(lum, 58))
        mid = lum > float(np.percentile(lum, 36))
        sx_ = cv2.Sobel(lum, cv2.CV_32F, 1, 0, ksize=3)
        sy_ = cv2.Sobel(lum, cv2.CV_32F, 0, 1, ksize=3)
        edge = (np.abs(sx_) + np.abs(sy_)) > 65.0
        edge = cv2.dilate(edge.astype(np.uint8), np.ones((max(2, W // 260), max(2, W // 260)), np.uint8)) > 0

        # Multi-frame Sakuga palette cycle:
        # f0: white-hot flash + pure ink silhouette | f1: stark black void + crimson shock rim | f2: pure B&W ink + electric cyan/white | f3: crimson invert
        phase = fr_idx % 4
        out = np.zeros((H, W, 3), dtype=np.float32)
        if style == "crimson":
            if phase in (0, 2):
                bg_c, mid_c, fg_c, edge_c = (10, 8, 14), (200, 22, 36), (252, 248, 246), (252, 248, 246)
            else:
                bg_c, mid_c, fg_c, edge_c = (242, 26, 40), (14, 10, 16), (255, 255, 255), (8, 8, 12)
        elif style == "pink":                       # cutesy videos
            if phase in (0, 2):
                bg_c, mid_c, fg_c, edge_c = (255, 246, 250), (255, 176, 208), (150, 24, 84), (150, 24, 84)
            else:
                bg_c, mid_c, fg_c, edge_c = (255, 84, 150), (255, 190, 216), (255, 255, 255), (110, 12, 60)
        else:
            if phase == 0:
                bg_c, mid_c, fg_c, edge_c = (252, 250, 246), (210, 212, 220), (8, 10, 14), (8, 10, 14)
            elif phase == 1:
                bg_c, mid_c, fg_c, edge_c = (8, 8, 14), (228, 28, 44), (252, 250, 246), (252, 250, 246)
            elif phase == 2:
                bg_c, mid_c, fg_c, edge_c = (10, 12, 18), (64, 210, 255), (252, 250, 246), (8, 10, 14)
            else:
                bg_c, mid_c, fg_c, edge_c = (248, 246, 244), (28, 28, 36), (235, 32, 48), (8, 8, 12)

        out[:, :] = bg_c
        out[mid] = mid_c
        out[hi] = fg_c
        out[edge] = edge_c
        im_out = Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), "RGB").convert("RGBA")

        # Sharp jagged anime radial impact needles + branching lightning bolts from focal hit `(cx, cy)`
        cx = W * float(e.get("cx", 0.50))
        cy = H * float(e.get("cy", 0.44))
        d = ImageDraw.Draw(im_out)
        rng = np.random.default_rng(707 + fr_idx * 43)
        r_max = math.hypot(W, H) * 0.78
        n_rays = int(e.get("rays", 42))
        spike_a = tuple(int(c) for c in fg_c) + (255,)
        spike_b = tuple(int(c) for c in bg_c) + (255,)
        accent_l = (255, 255, 255, 255) if phase % 2 == 1 else (12, 12, 18, 255)
        for i in range(n_rays):
            ang = 2 * math.pi * (i + rng.uniform(-0.32, 0.32)) / n_rays
            ri = min(W, H) * rng.uniform(0.08, 0.30)
            wa = rng.uniform(0.008, 0.028)
            p0 = (cx + math.cos(ang) * ri, cy + math.sin(ang) * ri)
            p1 = (cx + math.cos(ang - wa) * r_max, cy + math.sin(ang - wa) * r_max)
            p2 = (cx + math.cos(ang + wa) * r_max, cy + math.sin(ang + wa) * r_max)
            d.polygon([p0, p1, p2], fill=(spike_a if i % 2 == 0 else spike_b))
        # Jagged Sakuga lightning crackle arcs radiating out from center
        bolt_w = max(2, int(round(W * 0.0045)))
        for b in range(7):
            ang = 2 * math.pi * (b + rng.uniform(-0.35, 0.35)) / 7.0
            pts = [(cx + math.cos(ang) * W * 0.04, cy + math.sin(ang) * W * 0.04)]
            r_cur = W * 0.04
            for _seg in range(6):
                r_cur += W * rng.uniform(0.06, 0.14)
                a_j = ang + rng.uniform(-0.26, 0.26)
                pts.append((cx + math.cos(a_j) * r_cur, cy + math.sin(a_j) * r_cur))
            d.line(pts, fill=accent_l, width=bolt_w)
        img = im_out
    return img


def _effect_groups(data):
    effects = data.get("effects") or []
    flashes = [e for e in effects if e.get("kind") == "flash"]
    vignettes = [e for e in effects if e.get("kind") == "vignette"]
    speeds = [e for e in effects if e.get("kind") == "speed_lines"]
    glitches = [e for e in effects if e.get("kind") == "glitch"]
    impacts = [e for e in effects if e.get("kind") == "impact_frame"]
    banners = []  # rule_banner disabled by default: user rejected 2D HUD rule boxes as cheap-looking
    if effects and any(e.get("kind") == "rule_banner" for e in effects):
        import sys
        if ROOT not in sys.path:
            sys.path.insert(0, ROOT)
        import settings as _settings
        if (_settings.load().get("story") or {}).get("hud_rule_banner", False):
            banners = [e for e in effects if e.get("kind") == "rule_banner"]
    return flashes, vignettes, speeds, glitches, banners, impacts


def _draw_thumb_title(img, title_lines):
    """Draw a compact viral 2-tone (white + accent red) upper-headroom thumbnail hook title matching 4M+ refs."""
    if not title_lines:
        return
    W, H = img.size
    lines = [str(ln).upper().strip() for ln in title_lines if str(ln).strip()]
    if not lines:
        return
    # Subtle soft cinema edge vignette so characters pop forward
    img.alpha_composite(_vignette_layer((W, H), "#060812", 0.34))
    y = int(round(H * 0.135))
    for i, ln in enumerate(lines[:2]):
        is_accent = (i == len(lines[:2]) - 1 and len(lines[:2]) > 1)
        cap_px = round(W * (0.068 if is_accent else 0.056))
        font = _font("word", cap_px)
        track = -0.020 * font.size
        sw = max(3, int(round(W * 0.0085)))
        _, tw = _advances(font, ln, track)
        x = (W - tw) * 0.5
        col = (255, 62, 74) if is_accent else (255, 255, 255)
        _render(img, [(ln, x, y, font, track, sw)], col, shadow=True)
        y += int(round(cap_px * 1.38))


def _frame_needs_burn(t, caps, flashes, vignettes, speeds, glitches, banners, wm_spec, clean_first=False, has_thumb_title=False, impacts=()):
    live = [c for c in caps if c[0] <= t + 1e-6 < c[1]]
    fa, fcol = _flash_alpha(flashes, t)
    is_thumb_f0 = clean_first and t < 0.04
    thumb_hook = is_thumb_f0 and has_thumb_title
    wm_vis = 0.0 if is_thumb_f0 else (_watermark_vis(t, wm_spec[2]) if wm_spec is not None else 0.0)
    has_vig = any(float(e.get("t0", e.get("t", 0.0))) <= t <= float(e.get("t1", float(e.get("t", 0.0)) + float(e.get("dur", 1.5)))) for e in vignettes)
    has_spd = any(float(e.get("t0", e.get("t", 0.0))) <= t <= float(e.get("t1", float(e.get("t", 0.0)) + float(e.get("dur", 0.8)))) for e in speeds)
    has_glt = any(float(e.get("t0", e.get("t", 0.0))) <= t <= float(e.get("t1", float(e.get("t", 0.0)) + float(e.get("dur", 0.14)))) for e in glitches)
    has_imp = any(float(e.get("t0", e.get("t", 0.0))) <= t <= float(e.get("t1", float(e.get("t0", e.get("t", 0.0))) + max(0.10, min(0.36, float(e.get("dur", 0.24)))))) for e in impacts)
    has_ban = any(float(e.get("t0", e.get("t", 0.0))) <= t <= float(e.get("t1", float(e.get("t", 0.0)) + float(e.get("dur", 2.4)))) for e in banners)
    active = bool(live) or fa > 0 or wm_vis > 0.01 or has_vig or has_spd or has_glt or has_imp or has_ban or thumb_hook
    return active, (live, fa, fcol, wm_vis, has_vig, has_spd, has_glt, has_imp, has_ban, thumb_hook)


def _burn_pil_rgba(img, t, fps, groups, state, wm_spec, thumb_title=None):
    """Apply active post-FX, impact frames, flashes, captions, and watermark onto a PIL RGBA frame in RAM."""
    _flashes, vignettes, speeds, glitches, banners, impacts = groups
    live, fa, fcol, wm_vis, has_vig, has_spd, has_glt, has_imp, has_ban, thumb_hook = state
    if has_imp:
        img = _apply_impact_frames(img, impacts, t, fps)
    if has_glt:
        img = _apply_glitch(img, glitches, t, fps)
    if has_vig:
        _apply_vignette(img, vignettes, t)
    if has_spd:
        _apply_speed_lines(img, speeds, t, fps)
    if has_ban:
        _apply_rule_banners(img, banners, t)
    if fa > 0:
        img = Image.blend(img, Image.new("RGBA", img.size, fcol + (255,)), min(1.0, fa))
    if thumb_hook and thumb_title:
        _draw_thumb_title(img, thumb_title)
    coupled_wm = False
    if live:
        coupled_wm = _draw_caps(img, live, t, fps, wm_spec=wm_spec, wm_vis=wm_vis)
    if wm_spec is not None and wm_vis > 0.01 and not coupled_wm:
        stamp, pos, _cfg = wm_spec
        if wm_vis < 0.999:
            r, g, b, a = stamp.split()
            stamp = Image.merge("RGBA", (r, g, b, a.point(lambda p: int(round(p * wm_vis)))))
        img.alpha_composite(stamp, pos)
    return img


def captions(fdir, data, watermark=True):
    """Burn post-FX, flashes, captions, and (optionally) global-time watermark into rendered frames in parallel."""
    caps = data.get("captions") or []
    groups = _effect_groups(data)
    flashes, vignettes, speeds, glitches, banners, impacts = groups
    frames = sorted(glob.glob(os.path.join(fdir, "*.png")))
    if not frames:
        return
    sample_sz = Image.open(frames[0]).size
    wm_spec = _watermark_spec(sample_sz) if watermark else None
    if not caps and not flashes and not vignettes and not speeds and not glitches and not banners and not impacts and wm_spec is None:
        return
    _cap_cfg()
    fps = data["fps"]
    t_offset = float(data.get("t0", 0.0) or 0.0)
    clean_first = bool(data.get("clean_first_frame", False))
    thumb_title = data.get("thumb_title")

    def _burn_one(f):
        t = t_offset + (int(os.path.basename(f)[:-4]) - 1) / fps
        active, state = _frame_needs_burn(t, caps, flashes, vignettes, speeds, glitches, banners, wm_spec,
                                          clean_first=clean_first, has_thumb_title=bool(thumb_title), impacts=impacts)
        if not active:
            return
        img = _burn_pil_rgba(Image.open(f).convert("RGBA"), t, fps, groups, state, wm_spec, thumb_title=thumb_title)
        img.convert("RGB").save(f)

    workers = max(1, min(12, (os.cpu_count() or 4) - 1))
    with ThreadPoolExecutor(max_workers=workers) as ex:
        list(ex.map(_burn_one, frames))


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


def _has_nvenc():
    try:
        r = subprocess.run(
            ["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "color=black:s=256x256:d=0.05",
             "-c:v", "h264_nvenc", "-f", "null", "-"],
            capture_output=True, text=True,
        )
        return r.returncode == 0
    except Exception:
        return False


def _codec_args():
    if _has_nvenc():
        return ["-c:v", "h264_nvenc", "-preset", "p7", "-tune", "hq", "-rc", "vbr", "-cq", "16", "-b:v", "0",
                "-spatial_aq", "1", "-temporal_aq", "1", "-rc-lookahead", "24", "-pix_fmt", "yuv420p"]
    return ["-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "17", "-preset", "medium"]


def _draw_thumb_doodles(rgba, doodles):
    """Draw expressive glowing manga/comic thumbnail accents (hearts, !?, sparks, shock lines) with zero text."""
    if not doodles:
        return
    W, H = rgba.size
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sharp = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    dg, ds = ImageDraw.Draw(glow), ImageDraw.Draw(sharp)

    def _heart(dr, cx, cy, sz, col, w):
        pts = []
        for k in range(29):
            t_ = 2.0 * math.pi * k / 28.0
            hx = 16 * (math.sin(t_) ** 3)
            hy = -(13 * math.cos(t_) - 5 * math.cos(2 * t_) - 2 * math.cos(3 * t_) - math.cos(4 * t_))
            pts.append((cx + hx * sz / 16.0, cy + hy * sz / 16.0))
        dr.line(pts + [pts[0]], fill=col, width=w, joint="curve")

    for item in doodles:
        kind = str(item.get("kind", "hearts")).lower()
        px, py = (item.get("pos") or [0.25, 0.25])[:2]
        cx, cy = W * float(px), H * float(py)
        s = W * 0.042 * float(item.get("scale", 1.0))
        lw = max(3, int(round(s * 0.14)))
        if kind in ("hearts", "heart"):
            for dx, dy, sc, col_g, col_s in (
                (0.0, 0.0, 1.0, (255, 65, 145, 210), (255, 235, 248, 255)),
                (s * 1.1, -s * 0.85, 0.62, (255, 90, 165, 195), (255, 255, 255, 245)),
            ):
                _heart(dg, cx + dx, cy + dy, s * sc, col_g, lw * 3)
                _heart(ds, cx + dx, cy + dy, s * sc, col_s, lw)
        elif kind in ("bang_question", "shock_marks"):
            # Twin stylized curved comic '!?' glyph strokes (drawn procedurally, no text font dependency)
            for dr, w_m, c1, c2 in ((dg, lw * 3, (255, 45, 90, 210), (255, 90, 130, 195)),
                                    (ds, lw + 1, (255, 65, 105, 255), (255, 255, 255, 255))):
                dr.line([(cx - s * 0.45, cy - s * 1.15), (cx - s * 0.30, cy + s * 0.18)], fill=c1, width=w_m)
                dr.ellipse([cx - s * 0.40, cy + s * 0.38, cx - s * 0.16, cy + s * 0.62], fill=c1)
                q_pts = [(cx + s * 0.10, cy - s * 0.85), (cx + s * 0.42, cy - s * 1.15),
                         (cx + s * 0.78, cy - s * 0.82), (cx + s * 0.36, cy - s * 0.15), (cx + s * 0.34, cy + s * 0.15)]
                dr.line(q_pts, fill=c2, width=w_m, joint="curve")
                dr.ellipse([cx + s * 0.22, cy + s * 0.38, cx + s * 0.46, cy + s * 0.62], fill=c2)
        elif kind in ("sparks", "shock_zig"):
            for ang_d in (-28, 12, 48):
                a = math.radians(ang_d)
                p0 = (cx + math.cos(a) * s * 0.35, cy + math.sin(a) * s * 0.35)
                p1 = (cx + math.cos(a) * s * 1.35, cy + math.sin(a) * s * 1.35)
                dg.line([p0, p1], fill=(255, 220, 90, 210), width=lw * 3)
                ds.line([p0, p1], fill=(255, 255, 255, 255), width=lw)
    rgba.alpha_composite(glow.filter(ImageFilter.GaussianBlur(max(4, W // 110))))
    rgba.alpha_composite(sharp)


_THUMB_IMPACT_WORDS = {
    "bitch", "fuck", "fucking", "shit", "damn", "hell", "bullshit", "ass", "bastard", "wtf",
    "zero", "dead", "die", "died", "kill", "aura", "unlimited", "god", "king", "queen",
    "exposed", "karma", "never", "shut", "rigged", "stop", "what", "betrayed", "lied",
    "broken", "cooked", "mog", "mogged", "cursed", "doomed",
}
_THUMB_SWEAR_PRIORITY = {
    "bitch", "fuck", "fucking", "shit", "bullshit", "damn", "hell", "ass", "bastard", "wtf",
}


def save_thumbnail(src_png, dst_png, title_lines=None, grade_preset="cinema", doodles=None):
    """Grade & polish a standalone zero-text clickable YouTube thumbnail (optional comic doodles only)."""
    im = Image.open(src_png).convert("RGB")
    if grade_preset and grade_preset != "none":
        import grade as _grade
        preset = _grade.PRESETS.get(grade_preset)
        if preset is not None:
            rgb_f = np.asarray(im, dtype=np.float32) * (1.0 / 255.0)
            rgb_f = _grade.grade(rgb_f, preset)
            im = Image.fromarray(np.clip(np.rint(rgb_f * 255.0), 0, 255).astype(np.uint8), "RGB")
    rgba = im.convert("RGBA")
    if doodles:
        _draw_thumb_doodles(rgba, doodles)
    if title_lines:
        _cap_cfg()
        _draw_thumb_title(rgba, title_lines)
    os.makedirs(os.path.dirname(dst_png), exist_ok=True)
    rgba.convert("RGB").save(dst_png, quality=95)


def extract_impact_thumbnail(src_paths, dst_png, data, grade_preset="cinema"):
    """Pick the best Sakuga impact frame from the shot for Thumbnail 2:
    keeps a swear/high-hook word when one lands on an impact frame, otherwise drops text cleanly."""
    import re
    if not src_paths:
        return False
    groups = _effect_groups(data)
    impacts = groups[5]
    if not impacts:
        return False
    fps = float(data.get("fps", 24) or 24)
    t_offset = float(data.get("t0", 0.0) or 0.0)
    caps = data.get("captions") or []
    flashes, vignettes, speeds, glitches, banners, _ = groups

    hot_cands = []
    clean_cands = []
    for idx, src in enumerate(src_paths):
        t = t_offset + idx / fps
        matched_imp = None
        for e in impacts:
            t0 = float(e.get("t0", e.get("t", 0.0)))
            dur = max(0.10, min(0.36, float(e.get("dur", 0.24))))
            t1 = float(e.get("t1", t0 + dur))
            if t0 <= t <= t1:
                matched_imp = e
                break
        if matched_imp is None:
            continue
        imp_t0 = float(matched_imp.get("t0", matched_imp.get("t", 0.0)))
        phase = max(0, int(round((t - imp_t0) * fps))) % 4
        # Prefer high-punch crimson/BW phases (1 or 3 or 0 over plain cyan 2)
        phase_score = {1: 4, 3: 3, 0: 2, 2: 1}.get(phase, 1)
        is_mid = 1 if imp_t0 >= 0.45 else 0
        live = [c for c in caps if c[0] <= t + 1e-6 < c[1]]
        word_scores = []
        for c in live:
            clean = re.sub(r"[^a-z0-9]", "", str(c[2]).lower())
            if clean in _THUMB_SWEAR_PRIORITY:
                word_scores.append(10)
            elif clean in _THUMB_IMPACT_WORDS:
                word_scores.append(5)
        if word_scores:
            hot_cands.append((max(word_scores), is_mid, phase_score, idx, src, t, live))
        else:
            clean_cands.append((is_mid, phase_score, idx, src, t))

    use_caps = False
    if hot_cands:
        hot_cands.sort(key=lambda x: (x[0], x[1], x[2], x[3]), reverse=True)
        _, _, _, _, src, t, live = hot_cands[0]
        use_caps = True
    elif clean_cands:
        clean_cands.sort(key=lambda x: (x[0], x[1], x[2]), reverse=True)
        _, _, _, src, t = clean_cands[0]
        live = []
    else:
        return False

    bgr = cv2.imread(src, cv2.IMREAD_COLOR)
    if bgr is None:
        return False
    rgb_f = bgr[..., ::-1].astype(np.float32) / 255.0
    if grade_preset and grade_preset != "none":
        import sys
        here = os.path.dirname(os.path.abspath(__file__))
        if here not in sys.path:
            sys.path.insert(0, here)
        import grade as _grade
        preset = _grade.PRESETS.get(grade_preset)
        if preset is not None:
            rgb_f = _grade.grade(rgb_f, preset)
    rgb_u8 = np.clip(np.rint(rgb_f * 255.0), 0, 255).astype(np.uint8)
    rgba = Image.fromarray(rgb_u8, "RGB").convert("RGBA")
    _cap_cfg()
    state = (live if use_caps else [], 0.0, (255, 255, 255), 0.0, False, False, False, True, False, False)
    rgba = _burn_pil_rgba(rgba, t, fps, groups, state, None, thumb_title=None)
    os.makedirs(os.path.dirname(dst_png), exist_ok=True)
    rgba.convert("RGB").save(dst_png, quality=95)
    return True


def encode_stream(src_paths, mp4, data, watermark=True, grade_preset="vivid"):
    """Single-pass grade + post-FX + captions + watermark in RAM piped directly as raw RGB24 to NVENC/libx264."""
    if not src_paths:
        raise ValueError("encode_stream received no input frames")
    import sys
    here = os.path.dirname(os.path.abspath(__file__))
    if here not in sys.path:
        sys.path.insert(0, here)
    import grade as _grade
    preset = _grade.PRESETS.get(grade_preset) if grade_preset and grade_preset != "none" else None

    probe = cv2.imread(src_paths[0], cv2.IMREAD_COLOR)
    if probe is None:
        raise RuntimeError(f"Failed to read frame {src_paths[0]}")
    H, W = probe.shape[:2]
    caps = data.get("captions") or []
    groups = _effect_groups(data)
    flashes, vignettes, speeds, glitches, banners, impacts = groups
    wm_spec = _watermark_spec((W, H)) if watermark else None
    _cap_cfg()
    fps = data["fps"]
    t_offset = float(data.get("t0", 0.0) or 0.0)
    clean_first = bool(data.get("clean_first_frame", False))
    thumb_title = data.get("thumb_title")

    def _process_one(idx_src):
        idx, src = idx_src
        bgr = cv2.imread(src, cv2.IMREAD_COLOR)
        rgb_f = bgr[..., ::-1].astype(np.float32) / 255.0
        if preset is not None:
            rgb_f = _grade.grade(rgb_f, preset)
        rgb_u8 = (rgb_f * 255.0 + 0.5).astype(np.uint8)
        t = t_offset + idx / fps
        active, state = _frame_needs_burn(t, caps, flashes, vignettes, speeds, glitches, banners, wm_spec,
                                          clean_first=clean_first, has_thumb_title=bool(thumb_title), impacts=impacts)
        if active:
            pil_rgba = Image.fromarray(rgb_u8, "RGB").convert("RGBA")
            pil_rgba = _burn_pil_rgba(pil_rgba, t, fps, groups, state, wm_spec, thumb_title=thumb_title)
            rgb_u8 = np.asarray(pil_rgba.convert("RGB"), dtype=np.uint8)
        return np.ascontiguousarray(rgb_u8).tobytes()

    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
           "-s", f"{W}x{H}", "-r", str(fps), "-i", "-"] + _codec_args() + [mp4]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    workers = max(1, min(12, (os.cpu_count() or 4) - 1))
    chunk_sz = 48
    try:
        with ThreadPoolExecutor(max_workers=workers) as ex:
            indexed = list(enumerate(src_paths))
            for start in range(0, len(indexed), chunk_sz):
                for raw_bytes in ex.map(_process_one, indexed[start:start + chunk_sz]):
                    proc.stdin.write(raw_bytes)
        proc.stdin.close()
        rc = proc.wait()
        if rc != 0:
            raise subprocess.CalledProcessError(rc, cmd)
    except Exception:
        if proc.poll() is None:
            proc.kill()
        raise


def encode(fdir, mp4, fps):
    """High-quality GPU NVENC encode on RTX GPUs with automatic lossless-grade fallback to libx264."""
    inp = os.path.join(fdir, "%04d.png")
    r = subprocess.run(
        ["ffmpeg", "-v", "error", "-y", "-framerate", str(fps), "-i", inp] + _codec_args() + [mp4],
        check=True,
    )
