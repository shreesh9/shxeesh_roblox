"""Anime expressions for the sculpted cast: same eyes and colours as the cast sheet, drawn per feeling and mouth shape."""
import math
import os
from collections.abc import Callable
from dataclasses import dataclass, replace

from mathutils import Vector
from PIL import Image, ImageDraw, ImageFilter

from cast import kit
from cast.kit import hexc

S = 1536
CACHE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".cache", "faces")
Pt = tuple[float, float]


@dataclass(frozen=True)
class Look:
    """One expression. Heights are studs from the eye centre; brows are (inner, outer) lift."""
    top: float = .016
    bot: float = -.056
    iris: float = .066
    gaze: Pt = (0., 0.)
    brow: Pt = (-.004, .0)
    shut: str = ""                 # "", "happy", "calm", "squeeze"
    mouth: str = "flat"
    shine: int = 1                 # 1 normal, 3 puppy eyes
    blush: float = .45
    tears: int = 0                 # 1 welling, 2 streaming
    twitch: bool = False
    lines: bool = False            # gloomy strokes over the brow
    dot: bool = False              # blank shocked eyes


LOOKS: dict[str, Look] = {
    "calm": Look(),
    "deadpan": Look(top=.006, gaze=(0, -.004), brow=(.004, .004), blush=.25),
    "soft": Look(top=.040, mouth="smile", shine=2, blush=.7),
    "happy": Look(shut="happy", mouth="smile", blush=.8, brow=(.03, .03)),
    "hopeful": Look(top=.082, bot=-.078, iris=.086, shine=3, mouth="smile", blush=.9, brow=(.050, .022)),
    "shocked": Look(top=.090, bot=-.082, iris=.046, mouth="gape", blush=.2, brow=(.055, .050), dot=True, lines=True),
    "stunned": Look(top=.078, bot=-.072, iris=.060, mouth="small", blush=.5, brow=(.045, .045)),
    "angry": Look(top=.046, bot=-.058, iris=.062, mouth="grit", blush=.55, brow=(-.040, .045)),
    "fume": Look(top=.056, bot=-.062, iris=.066, mouth="pout", blush=1., brow=(-.030, .040)),
    "rant": Look(top=.060, bot=-.066, iris=.070, mouth="frown", blush=.6, brow=(-.016, .034)),
    "smug": Look(top=.022, bot=-.050, iris=.064, mouth="smirk", blush=.4, brow=(-.012, .030)),
    "teary": Look(top=.066, bot=-.074, iris=.082, shine=3, mouth="wobble", blush=.9, brow=(.050, -.014), tears=1),
    "crying": Look(top=.050, bot=-.070, iris=.078, shine=3, mouth="wobble", blush=1., brow=(.055, -.020), tears=2),
    "panic": Look(top=.078, bot=-.070, iris=.050, mouth="wobble", blush=1., brow=(.050, .030), lines=True),
    "shy": Look(top=.030, bot=-.056, iris=.068, gaze=(.030, -.008), mouth="small", blush=1.5, brow=(.030, .004)),
    "twitch": Look(top=.030, bot=-.050, iris=.050, mouth="full", blush=.2, brow=(.030, -.010), twitch=True),
    "sad": Look(top=.026, bot=-.056, iris=.070, gaze=(0, -.014), mouth="frown", blush=.5, brow=(.044, -.014), shine=2),
    "squeeze": Look(shut="squeeze", mouth="grit", blush=1.2, brow=(-.03, .03)),
}
STYLE: dict[str, tuple[str, str, bool]] = {        # iris, brow colour, girl lashes
    "shxeesh": ("#d01525", "#140f14", False), "mia": ("#b81c26", "#1a1216", True), "max": ("#b81a22", "#140f14", False),
    "zoe": ("#b0212f", "#1a1216", True), "lily": ("#c8202a", "#1a1216", True), "leo": ("#b81f28", "#8d6c4c", False),
}
LINE = (12, 8, 11, 255)


def _px(x: float, z: float) -> Pt:
    return (S * (.5 + x / .9), S * (.5 - z / .9))


def _curve(pts: list[Pt]) -> list[Pt]:
    return [_px(x, z) for x, z in kit.catmull([Vector((a, b, 0)) for a, b in pts], 48)[:, :2]]


def _rgb(h: str) -> tuple[int, int, int]:
    r, g, b = (int(v * 255) for v in hexc(h))
    return r, g, b


def _scale(c: tuple[int, int, int], k: float, add: int) -> tuple[int, int, int, int]:
    r, g, b = (min(255, int(v * k + add)) for v in c)
    return r, g, b, 255


def _mouth(d: ImageDraw.ImageDraw, im: Image.Image, shape: str, level: int) -> None:
    """Rest shape at level 0; talking opens it to level 1 or 2."""
    z, w = -.182, int(S * .0095)
    dark, red = (58, 14, 24, 255), (214, 92, 104, 255)

    def cave(hw: float, top: float, low: float, teeth: bool) -> None:
        upper = _curve([(-hw, top - .004), (0, top + .004), (hw, top - .004)])
        lower = _curve([(hw, top - .004), (hw * .62, top - low * .8), (0, top - low), (-hw * .62, top - low * .8), (-hw, top - .004)])
        m = Image.new("L", im.size, 0)
        ImageDraw.Draw(m).polygon(upper + lower, fill=255)
        ins = Image.new("RGBA", im.size, dark)
        e = ImageDraw.Draw(ins)
        x, y = _px(0, top - low * 1.02)
        r = S * hw * .9 / .9
        e.ellipse((x - r, y - r * .55, x + r, y + r * .75), fill=red)
        if teeth:
            x0, y0 = _px(-hw, top + .01)
            x1, y1 = _px(hw, top - .016)
            e.rectangle((x0, y0, x1, y1), fill=(250, 244, 244, 255))
        im.paste(ins, (0, 0), m)
        d.line(upper + lower + upper[:1], fill=LINE, width=max(4, w // 2), joint="curve")
    if shape == "gape" or level == 2:
        cave(.052 if shape != "gape" else .046, z + .030, .088 if shape != "gape" else .098, shape != "gape")
    elif level == 1:
        cave(.040, z + .014, .044, True)
    elif shape == "small":
        x, y = _px(0, z)
        d.ellipse((x - S * .017, y - S * .019, x + S * .017, y + S * .019), fill=dark, outline=LINE, width=w // 2)
    elif shape == "grit":
        box = [_px(-.056, z + .020), _px(.056, z - .024)]
        d.rounded_rectangle((*box[0], *box[1]), radius=S * .014, fill=(250, 244, 244, 255), outline=LINE, width=w // 2)
        d.line([_px(-.054, z - .002), _px(.054, z - .002)], fill=LINE, width=w // 3)
        for x in (-.028, 0, .028):
            d.line([_px(x, z + .018), _px(x, z - .022)], fill=LINE, width=w // 3)
    else:
        pts = {"flat": [(-.040, z - .002), (0, z + .004), (.040, z - .002)],
               "smile": [(-.050, z + .012), (-.024, z - .012), (.024, z - .012), (.050, z + .012)],
               "frown": [(-.044, z - .014), (0, z + .010), (.044, z - .014)],
               "smirk": [(-.044, z - .006), (.0, z - .008), (.040, z + .008), (.062, z + .026)],
               "pout": [(-.036, z - .010), (-.018, z + .010), (0, z - .002), (.018, z + .010), (.036, z - .010)],
               "wobble": [(-.052, z - .006), (-.032, z + .009), (-.012, z - .006), (.010, z + .009), (.032, z - .006), (.052, z + .007)],
               "full": [(-.050, z + .002), (-.022, z - .010), (.022, z + .006), (.050, z - .006)]}[shape]
        d.line(_curve(pts), fill=LINE, width=w, joint="curve")


def _eye(im: Image.Image, s: int, k: Look, iris: tuple[int, int, int], lash: bool) -> None:
    cx, cz = s * .205, .010
    d = ImageDraw.Draw(im)

    def q(pts: list[Pt]) -> list[Pt]:
        return [(cx + s * a, cz + b) for a, b in pts]
    if k.shut:
        arc = {"happy": [(-.098, -.030), (-.05, .030), (.05, .034), (.118, -.020)], "calm": [(-.098, .0), (-.04, -.030), (.05, -.030), (.118, .004)],
               "squeeze": [(.110, .046), (-.060, .002), (.110, -.046)]}[k.shut]
        line = [_px(*p) for p in q(arc)] if k.shut == "squeeze" else _curve(q(arc))
        d.line(line, fill=LINE, width=int(S * .022), joint="curve")
        return
    top = k.top * (.35 if k.twitch and s > 0 else 1)
    bot = k.bot
    up = [(-.105, -.012), (-.066, top * .78), (.0, top), (.070, top * .86), (.118, .004)]
    white = _curve(q(up)) + _curve(q([(.118, .004), (.088, bot * .74), (.02, bot), (-.06, bot * .88), (-.105, -.012)]))
    eye = Image.new("L", im.size, 0)
    ImageDraw.Draw(eye).polygon(white, fill=255)
    ball = Image.new("RGBA", im.size, (244, 238, 241, 255))
    e = ImageDraw.Draw(ball)
    x, y = _px(cx - s * .004 + k.gaze[0], cz + (top + bot) * .28 + k.gaze[1])
    r = k.iris / .9 * S

    def blob(dx: float, dy: float, rx: float, ry: float, c: tuple[int, int, int, int]) -> None:
        e.ellipse((x + r * (dx - rx), y + r * (dy - ry), x + r * (dx + rx), y + r * (dy + ry)), fill=c)
    blob(0, 0, 1, 1.06, _scale(iris, .30, 0))
    blob(0, .02, .90, .96, _scale(iris, 1, 0))
    blob(0, .45, .72, .48, _scale(iris, 1, 48))
    if k.dot:
        blob(0, 0, .30, .34, _scale(iris, .15, 0))
    else:
        blob(0, -.06, .36, .44, _scale(iris, .22, 0))
    lid = Image.new("RGBA", im.size, (0, 0, 0, 0))
    ImageDraw.Draw(lid).polygon([(a, b + S * .020) for a, b in white[:48]] + [(white[47][0], 0), (white[0][0], 0)], fill=(20, 5, 12, 150))
    ball = Image.alpha_composite(ball, lid.filter(ImageFilter.GaussianBlur(S * .005)))
    e = ImageDraw.Draw(ball)
    w = (255, 246, 248, 255)
    blob(-.38, -.42, .26, .28, w)
    if k.shine > 1:
        blob(.36, .40, .15, .16, w)
    if k.shine > 2:
        blob(-.36, -.40, .36, .38, w)
        blob(.42, .36, .20, .22, w)
        blob(-.30, .56, .11, .12, w)
    if k.tears:
        yb = _px(0, cz + bot * .55)[1]
        e.ellipse((x - r * 1.9, yb, x + r * 1.9, yb + r * 1.6), fill=(214, 236, 255, 190))
    im.paste(ball, (0, 0), eye)
    d = ImageDraw.Draw(im)
    t = .030 if lash else .026
    hi = [(-.118, -.020), (-.068, top * .78 + t), (.0, top + t * 1.15), (.078, top * .86 + t * 1.2), (.134, .016 + t * .4), (.162, -.004)]
    lo = [(.162, -.004), (.118, -.002), (.070, top * .86 - .004), (.0, top - .004), (-.066, top * .78 - .004), (-.118, -.020)]
    d.polygon(_curve(q(hi)) + _curve(q(lo)), fill=LINE)
    if lash:
        for a, b, c in ((.120, .012, .050), (.096, top * .7 + .012, .040)):
            d.polygon([_px(*p) for p in q([(a - .022, b), (a + .030, b + c * .72), (a + .010, b - .012)])], fill=LINE)
    d.line(_curve(q([(.124, -.010), (.092, bot * .78), (.02, bot - .004), (-.05, bot * .92)])), fill=(70, 30, 38, 225), width=int(S * .0052), joint="curve")
    if top > .012:
        d.line(_curve(q([(-.080, top * .8 + t + .016), (0, top + t + .024), (.10, top * .8 + t + .014)])), fill=(96, 62, 70, 170), width=int(S * .0045))


def draw(path: str, who: str, k: Look, level: int) -> str:
    iris_h, brow_h, lash = STYLE[who]
    im = Image.new("RGBA", (S, S), (233, 213, 210, 0))
    soft = Image.new("RGBA", (S, S), (222, 92, 104, 0))
    b = ImageDraw.Draw(soft)
    for s in (-1, 1):
        x, y = _px(s * .245, -.088)
        b.ellipse((x - S * .088, y - S * .034, x + S * .088, y + S * .034), fill=(226, 84, 98, min(255, int(190 * k.blush))))
    im = Image.alpha_composite(im, soft.filter(ImageFilter.GaussianBlur(S * .018)))
    d = ImageDraw.Draw(im)
    if k.blush > .85:
        for s in (-1, 1):
            for i in range(3):
                x = s * .245 + (i - 1) * .034
                d.line([_px(x - .010, -.104), _px(x + .010, -.072)], fill=(206, 54, 74, 220), width=int(S * .0052))
    for s in (-1, 1):
        _eye(im, s, k, _rgb(iris_h), lash)
        d = ImageDraw.Draw(im)
        z = .128 + max(0., k.top - .02) * .55
        a, o = k.brow
        pts = [(-.088, z + a), (.0, z + .018 + (a + o) / 2), (.112, z + o)]
        th = .013 if lash else .019
        d.polygon(_curve([(s * .205 + s * p, q) for p, q in pts]) + _curve([(s * .205 + s * p, q - th) for p, q in pts][::-1]), fill=(*_rgb(brow_h), 255))
        if k.tears == 2:
            x0, x1 = s * .185, s * .245
            d.polygon([_px(x0, -.05), _px(x1, -.05), *_curve([(x1, -.05), (x1 + s * .012, -.18), (x1, -.34)]), *_curve([(x0, -.34), (x0 - s * .006, -.18), (x0, -.05)])], fill=(206, 234, 255, 225))
        elif k.tears == 1:
            x, y = _px(s * .300, -.050)
            r = S * .020
            d.ellipse((x - r, y - r, x + r, y + r), fill=(214, 238, 255, 245), outline=(120, 170, 215, 255), width=4)
            d.ellipse((x - r * .5, y - r * .6, x, y - r * .1), fill=(255, 255, 255, 255))
    if k.lines:
        shade = Image.new("RGBA", (S, S), (0, 0, 0, 0))
        g = ImageDraw.Draw(shade)
        for i in range(9):
            x = .10 + i * .036
            g.line([_px(x, .34), _px(x, .17 - .03 * math.sin(i * 1.9))], fill=(70, 70, 130, 130), width=int(S * .005))
        im = Image.alpha_composite(im, shade)
        d = ImageDraw.Draw(im)
    _mouth(d, im, k.mouth, level)
    im.resize((768, 768), Image.LANCZOS).save(path)
    return path


def draw_noob(path: str, k: Look, level: int) -> str:
    """The yellow classic keeps dot eyes, so feelings come from eye size, brows, tears and mouth."""
    im = Image.new("RGBA", (S, S), (232, 184, 15, 0))
    d = ImageDraw.Draw(im)
    big = 1 + max(0., k.top - .016) * 9
    ink = (16, 12, 8, 255)
    for s in (-1, 1):
        x, y = _px(s * .118, .055)
        r = S * .027 * big
        if k.shut:
            d.line(_curve([(s * .118 - .05, .035), (s * .118, .075), (s * .118 + .05, .035)]), fill=ink, width=int(S * .014))
        else:
            d.ellipse((x - r, y - r * 1.25, x + r, y + r * 1.25), fill=ink)
            d.ellipse((x - r * .55, y - r * .9, x + r * .05, y - r * .2), fill=(255, 250, 225, 255))
            if k.shine > 2:
                d.ellipse((x + r * .05, y + r * .25, x + r * .55, y + r * .75), fill=(255, 250, 225, 255))
        a, o = k.brow
        z = .135 + .03 * (big - 1)
        d.polygon([_px(s * .045, z + a), _px(s * .195, z + o + .018), _px(s * .190, z + o - .014), _px(s * .055, z + a - .024)], fill=ink)
        if k.tears:
            x, y = _px(s * .185, -.030)
            r = S * .026
            d.polygon([(x, y - r * 2), (x + r * .9, y - r * .2), (x - r * .9, y - r * .2)], fill=(150, 214, 255, 255))
            d.ellipse((x - r, y - r, x + r, y + r), fill=(150, 214, 255, 255))
            d.ellipse((x - r * .5, y - r * .3, x, y + r * .2), fill=(255, 255, 255, 255))
    _mouth(d, im, k.mouth, level)
    im.resize((768, 768), Image.LANCZOS).save(path)
    return path


def face(who: str, look: str, level: int) -> str:
    """Path of the PNG for a feeling and mouth opening (0 rest, 1 talking, 2 shouting), drawn once."""
    os.makedirs(CACHE, exist_ok=True)
    path = os.path.join(CACHE, f"{who}_{look}_{level}.png")
    if not os.path.exists(path):
        k = BLINK if look == "blink" else LOOKS[look]
        draw_noob(path, k, level) if who == "noob" else draw(path, who, k, level)
    return path


BLINK = replace(LOOKS["calm"], shut="calm")
Draw = Callable[[str, str, Look, int], str]
