#!/usr/bin/env python3
"""Baby sensory videos: high-contrast shapes moving to music on a black background.
Usage: python3 sensory_videos.py <seed> <minutes>   -> sensory_<seed>.mp4"""
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
import subprocess, math, os, wave, sys

W, H, FPS, SS = 1920, 1080, 30, 3
OUT = os.path.dirname(os.path.abspath(__file__))
SR = 44100
BPM = 100
BEAT = 60.0/BPM
BRIGHT = ["#FFFFFF", "#FFE600", "#FF3B6B", "#00E5FF", "#7CFF4D", "#FF8A00", "#C56BFF"]

def hx(c): return tuple(int(c[i:i+2], 16) for i in (1, 3, 5))

def shape_sprite(kind, color, d=260):
    s = d*SS
    im = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    dr = ImageDraw.Draw(im)
    c = hx(color) + (255,)
    m = int(s*0.06)
    if kind == "circle":
        dr.ellipse([m, m, s-m, s-m], fill=c)
    elif kind == "square":
        dr.rounded_rectangle([m, m, s-m, s-m], radius=int(s*0.10), fill=c)
    elif kind == "triangle":
        dr.polygon([(s/2, m), (s-m, s-m), (m, s-m)], fill=c)
    elif kind == "star":
        pts = []
        for i in range(10):
            a = -math.pi/2 + i*math.pi/5
            r = s*0.47 if i % 2 == 0 else s*0.20
            pts.append((s/2+r*math.cos(a), s/2+r*math.sin(a)))
        dr.polygon(pts, fill=c)
    elif kind == "heart":
        pts = []
        for i in range(200):
            t = 2*math.pi*i/200
            x = 16*math.sin(t)**3
            y = 13*math.cos(t)-5*math.cos(2*t)-2*math.cos(3*t)-math.cos(4*t)
            pts.append((s/2 + x*s*0.027, s*0.46 - y*s*0.027))
        dr.polygon(pts, fill=c)
    elif kind == "ring":
        dr.ellipse([m, m, s-m, s-m], outline=c, width=int(s*0.12))
    elif kind == "diamond":
        dr.polygon([(s/2, m), (s-m, s/2), (s/2, s-m), (m, s/2)], fill=c)
    return im.resize((d, d), Image.LANCZOS)

KINDS = ["circle", "star", "heart", "square", "triangle", "diamond", "ring"]
SPR = {(k, c): None for k in KINDS for c in BRIGHT}
def spr(k, c):
    if SPR[(k, c)] is None: SPR[(k, c)] = shape_sprite(k, c)
    return SPR[(k, c)]

def paste(fr, sprite, cx, cy, scale=1.0, rot=0.0):
    if scale <= 0.02: return
    sp = sprite
    if abs(rot) > 0.5: sp = sp.rotate(rot, resample=Image.BICUBIC, expand=True)
    w = max(2, int(sp.width*scale)); h = max(2, int(sp.height*scale))
    if abs(scale-1) > 0.01: sp = sp.resize((w, h), Image.BILINEAR)
    fr.alpha_composite(sp, (int(cx-w/2), int(cy-h/2)))

def beat_pulse(t, amt=0.12):
    """1.0 with a quick swell on every beat."""
    ph = (t % BEAT)/BEAT
    return 1 + amt*math.exp(-6*ph)

BLACK = Image.new("RGBA", (W, H), (0, 0, 0, 255))

# ---------------- scenes: each returns draw(t_local, t_global) -> frame ----------------
def scene_bounce(rng):
    n = 5
    ks = list(rng.permutation(KINDS))[:n]; cs = list(rng.permutation(BRIGHT))[:n]
    pos = [(rng.uniform(300, W-300), rng.uniform(250, H-250)) for _ in range(n)]
    vel = []
    for _ in range(n):
        a = rng.uniform(0, 2*math.pi); v = rng.uniform(170, 260)
        vel.append((v*math.cos(a), v*math.sin(a)))
    def tri(x, lo, hi):
        span = hi-lo; y = (x-lo) % (2*span)
        return lo + (y if y < span else 2*span-y)
    def draw(t, gt):
        fr = BLACK.copy()
        for i in range(n):
            x = tri(pos[i][0]+vel[i][0]*t, 140, W-140)
            y = tri(pos[i][1]+vel[i][1]*t, 140, H-140)
            paste(fr, spr(ks[i], cs[i]), x, y, beat_pulse(gt))
        return fr
    return draw

def scene_orbit(rng):
    k = rng.choice(KINDS[:6]); cs = list(rng.permutation(BRIGHT))
    center = spr(rng.choice(["circle", "star", "heart"]), "#FFFFFF")
    def draw(t, gt):
        fr = BLACK.copy()
        paste(fr, center, W/2, H/2, 1.15*beat_pulse(gt, 0.18))
        for i in range(6):
            a = 2*math.pi*i/6 + t*0.9
            r = 380 + 40*math.sin(t*1.3)
            paste(fr, spr(k, cs[i]), W/2+r*1.45*math.cos(a), H/2+r*0.85*math.sin(a), 0.62, rot=-t*60)
        return fr
    return draw

def scene_rings(rng):
    cs = list(rng.permutation(BRIGHT))
    def draw(t, gt):
        fr = BLACK.copy()
        dr = ImageDraw.Draw(fr)
        for i in range(7):
            ph = ((t/ (BEAT*4)) + i/7) % 1.0
            r = int(40 + ph*820)
            wdt = int(26 + 30*(1-ph))
            dr.ellipse([W/2-r, H/2-r, W/2+r, H/2+r], outline=hx(cs[i % 7])+(255,), width=wdt)
        return fr
    return draw

def scene_rise(rng):
    n = 12
    ks = [rng.choice(["circle", "ring", "heart", "star"]) for _ in range(n)]
    cs = [rng.choice(BRIGHT) for _ in range(n)]
    xs = rng.uniform(150, W-150, n); sp = rng.uniform(110, 220, n); ph = rng.uniform(0, H+400, n)
    sz = rng.uniform(0.35, 0.85, n)
    def draw(t, gt):
        fr = BLACK.copy()
        for i in range(n):
            y = H + 200 - ((ph[i] + sp[i]*t) % (H+400))
            x = xs[i] + 60*math.sin(t*1.2 + i)
            paste(fr, spr(ks[i], cs[i]), x, y, sz[i]*beat_pulse(gt, 0.08))
        return fr
    return draw

def scene_checker(rng):
    c1 = hx(rng.choice(BRIGHT[1:])); cell = 216
    big = spr(rng.choice(["star", "heart", "circle"]), "#FFFFFF")
    def draw(t, gt):
        fr = BLACK.copy()
        dr = ImageDraw.Draw(fr)
        flip = int(gt/(BEAT*2)) % 2
        off = (t*60) % (2*cell)
        for r in range(-1, H//cell+2):
            for c in range(-2, W//cell+3):
                if (r + c + flip) % 2 == 0:
                    x0 = c*cell + off - cell
                    dr.rectangle([x0, r*cell, x0+cell, r*cell+cell], fill=(255, 255, 255, 255))
        dr.ellipse([W/2-330, H/2-330, W/2+330, H/2+330], fill=(0, 0, 0, 255))
        paste(fr, shape_cache_color(big, c1), W/2, H/2, 1.5*beat_pulse(gt, 0.2), rot=12*math.sin(t*1.5))
        return fr
    return draw

_cc = {}
def shape_cache_color(sprite, rgb):
    key = (id(sprite), rgb)
    if key not in _cc:
        a = sprite.split()[3]
        im = Image.new("RGBA", sprite.size, rgb+(255,)); im.putalpha(a); _cc[key] = im
    return _cc[key]

def scene_swing(rng):
    ks = list(rng.permutation(KINDS[:6]))[:4]; cs = list(rng.permutation(BRIGHT))[:4]
    def draw(t, gt):
        fr = BLACK.copy()
        for i in range(4):
            x = W*(i+1)/5 + 0
            y = H/2 + 300*math.sin(t*1.6 + i*math.pi/2)
            paste(fr, spr(ks[i], cs[i]), x, y, 1.0 + 0.25*math.sin(t*1.6 + i*math.pi/2 + math.pi/2), rot=20*math.sin(t*1.6+i))
        return fr
    return draw

def scene_grow(rng):
    ks = list(rng.permutation(KINDS[:6])); cs = list(rng.permutation(BRIGHT))
    per = BEAT*4
    def draw(t, gt):
        fr = BLACK.copy()
        i = int(t/per) % 6; p = (t % per)/per
        sc = 0.2 + 3.0*(1-(1-p)**3) if p < 0.8 else 3.2*(1-(p-0.8)/0.2)
        paste(fr, spr(ks[i], cs[i]), W/2, H/2, max(0.05, sc), rot=p*90)
        return fr
    return draw

SCENES = [scene_bounce, scene_orbit, scene_rings, scene_rise, scene_checker, scene_swing, scene_grow]

# ---------------- music ----------------
def music(dur, seed):
    rng = np.random.default_rng(seed)
    n = int(dur*SR); buf = np.zeros(n + SR*2)
    prog = [[0, 4, 7], [9, 12, 16], [5, 9, 12], [7, 11, 14]]
    scale = [0, 2, 4, 7, 9, 12, 14, 16, 19]
    base = 261.626*2**(int(rng.integers(-3, 4))/12)
    def tone(f, d, amp, decay):
        t = np.arange(int(d*SR))/SR
        return amp*(np.sin(2*np.pi*f*t)+0.35*np.sin(4*np.pi*f*t))*np.exp(-t*decay)*np.minimum(1, t*300)
    def add(t0, sig):
        i = int(t0*SR); j = min(len(buf), i+len(sig))
        if j > i: buf[i:j] += sig[:j-i]
    nb = int(dur/BEAT)+1
    for b in range(nb):
        ch = prog[(b//4) % 4]; t0 = b*BEAT
        add(t0, tone(base/2*2**(ch[0]/12), 0.9, 0.22, 4))                 # bass on the beat
        add(t0+BEAT/2, tone(base*2**(ch[(b % 2)+1]/12), 0.5, 0.10, 9))    # offbeat chime
        if b % 2 == 0:
            add(t0, tone(base*2*2**(scale[int(rng.integers(0, 9))]/12), 1.2, 0.16, 3.5))  # melody
        else:
            add(t0, tone(base*2*2**(scale[int(rng.integers(0, 9))]/12), 0.6, 0.10, 6))
    buf = buf[:n]
    fade = int(2*SR); buf[-fade:] *= np.linspace(1, 0, fade); buf[:SR//2] *= np.linspace(0, 1, SR//2)
    buf = 0.8*buf/np.max(np.abs(buf))
    pcm = (buf*32767).astype(np.int16)
    return np.column_stack([pcm, pcm]).ravel().tobytes()

def build(seed, minutes):
    rng = np.random.default_rng(seed)
    scene_len = BEAT*32            # 19.2 s per scene at 100 bpm
    nsc = max(1, int(minutes*60/scene_len))   # stay just under the requested length
    order = []
    while len(order) < nsc:
        perm = list(rng.permutation(len(SCENES)))
        if order and perm[0] == order[-1]: perm = perm[1:] + perm[:1]
        order += perm
    order = order[:nsc]
    name = f"sensory_{seed}"
    tmp = os.path.join(OUT, name+"_v.mp4"); path = os.path.join(OUT, name+".mp4")
    p = subprocess.Popen(["ffmpeg", "-y", "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{W}x{H}", "-r", str(FPS),
                          "-i", "-", "-c:v", "libx264", "-preset", "fast", "-crf", "24", "-pix_fmt", "yuv420p", tmp],
                         stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    nf = int(scene_len*FPS); xf = 12
    for si, idx in enumerate(order):
        draw = SCENES[idx](np.random.default_rng(seed*100+si))
        for f in range(nf):
            t = f/FPS; gt = si*scene_len + t
            fr = draw(t, gt)
            k = min(f, nf-1-f)
            if k < xf:   # fade through black between scenes
                fr = Image.blend(BLACK, fr, (k+1)/(xf+1))
            p.stdin.write(fr.tobytes())
    p.stdin.close(); p.wait(); assert p.returncode == 0
    dur = nsc*scene_len
    wav = os.path.join(OUT, name+".wav")
    with wave.open(wav, "wb") as wv:
        wv.setnchannels(2); wv.setsampwidth(2); wv.setframerate(SR); wv.writeframes(music(dur, seed))
    subprocess.run(["ffmpeg", "-y", "-i", tmp, "-i", wav, "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
                    "-shortest", "-movflags", "+faststart", path], check=True, capture_output=True)
    os.remove(tmp); os.remove(wav)
    print("DONE", path, round(dur, 1), "s", round(os.path.getsize(path)/1e6, 1), "MB")

if __name__ == "__main__":
    build(int(sys.argv[1]) if len(sys.argv) > 1 else 1, float(sys.argv[2]) if len(sys.argv) > 2 else 2.0)
