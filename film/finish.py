"""Captions, impact frames, watermark and sound on rendered frames: python -m film.finish <episode> <voice dir> <frames dir> <sound.wav> <out.mp4> <fps> <width>"""
import glob
import importlib
import json
import os
import subprocess
import sys
import tempfile
from concurrent.futures import ProcessPoolExecutor

import cv2
import numpy as np

from bounce.tools import post

CAPTION_LINE = .665                           # how far down the picture words sit: on the chest, just under the faces


SWING = .15                                     # seconds a thrown cut takes on each side of it


def grade(a: np.ndarray) -> np.ndarray:
    """Bright anime street: rich colour, violet shadows, glowing lights. a is BGR, 0 to 1."""
    h, w = a.shape[:2]
    glow = cv2.GaussianBlur(np.clip(a - .62, 0, 1) * 1.9, (0, 0), w / 36)
    a = 1 - (1 - a) * (1 - .55 * np.clip(glow, 0, 1))
    grey = a @ np.array([.114, .587, .299], np.float32)
    a = grey[..., None] + (a - grey[..., None]) * 1.34
    a = np.clip(a * 1.06, 0, 1)
    a = a + .34 * (a * a * (3 - 2 * a) - a)
    low = np.clip(1 - grey * 2.6, 0, 1)[..., None]
    return np.clip(a + low * np.array([.050, .004, .026], np.float32), 0, 1).astype(np.float32)


def thrown(a: np.ndarray, kind: str, x: float) -> np.ndarray:
    """Motion of a thrown cut. x runs -1 to 0 before the cut and 0 to 1 after it."""
    h, w = a.shape[:2]
    k = (1 - abs(x)) ** 1.5
    out = np.zeros_like(a)
    n = 14
    for i in range(n):
        q = i / (n - 1) - .5
        if kind == "zoom":
            z = 1 + k * ((.30 if x < 0 else .16) + .22 * q)
            m = np.array([[z, 0, w / 2 * (1 - z)], [0, z, h * .42 * (1 - z)]], np.float32)
        else:
            m = np.array([[1, 0, w * k * ((-.34 if x < 0 else .34) + .34 * q)], [0, 1, 0]], np.float32)
        out += cv2.warpAffine(a, m, (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    return out / n


def faded(a: np.ndarray) -> np.ndarray:
    """An old memory: pale, warm, soft at the edges."""
    h, w = a.shape[:2]
    grey = (a @ np.array([.114, .587, .299], np.float32))[..., None]
    warm = grey ** .82 * np.array([.70, .88, 1.0], np.float32) + np.array([.02, .01, .0], np.float32)
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    edge = np.clip(((x / w - .5) ** 2 * 3.2 + (y / h - .5) ** 2 * 2.2), 0, .55)[..., None]
    return np.clip((a * .5 + warm * .5) * (1 - edge) + np.array([.80, .92, 1.0], np.float32) * edge, 0, 1)


def drenched(a: np.ndarray, x: float) -> np.ndarray:
    """Water hits the lens: covers the picture at the cut, then runs off it. x runs -1 to 1 around the cut."""
    h, w = a.shape[:2]
    rng = np.random.default_rng(5)
    f = cv2.resize(rng.random((11, 7), np.float32), (w, h), interpolation=cv2.INTER_CUBIC) * .7 + cv2.resize(rng.random((34, 20), np.float32), (w, h), interpolation=cv2.INTER_CUBIC) * .3
    f = (f - f.min()) / (f.max() - f.min())
    if x > 0:                                       # runs down and clears from the top
        f = f * .6 + .4 * np.linspace(0, 1, h, dtype=np.float32)[:, None]
    wet = np.clip((f - (abs(x) * 1.15 - .12)) / .05, 0, 1)
    gy, gx = np.gradient(cv2.GaussianBlur(f, (0, 0), w / 90))
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    bent = cv2.remap(a, xx + gx.astype(np.float32) * w * 9, yy + gy.astype(np.float32) * w * 9, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    shine = np.clip((gx + gy) * w * .22, 0, 1)[..., None].astype(np.float32)
    water = bent * .45 + np.array([1.0, .86, .58], np.float32) * .50 + shine * .5
    return np.clip(a * (1 - wet[..., None]) + water * wet[..., None], 0, 1).astype(np.float32)


def passed(a: np.ndarray, x: float) -> np.ndarray:
    """Somebody out of focus walks past the lens and the picture has changed behind them. x runs -1 to 1."""
    h, w = a.shape[:2]
    xx, yy = np.meshgrid(np.linspace(0, 1, w, dtype=np.float32), np.linspace(0, 1, h, dtype=np.float32))
    mid = .5 + x * 1.55 + .05 * np.sin(yy * 5)
    half = .80 + .10 * np.sin(yy * 3.1 + 1)
    body = np.clip((half - np.abs(xx - mid)) / .16, 0, 1)
    body = (body * body * (3 - 2 * body))[..., None]
    cloth = np.array([.17, .10, .13], np.float32) * (.75 + .5 * yy)[..., None]
    return (a * (1 - body) + cloth * body).astype(np.float32)


def develop(path: str, out: str, t: float, cuts: list[tuple[float, str]], past: list[tuple[float, float]], width: int) -> None:
    a = cv2.imread(path).astype(np.float32) / 255
    a = grade(cv2.resize(a, (width, width * 16 // 9), interpolation=cv2.INTER_LANCZOS4)) if a.shape[1] < width else grade(a)
    if any(t0 <= t < t1 for t0, t1 in past):
        a = faded(a)
    for c, kind in cuts:
        x = (t - c) / (SWING if kind != "splash" else .30)
        if -1 < x < 1:
            a = drenched(a, x) if kind == "splash" else passed(a, x) if kind == "pass" else a + (1 - a) * (1 - abs(x)) ** 1.2 if kind == "flash" else thrown(a, kind, x)
    cv2.imwrite(out, (np.clip(a, 0, 1) * 255 + .5).astype(np.uint8))


def main() -> None:
    name, voice, frames, sound, out, fps, width = sys.argv[1:8]
    ep = importlib.import_module("film.episodes." + name)
    with open(os.path.join(voice, "lines.json")) as f:
        lines = json.load(f)
    with open(os.path.join(voice, "words.json")) as f:
        words = json.load(f)
    paths = sorted(glob.glob(os.path.join(frames, "f*.png")))
    numbers = [int(os.path.basename(p)[1:-4]) for p in paths]
    if numbers != list(range(len(numbers))):
        raise ValueError(f"{frames} has missing frames: {len(numbers)} files, last number {numbers[-1] if numbers else None}")
    post.STYLES["word"]["base"] = CAPTION_LINE
    silent = out + ".silent.mp4"
    with tempfile.TemporaryDirectory() as tmp:
        ready = [os.path.join(tmp, os.path.basename(p)) for p in paths]
        cuts, past, n = ep.whips(lines), ep.memories(lines), len(paths)
        with ProcessPoolExecutor(os.cpu_count(), initializer=cv2.setNumThreads, initargs=(1,)) as pool:
            list(pool.map(develop, paths, ready, [i / float(fps) for i in range(n)], [cuts] * n, [past] * n, [int(width)] * n, chunksize=8))
        post.encode_stream(ready, silent, {"fps": float(fps), "captions": [[t0, t1, text, "word", ep.HOT.get(text.strip(".,?!").upper(), tint)] for t0, t1, text, tint in words], "effects": ep.impacts(lines)}, watermark=True, grade_preset="none")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", silent, "-i", sound, "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart", out], check=True)
    os.remove(silent)


if __name__ == "__main__":
    main()
