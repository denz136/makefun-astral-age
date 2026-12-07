#!/usr/bin/env python3
"""Astral Age: 'Star Chant' — 80s New Age space-magic fantasy pilot (render tool).
numpy + Pillow render, pure procedural: no borrowed assets, no real people.
Frames -> PNG, WAV synth audio, then ffmpeg -> video.mp4 (H.264+AAC 1080x1920)."""
import math, os, subprocess, sys, wave, struct
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

W, H = 1080, 1920
FPS = 24
DUR = 60.0
NF = int(DUR*FPS)
OUT = os.path.dirname(os.path.abspath(__file__))
FRAMES = os.path.join(OUT, "frames")

rng = np.random.default_rng(7)

# ---- static layers ----
YS, XS = np.mgrid[0:H, 0:W].astype(np.float32)
U = XS/W; V = YS/H

def fbm2d(coords, octaves=5, seed=0, freq=4.0):
    """coords: (2,NH,NW) uv. cheap tiling value-noise fbm via numpy."""
    out = np.zeros((coords.shape[1], coords.shape[2]), np.float32)
    amp, f = 0.5, freq
    r = np.random.default_rng(seed)
    for o in range(octaves):
        # grid random phase approach: sum of sines (fast, smooth)
        for k in range(3):
            ax, ay, ph = r.uniform(0.5,2.5)*f, r.uniform(0.5,2.5)*f, r.uniform(0,6.28)
            out += amp*np.sin(coords[0]*ax*2*np.pi/W + ph)*np.cos(coords[1]*ay*2*np.pi/H)
        amp *= 0.55; f *= 1.9
    return out

NEB = fbm2d(np.stack([U, V]), 5, seed=42, freq=2.0)
NEB2 = fbm2d(np.stack([U, V]), 4, seed=1234, freq=5.0)
np.save(os.path.join(OUT,'neb.npy'), NEB); np.save(os.path.join(OUT,'neb2.npy'), NEB2)
print("nebula layers done", NEB.shape)

def nebula(t):
    """rgb float HxWx3 given time t"""
    off = int((t*6)) % H
    n = np.roll(NEB, off, axis=0)
    n2 = np.roll(NEB2, int(off*1.7) % H, axis=0)
    mag = np.clip(n*1.5 - 0.2, 0, 1)**1.2
    r = np.clip(0.22 + 0.85*mag + 0.18*n2, 0, 1)
    g = np.clip(0.10 + 0.50*mag*mag + 0.12*n2, 0, 1)
    b = np.clip(0.40 + 0.55*n + 0.25*n2, 0, 1)
    return r, g, b

# stars: fixed positions
NS = 900
sx = rng.integers(0, W, NS); sy = rng.integers(0, H, NS)
sb = rng.uniform(0.3, 1.0, NS); sc = rng.uniform(0, 1, NS)
star_img = np.zeros((H, W), np.float32)
star_img[sy, sx] = sb
star_col = np.stack([sc, sc*0.9, np.ones(NS)], 1)  # bluish white
print("stars done")

def glow_points(points, radius=14):
    im = Image.new('L', (W, H), 0)
    d = ImageDraw.Draw(im)
    for x, y, b in points:
        rr = radius
        d.ellipse([x-rr, y-rr, x+rr, y+rr], fill=int(255*b))
    return np.asarray(im.filter(ImageFilter.GaussianBlur(radius)), np.float32)/255.0

def sigil(cx, cy, R, rot, color, img_arr, alpha=1.0):
    """draw glowing sigil: ring + runes; color rgb floats"""
    im = Image.new('L', (W, H), 0)
    d = ImageDraw.Draw(im)
    d.ellipse([cx-R, cy-R, cx+R, cy+R], outline=255, width=4)
    d.ellipse([cx-R*0.7, cy-R*0.7, cx+R*0.7, cy+R*0.7], outline=160, width=2)
    for k in range(8):
        a = rot + k*math.pi/4
        x1, y1 = cx+R*0.7*math.cos(a), cy+R*0.7*math.sin(a)
        x2, y2 = cx+R*1.0*math.cos(a), cy+R*1.0*math.sin(a)
        d.line([x1,y1,x2,y2], fill=255, width=3)
    g = np.asarray(im.filter(ImageFilter.GaussianBlur(3)), np.float32)/255.0
    for c in range(3):
        img_arr[..., c] = np.clip(img_arr[..., c] + g*color[c]*alpha, 0, 1)

def draw_traveller(arr, px, py, s, alpha):
    """hooded traveller with staff-lantern; s = height in px"""
    im = Image.new('L', (W, H), 0)
    d = ImageDraw.Draw(im)
    # cloak
    d.polygon([(px, py-s*0.5), (px-s*0.32, py+s*0.5), (px+s*0.32, py+s*0.5)], fill=255)
    d.ellipse([px-s*0.17, py-s*0.62, px+s*0.17, py-s*0.30], fill=255)  # hood
    d.ellipse([px-s*0.08, py-s*0.52, px+s*0.08, py-s*0.38], fill=0)    # face shadow
    m = np.asarray(im, np.float32)/255.0
    mask = np.asarray(Image.fromarray((m*255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(2)), np.float32)/255.0
    for c, col in enumerate([(0.05,0.02,0.10)]):
        pass
    cloak_col = np.array([0.07, 0.04, 0.16])
    for c in range(3):
        arr[..., c] = arr[..., c]*(1-mask*alpha) + cloak_col[c]*mask*alpha
    # lantern glow
    lx, ly = px + s*0.42, py - s*0.05
    lg = glow_points([(lx, ly, 1.0)], radius=int(s*0.10))
    for c, col in enumerate([1.0, 0.85, 0.45]):
        arr[..., c] = np.clip(arr[..., c] + lg*col*alpha, 0, 1)

def chrome_portal(arr, cx, cy, R, t, alpha):
    """80s chrome ring portal with perspective grid"""
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    dx, dy = xx-cx, yy-cy
    rr = np.hypot(dx, dy)/R
    ring = np.exp(-((rr-1.0)**2)/0.004)
    sheen = 0.5+0.5*np.sin(np.arctan2(dy, dx)*3 + t*2)
    col = [0.4+0.6*sheen, 0.8+0.2*sheen, np.full_like(sheen, 1.0)]
    for c in range(3):
        arr[..., c] = np.clip(arr[..., c]*(1-ring*alpha) + col[c]*ring*alpha, 0, 1)
    # inner glow
    inner = np.exp(-(rr**2)/0.25)
    for c, col2 in enumerate([0.35, 0.15, 0.6]):
        arr[..., c] = np.clip(arr[..., c] + inner*col2*alpha, 0, 1)

def title_glyphs(arr, t, alpha):
    im = Image.new('L', (W, H), 0)
    d = ImageDraw.Draw(im)
    try:
        from PIL import ImageFont
        f = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 88)
    except Exception:
        f = None
    d.text((W//2, int(H*0.40)), "ASTRAL AGE", font=f, anchor="mm", fill=255)
    d.text((W//2, int(H*0.47)), "STAR  CHANT", font=f, anchor="mm", fill=180)
    g = np.asarray(im.filter(ImageFilter.GaussianBlur(4)), np.float32)/255.0
    for c, col in enumerate([0.9, 0.5, 1.0]):
        arr[..., c] = np.clip(arr[..., c] + g*col*alpha, 0, 1)

def render_frame(idx, path):
    t = idx/FPS
    ph = t/DUR
    r, g, b = nebula(t*0.5)
    # stars twinkle
    tw = 0.75+0.25*np.sin(t*3 + np.arange(NS))
    bright = np.clip(sb*tw, 0, 1)
    arr = np.stack([r, g, b], -1)
    arr[sy, sx, :] = np.clip(arr[sy, sx, :] + bright[:, None]*star_col, 0, 1)

    # --- shot plan (60s): title 0-5, portal 5-16, traveller+sigils 16-30,
    #     crystal flight 30-44, chrome canyon 44-55, finale traveller 55-60
    if t < 5.5:
        a = min(t/1.0, (5.5-t)/1.5, 1.0)
        chrome_portal(arr, W//2, int(H*0.33), 120+int(40*math.sin(t*2)), t, a*0.8)
        title_glyphs(arr, t, max(0.0, a))
    elif t < 16:
        a = min((t-4.5)/1.5, 1.0)
        R = 90 + int(140*clamp01((t-5.5)/6))
        chrome_portal(arr, W//2, int(H*0.35), R, t, a)
        if t > 9:
            sa = min((t-9)/2, 1.0)
            draw_traveller(arr, W//2, int(H*0.72), 260, sa)
    elif t < 30:
        a = 1.0
        rot = t*1.2
        for (cx, cy, RR) in [(W*0.32, H*0.30, 150), (W*0.68, H*0.42, 110), (W*0.5, H*0.62, 170)]:
            sigil(cx+18*math.sin(t*0.8+cx), cy+18*math.cos(t*0.7+cy), RR, rot, (1.0, 0.75, 0.3), arr, 0.85)
        draw_traveller(arr, W//2 + int(40*math.sin(t*0.9)), int(H*0.80), 280, 1.0)
    elif t < 44:
        # crystal monolith field
        for k in range(5):
            cx = W*(0.15+0.18*k) + 25*math.sin(t*0.7+k)
            cy = H*(0.35+0.08*((k*7)%3))
            s = 120+40*((k*13)%5)
            im = Image.new('L', (W, H), 0); d = ImageDraw.Draw(im)
            d.polygon([(cx, cy-s), (cx-s*0.4, cy), (cx+s*0.4, cy)], fill=int(140+60*math.sin(t*2+k)))
            gg = np.asarray(im.filter(ImageFilter.GaussianBlur(6)), np.float32)/255.0
            for c, col in enumerate([0.4, 0.9, 1.0]):
                arr[..., c] = np.clip(arr[..., c] + gg*col*0.8, 0, 1)
        if t > 36:
            draw_traveller(arr, W//2, int(H*0.82), 300, min((t-36)/2, 1.0))
    elif t < 55:
        # chrome canyon: perspective floor grid
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        horizon = H*0.45
        persp = np.clip((yy-horizon)/(H-horizon), np.float32(1e-4), np.float32(1.0))
        grid = ((xx/W*8 + t*0.6) % 1.0 < 0.06) | (np.abs(((persp*6 - t*0.35) % 1.0) - 0.5) < 0.03)
        gg = (grid & (yy > horizon)).astype(np.float32)
        fade = np.clip(1.3-persp, 0, 1)
        for c, col in enumerate([0.2, 0.8, 0.9]):
            arr[..., c] = np.clip(arr[..., c] + gg*fade*col*0.6, 0, 1)
        if t > 47:
            draw_traveller(arr, W//2, int(H*0.78), 320, min((t-47)/2, 1.0))
    else:
        # finale: traveller before giant portal, sigils converge
        chrome_portal(arr, W//2, int(H*0.34), 300, t, 0.9)
        rot = t*2
        for (cx, cy, RR) in [(W*0.2, H*0.5, 120), (W*0.8, H*0.5, 120)]:
            sigil(cx, cy, RR, rot, (1.0, 0.8, 0.35), arr, 0.7)
        draw_traveller(arr, W//2, int(H*0.78), 340, 1.0)

    # vignette
    vig = 1.0 - 0.35*np.clip(np.hypot((U-0.5)*2, (V-0.5)*2)-0.3, 0, 1)
    arr *= vig[..., None]
    Image.fromarray((arr*255).astype(np.uint8)).save(path)

def clamp01(x): return max(0.0, min(1.0, x))

if __name__ == "__main__":
    os.makedirs(FRAMES, exist_ok=True)
    a, b = int(sys.argv[1]), int(sys.argv[2])
    for i in range(a, min(b, NF)):
        render_frame(i, os.path.join(FRAMES, f"f{i:05d}.png"))
    print("frames", a, b, "done")
