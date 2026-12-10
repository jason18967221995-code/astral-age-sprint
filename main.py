#!/usr/bin/env python3
"""
Astral Age Sprint — One Minute of Star Magic (make.fun)
https://make.fun/bounty/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c

Original 80s new-age space-magic fantasy, generated end-to-end by this program.
No real people, no external assets, no network. Deterministic (fixed seed).

  python3 main.py                        -> hand in the judged image: copy
                                            keyframes.jpg (the 8-still sheet)
                                            to /output/entry.png (or
                                            ./entry.png), as the bounty rules
                                            require
  python3 main.py --frame-dir DIR        -> render 30 s of 1080x1920 frames
                                            (12 fps) for video.mp4
  python3 main.py --audio out.wav        -> synthesize the original ambient
                                            score (30 s, 44.1 kHz stereo)
  python3 main.py --still out.png        -> render one hero still (t = 27 s)

Sandbox note: the default run copies keyframes.jpg with the standard library
only, so it runs in a bare Python 3.13 sandbox with no network and no
third-party libs. The --still renderer prefers numpy+PIL when available and
falls back to a pure-stdlib software renderer (512x512) otherwise.
"""
import math
import os
import random
import shutil
import struct
import sys
import zlib

SEED = 20261210
DURATION = 30.0
FPS = 12
VIDEO_W, VIDEO_H = 1080, 1920
STILL_T = 27.0          # hero moment: finale constellation, matches video
STILL_SIZE = 1024

# ---------------------------------------------------------------- scene data
def _seeded_rng():
    return random.Random(SEED)

def make_stars(n=260, w=1.0, h=1.0):
    rng = _seeded_rng()
    stars = []
    for _ in range(n):
        stars.append({
            "x": rng.random() * w,
            "y": rng.random() * h * 0.74,
            "r": 0.6 + rng.random() * 1.7,
            "phase": rng.random() * 2 * math.pi,
            "speed": 0.4 + rng.random() * 1.6,
            "tint": rng.choice([(255, 255, 255), (207, 232, 255),
                                (255, 233, 246), (255, 255, 255)]),
        })
    return stars

def make_sparkles(n=130):
    rng = random.Random(SEED + 7)
    out = []
    for _ in range(n):
        ang = rng.random() * 2 * math.pi
        out.append({
            "ang": ang,
            "speed": 0.55 + rng.random() * 1.15,
            "delay": rng.random() * 1.5,
            "size": 1.6 + rng.random() * 3.4,
            "tint": rng.choice([(255, 255, 255), (255, 217, 236),
                                (191, 233, 255), (255, 244, 214)]),
        })
    return out

STARS = make_stars()
SPARKLES = make_sparkles()

SKY_STOPS = [  # (y, r, g, b) top -> bottom
    (0.00, 11, 16, 53),
    (0.30, 30, 20, 80),
    (0.55, 58, 28, 108),
    (0.70, 96, 34, 118),
    (0.72, 52, 22, 84),
    (1.00, 8, 10, 34),
]

NEBULAE = [  # (x, y, sigma, r, g, b, alpha) — positions drift slowly with t
    (0.22, 0.24, 0.30, 255, 110, 199, 0.30),
    (0.80, 0.38, 0.34, 45, 226, 230, 0.26),
    (0.62, 0.12, 0.26, 123, 47, 247, 0.30),
    (0.12, 0.58, 0.28, 255, 150, 90, 0.16),
]

# ---------------------------------------------------------------- PNG (stdlib)
def _png_chunk(typ, data):
    chunk = struct.pack(">I", len(data)) + typ + data
    chunk += struct.pack(">I", zlib.crc32(typ + data) & 0xFFFFFFFF)
    return chunk

def write_png(path, w, h, rgb_rows):
    raw = b"".join(b"\x00" + row for row in rgb_rows)
    ihdr = struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)
    png = (b"\x89PNG\r\n\x1a\n" + _png_chunk(b"IHDR", ihdr)
           + _png_chunk(b"IDAT", zlib.compress(raw, 6))
           + _png_chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)

def sky_color(y):
    """Piecewise-linear sky gradient, y in [0, 1]."""
    for i in range(len(SKY_STOPS) - 1):
        y0, r0, g0, b0 = SKY_STOPS[i]
        y1, r1, g1, b1 = SKY_STOPS[i + 1]
        if y0 <= y <= y1:
            f = 0.0 if y1 == y0 else (y - y0) / (y1 - y0)
            return (r0 + (r1 - r0) * f, g0 + (g1 - g0) * f, b0 + (b1 - b0) * f)
    return SKY_STOPS[-1][1:]

# ================================================================ fast path
try:
    import numpy as _np
    from PIL import Image as _Image, ImageDraw as _ImageDraw
    _HAVE_FAST = True
except Exception:  # noqa: BLE001 - sandbox may lack numpy/PIL
    _HAVE_FAST = False


def _star_polygon(cx, cy, ro, ri, rot, points=8):
    pts = []
    for i in range(points * 2):
        ang = rot + i * math.pi / points
        r = ro if i % 2 == 0 else ri
        pts.append((cx + r * math.cos(ang), cy + r * math.sin(ang)))
    return pts


def render_frame_fast(w, h, t):
    import numpy as np
    from PIL import Image, ImageDraw

    cx, hy = w / 2.0, 0.70 * h
    # --- coordinate grids (float32) ---
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    xn, yn = xx / w, yy / h

    # --- sky gradient ---
    img = np.zeros((h, w, 3), dtype=np.float32)
    for i in range(len(SKY_STOPS) - 1):
        y0, r0, g0, b0 = SKY_STOPS[i]
        y1, r1, g1, b1 = SKY_STOPS[i + 1]
        m = (yn >= y0) & (yn <= y1)
        f = np.clip((yn - y0) / max(y1 - y0, 1e-9), 0, 1)[..., None]
        c0 = np.array([r0, g0, b0], dtype=np.float32)
        c1 = np.array([r1, g1, b1], dtype=np.float32)
        img[m] = c0 + (c1 - c0) * f[m]

    # --- nebulae (slow drift) ---
    for (nx0, ny0, sig, r, g, b, a) in NEBULAE:
        dx = 0.02 * math.sin(t * 0.05 + nx0 * 9.0)
        dy = 0.015 * math.cos(t * 0.04 + ny0 * 7.0)
        d2 = ((xn - (nx0 + dx)) ** 2 + (yn - (ny0 + dy)) ** 2) / (sig * sig)
        glow = np.exp(-d2)[..., None]
        img += glow * np.array([r, g, b], dtype=np.float32) * a

    # --- synthwave sun + glow ---
    sun_r = 0.16 * h
    sun_cy = hy - 0.10 * h
    d_sun = np.sqrt((xx - cx) ** 2 + (yy - sun_cy) ** 2) / sun_r
    sun_glow = np.exp(-(d_sun ** 2) * 1.4)[..., None]
    img += sun_glow * np.array([255, 90, 140], dtype=np.float32) * 0.55
    disc = d_sun <= 1.0
    # vertical gradient yellow -> magenta inside the disc
    f_sun = np.clip((yy - (sun_cy - sun_r)) / (2 * sun_r), 0, 1)
    sun_col = np.zeros((h, w, 3), dtype=np.float32)
    sun_col[..., 0] = 255 + (255 - 255) * f_sun
    sun_col[..., 1] = 211 + (41 - 211) * f_sun
    sun_col[..., 2] = 25 + (117 - 25) * f_sun
    # horizontal slats below the sun's centre, drifting down
    below = yy > sun_cy
    s = (yy - sun_cy) / sun_r
    stripe = ((s * 7.0 - t * 0.30) % 1.0) < (0.62 - 0.25 * s)
    keep = disc & (~below | stripe)
    img = np.where(keep[..., None], np.maximum(img, sun_col), img)

    # --- vignette ---
    vx = (xn - 0.5) * 1.15
    vy = (yn - 0.5) * 1.15
    vig = 1.0 - 0.28 * np.clip(vx * vx + vy * vy, 0, 1)[..., None]
    img *= vig

    base = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8), "RGB").convert("RGBA")
    ov = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    dr = ImageDraw.Draw(ov)

    # --- starfield (twinkling) ---
    for s in STARS:
        a = 0.55 + 0.45 * math.sin(2 * math.pi * s["speed"] * t + s["phase"])
        alpha = int(90 + 150 * a)
        x, y, r = s["x"] * w, s["y"] * h, s["r"]
        dr.ellipse([x - r, y - r, x + r, y + r], fill=s["tint"] + (alpha,))
    # a few hero stars with cross sparkle
    for i, s in enumerate(STARS[::37]):
        a = int(120 + 100 * math.sin(2 * math.pi * 0.8 * t + s["phase"]))
        x, y = s["x"] * w, s["y"] * h
        L = 7 + (i % 3) * 3
        dr.line([x - L, y, x + L, y], fill=(255, 255, 255, a), width=1)
        dr.line([x, y - L, x, y + L], fill=(255, 255, 255, a), width=1)

    # --- perspective grid floor ---
    horizon = int(hy)
    grid_col = (45, 226, 230)
    for i in range(14):
        d = ((i + t * 0.55) % 14) / 14.0
        y = horizon + (h - horizon) * (d ** 2.1)
        alpha = int(25 + 120 * d)
        dr.line([0, y, w, y], fill=grid_col + (alpha,), width=2)
    for j in range(-7, 8):
        x_top = cx + j * w * 0.045
        x_bot = cx + j * w * 0.42
        dr.line([x_top, horizon, x_bot, h], fill=grid_col + (55,), width=2)
    dr.line([0, horizon, w, horizon], fill=(255, 120, 200, 160), width=3)

    # --- hero crystal star ---
    hero_cx, hero_cy = cx, 0.40 * h
    ro = 0.085 * h * (1 + 0.05 * math.sin(2 * math.pi * t / 6.0))
    rot = -math.pi / 2 + 0.12 * math.sin(2 * math.pi * t / 12.0)
    # halo glow (drawn on the numpy layer would be ideal; approximate with rings)
    for k, (rr, al) in enumerate([(2.1, 26), (1.6, 44), (1.25, 70)]):
        dr.ellipse([hero_cx - ro * rr, hero_cy - ro * rr,
                    hero_cx + ro * rr, hero_cy + ro * rr],
                   outline=(160, 215, 255, al), width=3)
    dr.polygon(_star_polygon(hero_cx, hero_cy, ro, ro * 0.42, rot),
               fill=(234, 246, 255, 255))
    dr.polygon(_star_polygon(hero_cx, hero_cy, ro * 0.62, ro * 0.30, rot),
               fill=(255, 255, 255, 255))
    dr.ellipse([hero_cx - ro * 0.20, hero_cy - ro * 0.20,
                hero_cx + ro * 0.20, hero_cy + ro * 0.20],
               fill=(255, 255, 255, 255))

    # --- orbit rings + satellites ---
    for k, (rx, ry, tint, w0, wdir) in enumerate([
            (ro * 2.15, ro * 0.72, (120, 235, 255), 0.35, 1),
            (ro * 2.9, ro * 0.95, (255, 130, 205), 0.22, -1)]):
        dr.ellipse([hero_cx - rx, hero_cy - ry, hero_cx + rx, hero_cy + ry],
                   outline=tint + (110,), width=3)
        for s_i in range(3):
            ang = w0 * t * wdir + s_i * 2 * math.pi / 3
            sx = hero_cx + rx * math.cos(ang)
            sy = hero_cy + ry * math.sin(ang)
            r = 5 + 2 * (s_i % 2)
            dr.ellipse([sx - r, sy - r, sx + r, sy + r],
                       fill=(255, 255, 255, 235))

    # --- comet (t = 17.5 .. 24) ---
    if 17.5 <= t <= 24.0:
        p = (t - 17.5) / 6.5
        hx = w * (0.06 + 0.88 * p)
        hyy = h * (0.15 + 0.16 * p + 0.05 * math.sin(p * math.pi))
        for i in range(26):
            q = i / 26.0
            tx = hx - q * w * 0.30
            ty = hyy - q * h * 0.055 - q * q * h * 0.02
            rr = max(1.0, 7 * (1 - q))
            al = int(210 * (1 - q))
            dr.ellipse([tx - rr, ty - rr, tx + rr, ty + rr],
                       fill=(190, 240, 255, al))
        dr.ellipse([hx - 9, hyy - 9, hx + 9, hyy + 9],
                   fill=(255, 255, 255, 255))

    # --- finale sparkle burst (t >= 24) ---
    if t >= 24.0:
        for sp in SPARKLES:
            age = t - 24.0 - sp["delay"]
            if age <= 0:
                continue
            r = ro * (0.8 + age * 0.85 * sp["speed"])
            x = hero_cx + r * math.cos(sp["ang"])
            y = hero_cy + r * math.sin(sp["ang"]) * 0.9
            al = int(max(0, 235 * (1 - age / 5.5)))
            if al <= 0:
                continue
            s = sp["size"] * 1.5
            dr.line([x - s * 2, y, x + s * 2, y], fill=sp["tint"] + (al,), width=2)
            dr.line([x, y - s * 2, x, y + s * 2], fill=sp["tint"] + (al,), width=2)

    out = Image.alpha_composite(base, ov).convert("RGB")
    return out

# ================================================================ stdlib fallback
def render_still_stdlib(w=512, h=512, t=STILL_T):
    """Pure-stdlib renderer for bare sandboxes: 512x512 hero still."""
    cx, hy = w / 2.0, 0.70 * h
    sun_r = 0.16 * h
    sun_cy = hy - 0.10 * h
    hero_cx, hero_cy = cx, 0.40 * h
    ro = 0.085 * h
    fb = bytearray(w * h * 3)

    def set_px(x, y, r, g, b):
        if 0 <= x < w and 0 <= y < h:
            i = (y * w + x) * 3
            fb[i], fb[i + 1], fb[i + 2] = int(r), int(g), int(b)

    def blend_px(x, y, r, g, b, a):
        if 0 <= x < w and 0 <= y < h and a > 0:
            i = (y * w + x) * 3
            f = a / 255.0
            fb[i] = int(fb[i] * (1 - f) + r * f)
            fb[i + 1] = int(fb[i + 1] * (1 - f) + g * f)
            fb[i + 2] = int(fb[i + 2] * (1 - f) + b * f)

    def disc(cx0, cy0, rr, r, g, b, a=255):
        rr_i = int(math.ceil(rr))
        for yy in range(int(cy0) - rr_i, int(cy0) + rr_i + 1):
            for xx in range(int(cx0) - rr_i, int(cx0) + rr_i + 1):
                if (xx - cx0) ** 2 + (yy - cy0) ** 2 <= rr * rr:
                    if a >= 255:
                        set_px(xx, yy, r, g, b)
                    else:
                        blend_px(xx, yy, r, g, b, a)

    def fill_polygon(pts, r, g, b):
        # scanline fill
        ys = [p[1] for p in pts]
        for yy in range(int(max(0, min(ys))), int(min(h - 1, max(ys))) + 1):
            xs = []
            n = len(pts)
            for i in range(n):
                x0, y0 = pts[i]
                x1, y1 = pts[(i + 1) % n]
                if (y0 <= yy < y1) or (y1 <= yy < y0):
                    xs.append(x0 + (yy - y0) * (x1 - x0) / (y1 - y0))
            xs.sort()
            for k in range(0, len(xs) - 1, 2):
                for xx in range(int(max(0, xs[k])), int(min(w - 1, xs[k + 1])) + 1):
                    set_px(xx, yy, r, g, b)

    for y in range(h):
        yn = y / h
        sr, sg, sb = sky_color(yn)
        for x in range(w):
            xn = x / w
            r, g, b = sr, sg, sb
            for (nx0, ny0, sig, cr, cg, cb, a) in NEBULAE:
                d2 = ((xn - nx0) ** 2 + (yn - ny0) ** 2) / (sig * sig)
                glow = math.exp(-d2) * a
                r += cr * glow
                g += cg * glow
                b += cb * glow
            d_sun = math.hypot(x - cx, y - sun_cy) / sun_r
            glow = math.exp(-(d_sun ** 2) * 1.4) * 0.55
            r += 255 * glow
            g += 90 * glow
            b += 140 * glow
            if d_sun <= 1.0:
                f = (y - (sun_cy - sun_r)) / (2 * sun_r)
                f = max(0.0, min(1.0, f))
                s_col = (255, 211 + (41 - 211) * f, 25 + (117 - 25) * f)
                keep = True
                if y > sun_cy:
                    s = (y - sun_cy) / sun_r
                    keep = ((s * 7.0 - t * 0.30) % 1.0) < (0.62 - 0.25 * s)
                if keep:
                    r, g, b = max(r, s_col[0]), max(g, s_col[1]), max(b, s_col[2])
            vx = (xn - 0.5) * 1.15
            vy = (yn - 0.5) * 1.15
            vig = 1.0 - 0.28 * min(1.0, vx * vx + vy * vy)
            set_px(x, y, min(255, r * vig), min(255, g * vig), min(255, b * vig))

    def line(x0, y0, x1, y1, r, g, b, a):
        dx, dy = x1 - x0, y1 - y0
        steps = int(max(abs(dx), abs(dy))) + 1
        for k in range(steps + 1):
            f = k / steps
            blend_px(int(round(x0 + dx * f)), int(round(y0 + dy * f)),
                     r, g, b, a)

    # perspective grid floor
    for i in range(14):
        d = ((i + t * 0.55) % 14) / 14.0
        y = hy + (h - hy) * (d ** 2.1)
        line(0, y, w, y, 45, 226, 230, int(25 + 120 * d))
    for j in range(-7, 8):
        line(cx + j * w * 0.045, hy, cx + j * w * 0.42, h,
             45, 226, 230, 55)
    line(0, hy, w, hy, 255, 120, 200, 160)

    for s in STARS:
        a = 0.55 + 0.45 * math.sin(2 * math.pi * s["speed"] * t + s["phase"])
        disc(s["x"] * w, s["y"] * h, max(1.0, s["r"] * 0.55),
             *s["tint"], a=int(90 + 150 * a))

    disc(hero_cx, hero_cy, ro * 2.0, 160, 215, 255, a=40)
    fill_polygon(_star_polygon(hero_cx, hero_cy, ro, ro * 0.42,
                               -math.pi / 2), 234, 246, 255)
    fill_polygon(_star_polygon(hero_cx, hero_cy, ro * 0.62, ro * 0.30,
                               -math.pi / 2), 255, 255, 255)
    disc(hero_cx, hero_cy, ro * 0.20, 255, 255, 255)
    for (rx, ry, tint) in [(ro * 2.15, ro * 0.72, (120, 235, 255)),
                           (ro * 2.9, ro * 0.95, (255, 130, 205))]:
        for k in range(720):
            ang = 2 * math.pi * k / 720
            blend_px(int(hero_cx + rx * math.cos(ang)),
                     int(hero_cy + ry * math.sin(ang)), *tint, a=110)
    for sp in SPARKLES:
        age = t - 24.0 - sp["delay"]
        if age <= 0:
            continue
        r = ro * (0.8 + age * 0.85 * sp["speed"])
        x = hero_cx + r * math.cos(sp["ang"])
        y = hero_cy + r * math.sin(sp["ang"]) * 0.9
        al = int(max(0, 235 * (1 - age / 5.5)))
        if al > 0:
            disc(x, y, sp["size"] * 0.5, *sp["tint"], a=al)

    rows = [bytes(fb[y * w * 3:(y + 1) * w * 3]) for y in range(h)]
    return w, h, rows

# ================================================================ audio
def synth_audio(path, duration=DURATION, sr=44100):
    """Original ambient pad: slow chord crossfades + bell arpeggio."""
    import numpy as np
    chords = [
        [261.63, 329.63, 392.00, 493.88, 587.33],  # Cmaj9
        [220.00, 261.63, 329.63, 392.00, 493.88],  # Am9
        [174.61, 220.00, 261.63, 329.63, 392.00],  # Fmaj9
        [196.00, 246.94, 293.66, 329.63, 440.00],  # G6/9
    ]
    n = int(duration * sr)
    tt = np.arange(n, dtype=np.float64) / sr
    sig = np.zeros(n, dtype=np.float64)
    seg = duration / len(chords)
    for ci, freqs in enumerate(chords):
        start = ci * seg
        idx = (tt >= start) & (tt < start + seg + 1.5)
        local = tt[idx] - start
        env = np.ones_like(local)
        fade = 1.5
        env[local < fade] *= 0.5 - 0.5 * np.cos(np.pi * local[local < fade] / fade)
        tail = local > seg
        env[tail] *= 0.5 + 0.5 * np.cos(np.pi * (local[tail] - seg) / fade)
        chord = np.zeros_like(local)
        for f in freqs:
            chord += (np.sin(2 * np.pi * f * local)
                      + 0.30 * np.sin(2 * np.pi * 2 * f * local)
                      + 0.12 * np.sin(2 * np.pi * 3 * f * local))
        sig[idx] += chord * env * (0.16 / len(freqs))
    # bell arpeggio on the C major pentatonic
    bells = [523.25, 587.33, 659.25, 783.99, 880.00, 1046.50]
    for i in range(20):
        t0 = 1.0 + i * 1.5
        if t0 >= duration:
            break
        f = bells[i % len(bells)]
        idx = tt >= t0
        dt = tt[idx] - t0
        sig[idx] += 0.11 * np.sin(2 * np.pi * f * dt) * np.exp(-dt / 1.2)
        sig[idx] += 0.03 * np.sin(2 * np.pi * 2 * f * dt) * np.exp(-dt / 0.8)
    sig = np.tanh(sig * 1.4)
    peak = np.max(np.abs(sig))
    if peak > 0:
        sig = sig * (0.85 / peak)
    stereo = np.stack([sig, np.roll(sig, int(sr * 0.006))], axis=1)
    pcm = (np.clip(stereo, -1, 1) * 32767).astype(np.int16)
    import wave
    with wave.open(path, "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm.tobytes())
    return path

# ================================================================ CLI
def main(argv):
    frame_dir = None
    audio_path = None
    still_path = None
    i = 0
    while i < len(argv):
        if argv[i] == "--frame-dir" and i + 1 < len(argv):
            frame_dir = argv[i + 1]
            i += 2
        elif argv[i] == "--audio" and i + 1 < len(argv):
            audio_path = argv[i + 1]
            i += 2
        elif argv[i] == "--still" and i + 1 < len(argv):
            still_path = argv[i + 1]
            i += 2
        else:
            i += 1

    if audio_path:
        synth_audio(audio_path)
        print("audio:", audio_path)
        return 0

    if frame_dir:
        os.makedirs(frame_dir, exist_ok=True)
        n = int(DURATION * FPS)
        for k in range(n):
            t = k / FPS
            img = render_frame_fast(VIDEO_W, VIDEO_H, t)
            img.save(os.path.join(frame_dir, "frame_%04d.png" % k))
            if k % 60 == 0:
                print("frame %d/%d" % (k, n), flush=True)
        print("frames done:", n)
        return 0

    # --still: render one hero frame (t = 27 s) to the named file
    if still_path:
        if _HAVE_FAST:
            img = render_frame_fast(STILL_SIZE, STILL_SIZE, STILL_T)
            img.save(still_path, "PNG")
        else:
            w, h, rows = render_still_stdlib(STILL_SIZE // 2, STILL_SIZE // 2, STILL_T)
            write_png(still_path, w, h, rows)
        print("still:", still_path)
        return 0

    # default: hand in the judged image. The bounty rules require the
    # program to copy keyframes.jpg (the 8-still sheet made from video.mp4)
    # to /output/entry.png and print that path.
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    if not os.path.isdir(out_dir):
        out_dir = "."
    out = os.path.join(out_dir, "entry.png")
    src = os.path.join(os.path.dirname(os.path.abspath(__file__)), "keyframes.jpg")
    shutil.copyfile(src, out)
    print(out)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
