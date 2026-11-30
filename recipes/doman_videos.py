#!/usr/bin/env python3
"""Doman-method math videos: counting, addition, subtraction.
Dots flash fast, quantities shown for every term, numerals after quantities.
Each video: intro + cycle (normal) + cycle (faster) + outro, music synced in code."""
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import subprocess, math, os, wave

W, H, FPS = 1920, 1080, 30
SS = 3
OUT = os.path.dirname(os.path.abspath(__file__))
FONT_PATH = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
SPEED2 = 1.35   # second loop speed-up

def hx(c): return tuple(int(c[i:i+2], 16) for i in (1, 3, 5))

# ==================== style packs (brain-flexibility variants) ====================
# Same lesson, different world: colors, background, music key, and entry motion
# rotate daily so the child meets the same concept in many forms.
STYLES = [
    dict(name="sunny", bg=((223, 243, 255), (255, 248, 231)), transpose=0, stars=False,
         palette=["#FF5A5F", "#FF9F1C", "#FFC400", "#37C871", "#1FC8A9",
                  "#2BA9F0", "#5B6CF0", "#9C5BF5", "#F45FC0", "#F2557A"]),
    dict(name="night", bg=((27, 36, 80), (58, 46, 107)), transpose=-3, stars=True,
         palette=["#FF6B9D", "#FFC94D", "#7CFFCB", "#5EDCFF", "#B79CFF",
                  "#FF9F6B", "#6BFF8F", "#FF8A5C", "#FFD400", "#B4FF5C"]),
    dict(name="candy", bg=((255, 233, 243), (237, 228, 255)), transpose=2, stars=False,
         palette=["#F72585", "#FF9F1C", "#FFD166", "#8AC926", "#4CC9F0",
                  "#B388EB", "#FF7EB6", "#5B6CF0", "#43D9AD", "#FF5A5F"]),
    dict(name="meadow", bg=((226, 248, 233), (255, 249, 217)), transpose=5, stars=False,
         palette=["#2E9E5B", "#FFB703", "#FB8500", "#219EBC", "#8ECAE6",
                  "#E76F51", "#9C5BF5", "#F45FC0", "#37C871", "#FF5A5F"]),
    dict(name="ocean", bg=((216, 244, 255), (232, 255, 246)), transpose=-5, stars=False,
         palette=["#0096C7", "#48CAE4", "#FF6B6B", "#FFD166", "#06D6A0",
                  "#118AB2", "#8338EC", "#FF9F1C", "#EF476F", "#00B4D8"]),
]
ENTRIES = ["pop", "drop", "grow"]   # how dots arrive: spring pop / bouncy fall / soft grow
PALETTE = STYLES[0]["palette"]
TRANSPOSE = 0

# ============================ sprites ============================
def make_dot(color, d=170):
    s = d*SS
    im = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    dr = ImageDraw.Draw(im)
    r, g, b = hx(color)
    dr.ellipse([0, 0, s-1, s-1], fill=(max(r-45, 0), max(g-45, 0), max(b-45, 0), 255))
    dr.ellipse([int(s*0.02), 0, int(s*0.98), int(s*0.94)], fill=(r, g, b, 255))
    hl = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    ImageDraw.Draw(hl).ellipse([int(s*0.16), int(s*0.10), int(s*0.55), int(s*0.42)],
                               fill=(255, 255, 255, 130))
    hl = hl.filter(ImageFilter.GaussianBlur(s*0.03))
    return Image.alpha_composite(im, hl).resize((d, d), Image.LANCZOS)

def make_text(text, size, color, stroke=(255, 255, 255), stroke_w=0.08):
    f = ImageFont.truetype(FONT_PATH, size*SS)
    bbox = ImageDraw.Draw(Image.new("RGBA", (10, 10))).textbbox(
        (0, 0), text, font=f, stroke_width=int(size*SS*stroke_w))
    w, h = bbox[2]-bbox[0], bbox[3]-bbox[1]
    pad = int(size*SS*0.15)
    im = Image.new("RGBA", (w+2*pad, h+2*pad), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((pad-bbox[0], pad-bbox[1]), text, fill=color, font=f,
                            stroke_width=int(size*SS*stroke_w), stroke_fill=stroke)
    return im.resize((im.width//SS, im.height//SS), Image.LANCZOS)

def make_star(color, d=140):
    s = d*SS
    im = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    cx = cy = s/2
    pts = []
    for i in range(10):
        ang = -math.pi/2 + i*math.pi/5
        rad = s*0.48 if i % 2 == 0 else s*0.20
        pts.append((cx+rad*math.cos(ang), cy+rad*math.sin(ang)))
    ImageDraw.Draw(im).polygon(pts, fill=color+(255,))
    return im.resize((d, d), Image.LANCZOS)

STAR = make_star((255, 205, 40))

# ============================ background & style init ============================
def make_bg(top, bot):
    col = np.linspace(top, bot, H).astype(np.uint8)
    return Image.fromarray(np.repeat(col[:, None, :], W, axis=1), "RGB").convert("RGBA")

def init_style(style):
    """Build all sprites, background and music key for one style pack."""
    global PALETTE, TRANSPOSE, DOTS, NUMS, NUMS_SMALL, PLUS, MINUS, EQUALS, BG, BOKEH
    PALETTE = style["palette"]
    TRANSPOSE = style["transpose"]
    DOTS = [make_dot(c) for c in PALETTE]
    NUMS = {n: make_text(str(n), 400, hx(PALETTE[(n-1) % 10])) for n in range(1, 11)}
    NUMS_SMALL = {n: make_text(str(n), 150, hx(PALETTE[(n-1) % 10])) for n in range(1, 11)}
    PLUS = make_text("+", 280, hx("#5B6CF0"))
    MINUS = make_text("−", 280, hx("#F2557A"))
    EQUALS = make_text("=", 280, hx("#37C871"))
    BG = make_bg(*style["bg"])
    BOKEH = []
    rng = np.random.default_rng(7)
    if style["stars"]:
        for i in range(16):
            d = int(rng.integers(14, 42))
            b = Image.new("RGBA", (d*3, d*3), (0, 0, 0, 0))
            ImageDraw.Draw(b).ellipse([d, d, 2*d, 2*d], fill=(255, 250, 220, 90))
            b = b.filter(ImageFilter.GaussianBlur(d*0.35))
            BOKEH.append((b, float(rng.uniform(0, W)), float(rng.uniform(0, H)),
                          float(rng.uniform(4, 10)), float(rng.uniform(0, 6.28))))
    else:
        for i in range(9):
            d = int(rng.integers(90, 220))
            c = hx(PALETTE[int(rng.integers(0, 10))])
            p = int(d*0.45); s = d + 2*p
            b = Image.new("RGBA", (s, s), (0, 0, 0, 0))
            ImageDraw.Draw(b).ellipse([p, p, p+d-1, p+d-1], fill=c+(38,))
            b = b.filter(ImageFilter.GaussianBlur(d*0.12))
            BOKEH.append((b, float(rng.uniform(0, W)), float(rng.uniform(0, H)),
                          float(rng.uniform(8, 20)), float(rng.uniform(0, 6.28))))

def draw_bg(t):
    fr = BG.copy()
    for b, x0, y0, amp, ph in BOKEH:
        x = x0 + amp*3*math.sin(0.25*t + ph)
        y = y0 + amp*2*math.cos(0.18*t + ph)
        fr.alpha_composite(b, (int(x) % W - b.width//2, int(y) % H - b.height//2))
    return fr

# ============================ helpers ============================
def ease_back(p):
    s = 1.70158; p -= 1
    return 1 + (s+1)*p**3 + s*p**2

def ease_io(p): return 3*p*p - 2*p*p*p

def ease_out_bounce(p):
    n1, d1 = 7.5625, 2.75
    if p < 1/d1: return n1*p*p
    if p < 2/d1: p -= 1.5/d1; return n1*p*p + 0.75
    if p < 2.5/d1: p -= 2.25/d1; return n1*p*p + 0.9375
    p -= 2.625/d1; return n1*p*p + 0.984375

def paste_scaled(fr, sprite, cx, cy, scale):
    if scale <= 0.01: return
    w = max(2, int(sprite.width*scale)); h = max(2, int(sprite.height*scale))
    sp = sprite.resize((w, h), Image.LANCZOS) if abs(scale-1) > 0.01 else sprite
    fr.alpha_composite(sp, (int(cx-w/2), int(cy-h/2)))

def pop_scale(lf, start_f, dur_f, pulse_t=None, pulse_amp=0.05, pulse_rate=1.8, ph=0.0):
    """0 before start; ease-back pop; then gentle pulse."""
    if lf < start_f: return 0.0
    p = (lf - start_f) / max(dur_f, 1)
    if p < 1: return ease_back(p)
    return 1 + pulse_amp*math.sin(2*math.pi*pulse_rate*(pulse_t or 0) + ph)

def shrink_scale(lf, start_f, dur_f=8):
    """1 before start; shrink to 0."""
    if lf < start_f: return 1.0
    p = min(1, (lf - start_f)/dur_f)
    return max(0.0, 1 - ease_io(p))

def dot_positions(n, y1=400, ya=305, yb=495, pitch=200):
    rows = [min(n, 5), max(0, n-5)]
    ys = [y1] if n <= 5 else [ya, yb]
    pos = []
    for row, cnt in enumerate(rows):
        if cnt == 0: continue
        x0 = W/2 - (cnt-1)*pitch/2
        for k in range(cnt):
            pos.append((x0 + k*pitch, ys[row]))
    return pos

def group_positions(n, cx, pitch=160):
    rows = [min(n, 3), max(0, n-3)]
    ys = [380] if n <= 3 else [305, 455]
    pos = []
    for row, cnt in enumerate(rows):
        if cnt == 0: continue
        x0 = cx - (cnt-1)*pitch/2
        for k in range(cnt):
            pos.append((x0 + k*pitch, ys[row]))
    return pos

# ============================ music ============================
SR = 44100
C4 = 261.626
def st(semi, base=C4): return base * 2**((semi + TRANSPOSE)/12)
SCALE = [0, 2, 4, 5, 7, 9, 11, 12, 14, 16]
CHORDS = [[0, 4, 7], [5, 9, 12], [9, 12, 16], [7, 11, 14]]

def synth(events, dur):
    buf = np.zeros(int(dur*SR) + SR)
    def add(start, sig):
        i = int(start*SR); j = min(len(buf), i+len(sig))
        if j > i: buf[i:j] += sig[:j-i]
    def tone(f, d, amp, decay):
        t = np.arange(int(d*SR))/SR
        sig = (np.sin(2*np.pi*f*t) + 0.4*np.sin(2*np.pi*2*f*t) + 0.15*np.sin(2*np.pi*3*f*t))
        return amp*sig*np.exp(-t*decay)*np.minimum(1, t*250)
    def pad_sig(freqs, d, amp):
        t = np.arange(int(d*SR))/SR
        sig = sum(np.sin(2*np.pi*f*t) for f in freqs)/len(freqs)
        a = np.minimum(t/0.4, 1)*np.minimum((d-t)/0.5, 1).clip(0, 1)
        return amp*sig*a
    for ev in events:
        kind, t0 = ev[0], ev[1]
        if kind == "voice":
            continue
        if kind == "tone":
            _, _, semi, amp, decay, mult = ev
            add(t0, tone(st(semi)*mult, 1.0, amp, decay))
        elif kind == "jingle":
            _, _, semis, step, amp = ev
            for k, ssemi in enumerate(semis):
                add(t0+k*step, tone(st(ssemi), 0.9, amp, 5.5))
        elif kind == "gliss":
            _, _, semis, step, amp = ev
            for k, ssemi in enumerate(semis):
                add(t0+k*step, tone(st(ssemi), 0.35, amp, 12))
        elif kind == "pad":
            _, _, semis, d, amp = ev
            add(t0, pad_sig([st(s2, C4/2) for s2 in semis], d, amp))
    fade = int(1.2*SR)
    buf = buf[:int(dur*SR)]
    buf[-fade:] *= np.linspace(1, 0, fade)
    m = np.max(np.abs(buf))
    if m > 0: buf = 0.55*buf/m
    for ev in events:
        if ev[0] == "voice" and ev[2] in VOICE:
            v = VOICE[ev[2]]; i = int(ev[1]*SR); j = min(len(buf), i+len(v))
            if j > i: buf[i:j] += v[:j-i]
    buf = np.clip(buf, -0.98, 0.98)
    pcm = (buf*32767).astype(np.int16)
    return np.column_stack([pcm, pcm]).ravel().tobytes()

VOICE = {}
def load_voice(folder):
    import soundfile as sf, glob
    for f in glob.glob(os.path.join(folder, "w_*.wav")):
        d, sr = sf.read(f)
        n = int(len(d)*SR/sr)
        d = np.interp(np.linspace(0, len(d)-1, n), np.arange(len(d)), d)
        pk = np.max(np.abs(d)) or 1
        VOICE[os.path.basename(f)[2:-4]] = 0.80*d/pk
NUMW = ["", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten"]

# ============================ segments ============================
# Each segment: (nframes, draw(lf, gt) -> Image, events [(kind, local_t, ...)])

def seg_title(line1, line2=None, dur_f=90, chord=(0, 4, 7)):
    T1 = make_text(line1, 190, hx("#5B6CF0"))
    T2 = make_text(line2, 110, hx("#F45FC0")) if line2 else None
    def draw(lf, gt):
        fr = draw_bg(gt)
        paste_scaled(fr, T1, W/2, 430, pop_scale(lf, 0, 15, gt))
        if T2 is not None and lf > 18:
            paste_scaled(fr, T2, W/2, 680, pop_scale(lf, 18, 15, gt))
        return fr
    ev = [("jingle", 0.15, [0, 4, 7, 12], 0.16, 0.18),
          ("pad", 0.0, list(chord), dur_f/FPS, 0.045)]
    if line1 == "Let's Count!": ev.append(("voice", 0.9, "letscount"))
    if line1 == "Let's Add!": ev.append(("voice", 0.9, "letsadd"))
    if line1 == "Let's Subtract!": ev.append(("voice", 0.9, "letssubtract"))
    return dur_f, draw, ev

def seg_outro(dur_f=120):
    T = make_text("Great Job!", 200, hx("#37C871"))
    spots = [(W/2-560, 300), (W/2+560, 300), (W/2-680, 640), (W/2+680, 640), (W/2, 170)]
    def draw(lf, gt):
        fr = draw_bg(gt)
        paste_scaled(fr, T, W/2, 480, pop_scale(lf, 0, 15, gt))
        for i, (sx, sy) in enumerate(spots):
            d = 8 + i*5
            if lf > d:
                paste_scaled(fr, STAR, sx, sy,
                             pop_scale(lf, d, 12, gt, pulse_amp=0.08, ph=i))
        return fr
    ev = [("jingle", 0.1, [7, 12, 16, 19, 24], 0.12, 0.18),
          ("pad", 0.0, [0, 4, 7, 12], dur_f/FPS, 0.06),
          ("voice", 0.9, "greatjob")]
    return dur_f, draw, ev

def scatter_positions(n, seed, xr=(430, 1490), yr=(190, 590), min_d=185):
    """Doman-style random scatter: non-overlapping random dot positions."""
    r = np.random.default_rng(seed)
    md = min_d
    while True:
        pos, tries = [], 0
        while len(pos) < n and tries < 4000:
            x = r.uniform(*xr); y = r.uniform(*yr)
            if all((x-px)**2 + (y-py)**2 >= md*md for px, py in pos):
                pos.append((x, y))
            tries += 1
        if len(pos) == n:
            return pos
        md *= 0.94  # relax and retry

def seg_count(n, s, chord, pos=None, entry="pop"):
    F = lambda x: max(1, round(x/s))
    pre, pint, hold, nhold = F(12), F(15), F(18), F(48)
    ntf = pre + pint*n + hold
    total = ntf + nhold
    pos = pos if pos is not None else dot_positions(n)
    def draw(lf, gt):
        fr = draw_bg(gt)
        for i in range(n):
            start = pre + pint*i
            if lf < start: continue
            x, y = pos[i]
            if entry == "drop":
                p = min(1, (lf - start)/F(16))
                y = (y - 560) + 560*ease_out_bounce(p)
                sc = 1.0 if p < 1 else 1 + 0.05*math.sin(2*math.pi*1.6*gt + i*0.7)
            elif entry == "grow":
                p = min(1, (lf - start)/F(20))
                sc = ease_io(p)*(1 + 0.12*(1-p)*math.sin(9*p))
                if p >= 1: sc = 1 + 0.05*math.sin(2*math.pi*1.6*gt + i*0.7)
            else:
                sc = pop_scale(lf, start, F(10), gt, ph=i*0.7, pulse_rate=1.6)
            paste_scaled(fr, DOTS[i], x, y, sc)
        sc = pop_scale(lf, ntf, F(12), gt, pulse_amp=0.07, pulse_rate=2.0)
        paste_scaled(fr, NUMS[n], W/2, 790, sc)
        return fr
    ev = [("pad", 0.0, chord, total/FPS, 0.045),
          ("tone", 0.0, chord[0], 0.10, 3.0, 0.25),
          ("tone", total/FPS/2, chord[0], 0.07, 3.0, 0.25)]
    for i in range(n):
        ev.append(("tone", (pre+pint*i)/FPS, SCALE[i], 0.17, 6.5, 1))
    ev.append(("jingle", ntf/FPS, [0, 4, 7, 12], 0.07/max(s*0.8,1), 0.15))
    ev.append(("tone", ntf/FPS, SCALE[n-1]+(12 if n <= 5 else 0), 0.10, 3.5, 1))
    ev.append(("voice", ntf/FPS + 0.05, NUMW[n]))
    return total, draw, ev

def seg_add(a, b, s, chord, seed=None):
    F = lambda x: max(1, round(x/s))
    pre, pint = F(12), F(12)
    t_numA = pre + pint*a + F(6)
    t_plus = t_numA + F(14)
    t_b0 = t_plus + F(14)
    t_numB = t_b0 + pint*b + F(6)
    t_eq = t_numB + F(16)
    t_merge = t_eq + F(14)
    mdur = F(20)
    t_res = t_merge + mdur
    total = t_res + F(50)
    if seed is None:
        posA = group_positions(a, 560)
        posB = group_positions(b, 1360)
        posR = dot_positions(a + b)
    else:
        posA = scatter_positions(a, seed, xr=(330, 800), yr=(200, 500), min_d=140)
        posB = scatter_positions(b, seed+1, xr=(1120, 1590), yr=(200, 500), min_d=140)
        posR = scatter_positions(a+b, seed+2, xr=(430, 1490), yr=(190, 590), min_d=175)
    GSC = 0.80  # group dot scale
    def dot_at(lf, gt, idx, sprite, gpos, rpos, start_f, ph):
        base = pop_scale(lf, start_f, F(9), gt, ph=ph, pulse_rate=1.6)
        if base <= 0: return
        if lf < t_merge:
            paste_scaled(fr_ref[0], sprite, gpos[0], gpos[1], GSC*base)
        elif lf < t_res:
            p = ease_io((lf - t_merge)/mdur)
            x = gpos[0] + (rpos[0]-gpos[0])*p
            y = gpos[1] + (rpos[1]-gpos[1])*p
            paste_scaled(fr_ref[0], sprite, x, y, (GSC + (1-GSC)*p)*base)
        else:
            paste_scaled(fr_ref[0], sprite, rpos[0], rpos[1], base)
    fr_ref = [None]
    def draw(lf, gt):
        fr_ref[0] = draw_bg(gt)
        fr = fr_ref[0]
        for i in range(a):
            dot_at(lf, gt, i, DOTS[i], posA[i], posR[i], pre + pint*i, i*0.7)
        for i in range(b):
            dot_at(lf, gt, a+i, DOTS[5+i], posB[i], posR[a+i], t_b0 + pint*i, (a+i)*0.7)
        sa = pop_scale(lf, t_numA, F(9), gt) * shrink_scale(lf, t_merge, F(8))
        paste_scaled(fr, NUMS_SMALL[a], 560, 640, sa)
        sp = pop_scale(lf, t_plus, F(9), gt, pulse_amp=0.06) * shrink_scale(lf, t_merge, F(8))
        paste_scaled(fr, PLUS, 960, 370, sp)
        sb = pop_scale(lf, t_numB, F(9), gt) * shrink_scale(lf, t_merge, F(8))
        paste_scaled(fr, NUMS_SMALL[b], 1360, 640, sb)
        se = pop_scale(lf, t_eq, F(9), gt, pulse_amp=0.06) * shrink_scale(lf, t_merge+F(6), F(8))
        paste_scaled(fr, EQUALS, 960, 640, se)
        sr = pop_scale(lf, t_res, F(12), gt, pulse_amp=0.07, pulse_rate=2.0)
        paste_scaled(fr, NUMS[a+b], W/2, 800, sr)
        return fr
    ev = [("pad", 0.0, chord, total/FPS, 0.045),
          ("tone", 0.0, chord[0], 0.10, 3.0, 0.25),
          ("tone", total/FPS/2, chord[0], 0.07, 3.0, 0.25)]
    for i in range(a):
        ev.append(("tone", (pre+pint*i)/FPS, SCALE[i], 0.17, 6.5, 1))
    ev.append(("tone", t_numA/FPS, SCALE[a-1]+12, 0.11, 5.0, 1))
    ev.append(("gliss", t_plus/FPS, [7, 12], 0.07, 0.14))
    ev.append(("voice", t_numA/FPS, NUMW[a]))
    ev.append(("voice", t_numB/FPS, NUMW[b]))
    ev.append(("voice", t_res/FPS + 0.05, NUMW[a+b]))
    for i in range(b):
        ev.append(("tone", (t_b0+pint*i)/FPS, SCALE[a+i], 0.17, 6.5, 1))
    ev.append(("tone", t_numB/FPS, SCALE[min(a+b-1, 9)]+12, 0.11, 5.0, 1))
    ev.append(("gliss", t_eq/FPS, [12, 16], 0.07, 0.14))
    ev.append(("gliss", t_merge/FPS, SCALE[:a+b], 0.035, 0.08))
    ev.append(("jingle", t_res/FPS, [0, 4, 7, 12], 0.07, 0.15))
    ev.append(("tone", t_res/FPS, SCALE[min(a+b-1, 9)], 0.10, 3.5, 1))
    return total, draw, ev

def seg_sub(a, b, s, chord, seed=None):
    F = lambda x: max(1, round(x/s))
    pre, pint = F(12), F(12)
    t_numA = pre + pint*a + F(6)
    t_numA_out = t_numA + F(24)
    t_minus = t_numA_out + F(10)
    t_rm0 = t_minus + F(16)
    rint = F(14)
    t_minus_out = t_rm0 + rint*b + F(4)
    t_eq = t_minus_out + F(8)
    t_merge = t_eq + F(16)
    mdur = F(20)
    t_res = t_merge + mdur
    total = t_res + F(50)
    r = a - b
    if seed is None:
        posA = dot_positions(a)
        posR = dot_positions(r)
    else:
        posA = scatter_positions(a, seed, yr=(190, 560))
        posR = scatter_positions(r, seed+1, yr=(190, 560))
    def draw(lf, gt):
        fr = draw_bg(gt)
        for i in range(a):
            base = pop_scale(lf, pre + pint*i, F(9), gt, ph=i*0.7, pulse_rate=1.6)
            if base <= 0: continue
            k = a - 1 - i          # removal order index if this dot is removed
            if i >= r:             # this dot gets removed
                t_rm = t_rm0 + rint*k
                if lf >= t_rm:
                    p = min(1, (lf - t_rm)/F(10))
                    base *= max(0.0, (1-ease_io(p))) * (1 + 0.3*math.sin(6*math.pi*p))
                if base <= 0: continue
                paste_scaled(fr, DOTS[i], posA[i][0], posA[i][1], base)
            else:
                if lf < t_merge:
                    paste_scaled(fr, DOTS[i], posA[i][0], posA[i][1], base)
                elif lf < t_res:
                    p = ease_io((lf - t_merge)/mdur)
                    x = posA[i][0] + (posR[i][0]-posA[i][0])*p
                    y = posA[i][1] + (posR[i][1]-posA[i][1])*p
                    paste_scaled(fr, DOTS[i], x, y, base)
                else:
                    paste_scaled(fr, DOTS[i], posR[i][0], posR[i][1], base)
        sa = pop_scale(lf, t_numA, F(10), gt) * shrink_scale(lf, t_numA_out, F(8))
        paste_scaled(fr, NUMS[a], W/2, 800, sa)
        sm = pop_scale(lf, t_minus, F(9), gt, pulse_amp=0.06) * shrink_scale(lf, t_minus_out, F(8))
        paste_scaled(fr, MINUS, W/2, 800, sm)
        se = pop_scale(lf, t_eq, F(9), gt, pulse_amp=0.06) * shrink_scale(lf, t_merge+F(6), F(8))
        paste_scaled(fr, EQUALS, W/2, 800, se)
        sr = pop_scale(lf, t_res, F(12), gt, pulse_amp=0.07, pulse_rate=2.0)
        paste_scaled(fr, NUMS[r], W/2, 800, sr)
        return fr
    ev = [("pad", 0.0, chord, total/FPS, 0.045),
          ("tone", 0.0, chord[0], 0.10, 3.0, 0.25),
          ("tone", total/FPS/2, chord[0], 0.07, 3.0, 0.25)]
    for i in range(a):
        ev.append(("tone", (pre+pint*i)/FPS, SCALE[i], 0.17, 6.5, 1))
    ev.append(("tone", t_numA/FPS, SCALE[a-1]+12, 0.11, 5.0, 1))
    ev.append(("gliss", t_minus/FPS, [0, -5], 0.09, 0.14))
    ev.append(("voice", t_numA/FPS, NUMW[a]))
    ev.append(("voice", t_res/FPS + 0.05, NUMW[r]))
    for k in range(b):
        ev.append(("tone", (t_rm0+rint*k)/FPS, SCALE[a-1-k], 0.15, 7.0, 1))
    ev.append(("gliss", t_eq/FPS, [12, 16], 0.07, 0.14))
    ev.append(("gliss", t_merge/FPS, SCALE[:max(r,1)], 0.04, 0.08))
    ev.append(("jingle", t_res/FPS, [0, 4, 7, 12], 0.07, 0.15))
    ev.append(("tone", t_res/FPS, SCALE[max(r-1, 0)], 0.10, 3.5, 1))
    return total, draw, ev

# ============================ build ============================
def build(name, segments):
    total_f = sum(seg[0] for seg in segments)
    print(f"{name}: {total_f} frames = {total_f/FPS:.1f}s")
    path = os.path.join(OUT, name + ".mp4")
    tmp_v = os.path.join(OUT, name + "_v.mp4")
    cmd = ["ffmpeg", "-y", "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{W}x{H}",
           "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "fast",
           "-crf", "18", "-pix_fmt", "yuv420p", tmp_v]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL,
                         stderr=subprocess.DEVNULL)
    events, gf = [], 0
    for nf, draw, evs in segments:
        for lf in range(nf):
            p.stdin.write(draw(lf, (gf+lf)/FPS).tobytes())
        off = gf/FPS
        for ev in evs:
            events.append((ev[0], ev[1]+off) + tuple(ev[2:]))
        gf += nf
    p.stdin.close(); p.wait()
    assert p.returncode == 0, name
    wav = os.path.join(OUT, name + ".wav")
    with wave.open(wav, "wb") as wv:
        wv.setnchannels(2); wv.setsampwidth(2); wv.setframerate(SR)
        wv.writeframes(synth(events, total_f/FPS))
    subprocess.run(["ffmpeg", "-y", "-i", tmp_v, "-i", wav, "-c:v", "copy",
                    "-c:a", "aac", "-b:a", "192k", "-shortest", path],
                   check=True, capture_output=True)
    os.remove(tmp_v); os.remove(wav)
    print("DONE", path, round(os.path.getsize(path)/1e6, 1), "MB")

ADD_EQS = [(1, 1), (2, 1), (2, 2), (3, 2), (3, 3), (4, 3), (4, 4), (5, 4), (5, 5), (6, 4)]
SUB_EQS = [(3, 2), (4, 2), (5, 2), (6, 2), (8, 3), (9, 3), (10, 3), (9, 1), (10, 1)]

def counting_scatter_video(seed=1000, name="counting_1_to_10_scatter", entry="pop"):
    segs = [seg_title("Let's Count!", "1  to  10")]
    for loop, sp in ((0, 1.0), (1, SPEED2)):
        for n in range(1, 11):
            # a fresh scatter per number and per loop, like rotating Doman cards
            pos = scatter_positions(n, seed=seed + n*10 + loop)
            segs.append(seg_count(n, sp, CHORDS[(n-1) % 4], pos=pos, entry=entry))
    segs.append(seg_outro())
    build(name, segs)

def pick_add(seed):
    """10 different sums for each date, easy to hard."""
    allp = [(x, y) for x in range(1, 7) for y in range(1, 6) if y <= x and x + y <= 10]
    r = np.random.default_rng(seed)
    idx = sorted(r.choice(len(allp), size=10, replace=False))
    return sorted([allp[i] for i in idx], key=lambda p: (p[0]+p[1], p[0]))

def pick_sub(seed):
    """9 different take-aways for each date, easy to hard."""
    allp = [(x, y) for x in range(2, 11) for y in range(1, 5) if x - y >= 1]
    r = np.random.default_rng(seed)
    idx = sorted(r.choice(len(allp), size=9, replace=False))
    return sorted([allp[i] for i in idx], key=lambda p: (p[0], p[1]))

def addition_video(seed=2000, name="addition_1_to_10_scatter"):
    global ADD_EQS
    if seed != 2000: ADD_EQS = pick_add(seed)
    segs = [seg_title("Let's Add!", "+")]
    for loop, sp in ((0, 1.0), (1, SPEED2)):
        for i, (a, b) in enumerate(ADD_EQS):
            segs.append(seg_add(a, b, sp, CHORDS[i % 4], seed=seed + i*10 + loop*500))
    segs.append(seg_outro())
    build(name, segs)

def subtraction_video(seed=3000, name="subtraction_1_to_10_scatter"):
    global SUB_EQS
    if seed != 3000: SUB_EQS = pick_sub(seed)
    segs = [seg_title("Let's Subtract!", "−")]
    for loop, sp in ((0, 1.0), (1, SPEED2)):
        for i, (a, b) in enumerate(SUB_EQS):
            segs.append(seg_sub(a, b, sp, CHORDS[i % 4], seed=seed + i*10 + loop*500))
    segs.append(seg_outro())
    build(name, segs)

if __name__ == "__main__":
    import sys
    which = sys.argv[1] if len(sys.argv) > 1 else "all"
    seed = int(sys.argv[2]) if len(sys.argv) > 2 else None
    # Style pack and entry motion rotate deterministically with the date seed,
    # so the same lesson keeps appearing in different worlds (brain flexibility).
    if seed:
        style = STYLES[seed % len(STYLES)]
        entry = ENTRIES[(seed // 7) % len(ENTRIES)]
    else:
        style, entry = STYLES[0], "pop"
    load_voice(os.environ.get("VOICE_DIR", os.path.join(OUT, "voice")))
    init_style(style)
    print("style:", style["name"], "| entry:", entry)
    if which == "scatter":
        counting_scatter_video(entry=entry,
                               **({"seed": seed, "name": f"counting_{seed}"} if seed else {}))
    if which == "add":
        addition_video(**({"seed": seed, "name": f"addition_{seed}"} if seed else {}))
    if which == "sub":
        subtraction_video(**({"seed": seed, "name": f"subtraction_{seed}"} if seed else {}))
    if which == "all":
        counting_scatter_video(); addition_video(); subtraction_video()
