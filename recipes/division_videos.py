#!/usr/bin/env python3
"""Baby Math division ("sharing") videos: a big bubble of dots splits into equal small bubbles.
Usage: python3 division_videos.py <YYYYMMDD seed>  -> division_<seed>.mp4
Uses the engine in doman_videos.py (same folder)."""
import sys, math, os
import numpy as np
from PIL import Image, ImageDraw
import doman_videos as d

W, H, FPS, SS = d.W, d.H, d.FPS, d.SS
ALL = [(4, 2), (6, 2), (6, 3), (8, 2), (8, 4), (9, 3), (10, 2), (10, 5)]          # N dots, number of small bubbles

def bubble(radius, rgb):
    s = radius*2*SS
    im = Image.new("RGBA", (s+8*SS, s+8*SS), (0, 0, 0, 0))
    dr = ImageDraw.Draw(im)
    dr.ellipse([4*SS, 4*SS, s+4*SS, s+4*SS], fill=rgb+(46,), outline=rgb+(235,), width=7*SS)
    hl = Image.new("RGBA", im.size, (0, 0, 0, 0))
    ImageDraw.Draw(hl).ellipse([int(s*0.16), int(s*0.10), int(s*0.42), int(s*0.26)], fill=(255, 255, 255, 120))
    im = Image.alpha_composite(im, hl)
    return im.resize((im.width//SS, im.height//SS), Image.LANCZOS)

def ring_positions(q, cx, cy, r):
    if q == 1: return [(cx, cy)]
    return [(cx + r*math.cos(-math.pi/2 + 2*math.pi*i/q), cy + r*math.sin(-math.pi/2 + 2*math.pi*i/q)) for i in range(q)]

def inside_circle(n, seed, cx, cy, R, min_d):
    r = np.random.default_rng(seed); md = min_d
    while True:
        pos, tries = [], 0
        while len(pos) < n and tries < 4000:
            a = r.uniform(0, 2*math.pi); rr = R*math.sqrt(r.uniform(0, 1))
            x, y = cx + rr*math.cos(a), cy + rr*math.sin(a)
            if all((x-px)**2 + (y-py)**2 >= md*md for px, py in pos): pos.append((x, y))
            tries += 1
        if len(pos) == n: return pos
        md *= 0.94

def tray_sprite(w, h, rgb):
    im = Image.new("RGBA", (w*SS, h*SS), (0, 0, 0, 0))
    ImageDraw.Draw(im).rounded_rectangle([3*SS, 3*SS, w*SS-3*SS, h*SS-3*SS], radius=h*SS//2,
                                         fill=rgb+(46,), outline=rgb+(235,), width=7*SS)
    return im.resize((w, h), Image.LANCZOS)

def seg_div(N, k, s, chord, seed, DIV, EQ_S):
    """Sharing: N dots in a tray are dealt one by one into k bubbles; then the dots in ONE bubble
    are counted out loud - that count is the answer."""
    F = lambda x: max(1, round(x/s))
    q = N // k
    TY, BY, DS = 230, 610, 0.5
    tray = tray_sprite(N*100 + 70, 150, d.hx("#5B6CF0"))
    gap = W/(k+1); smallR = int(min(165, gap/2 - 14))
    cxs = [gap*(j+1) for j in range(k)]
    small = [bubble(smallR, d.hx(d.PALETTE[(j*3+1) % 10])) for j in range(k)]
    start = [(W/2 + (i-(N-1)/2)*100, TY) for i in range(N)]
    rr = 0 if q == 1 else min(smallR-58, 40 + 9*q)
    slots = [ring_positions(q, cxs[j], BY, rr) for j in range(k)]
    target = [slots[i % k][i // k] for i in range(N)]          # one for you, one for you ...
    pre, pint = F(14), F(10)
    t_num = pre + pint*N + F(6)
    t_bub = t_num + F(36)
    t_deal0 = t_bub + F(24); dint = F(20); mdur = F(16)
    t_dealt = t_deal0 + dint*N + F(10)
    t_cnt = t_dealt + F(12); cint = F(24)
    t_same = t_cnt + cint*q + F(8)
    t_eq = t_same + F(26)
    total = t_eq + F(84)
    eq_y = 905
    def draw(lf, gt):
        fr = d.draw_bg(gt)
        d.paste_scaled(fr, tray, W/2, TY, d.pop_scale(lf, 0, F(10), gt, pulse_amp=0.0)*d.shrink_scale(lf, t_dealt, F(12)))
        for j in range(k):
            b = d.pop_scale(lf, t_bub + F(4)*j, F(10), gt, pulse_amp=0.015, ph=j)
            if b <= 0: continue
            bump = 0.0
            if lf >= t_same and j > 0: bump = 0.14*max(0.0, 1 - (lf - t_same)/F(16))
            d.paste_scaled(fr, small[j], cxs[j], BY, b*(1 + bump))
        for i in range(N):
            st = pre + pint*i
            if lf < st: continue
            td = t_deal0 + dint*i
            p = 0.0 if lf < td else min(1.0, (lf - td)/mdur)
            e = d.ease_io(p)
            x = start[i][0] + (target[i][0]-start[i][0])*e
            y = start[i][1] + (target[i][1]-start[i][1])*e - 110*math.sin(math.pi*p)
            sc = DS*d.pop_scale(lf, st, F(8), gt, ph=i*0.7, pulse_rate=1.6)
            if i % k == 0:
                tc = t_cnt + cint*(i // k)
                if lf >= tc: sc *= 1 + 0.38*max(0.0, 1 - (lf - tc)/F(14))
            d.paste_scaled(fr, d.DOTS[i % 10], x, y, sc)
        if lf < t_bub + F(10):
            d.paste_scaled(fr, d.NUMS_SMALL[N], W/2, 410, 1.3*d.pop_scale(lf, t_num, F(10), gt)*d.shrink_scale(lf, t_bub, F(8)))
        if t_cnt <= lf < t_eq:
            c = min(q, int((lf - t_cnt)/cint) + 1)
            d.paste_scaled(fr, d.NUMS_SMALL[c], cxs[0], BY - smallR - 72, 0.95*d.pop_scale(lf, t_cnt + cint*(c-1), F(8), gt))
        if lf >= t_eq:
            xs = [W/2-420, W/2-210, W/2, W/2+210, W/2+440]
            d.paste_scaled(fr, d.NUMS_SMALL[N], xs[0], eq_y, 1.2*d.pop_scale(lf, t_eq, F(8), gt))
            d.paste_scaled(fr, DIV, xs[1], eq_y, d.pop_scale(lf, t_eq+F(4), F(8), gt))
            d.paste_scaled(fr, d.NUMS_SMALL[k], xs[2], eq_y, 1.2*d.pop_scale(lf, t_eq+F(8), F(8), gt))
            d.paste_scaled(fr, EQ_S, xs[3], eq_y, d.pop_scale(lf, t_eq+F(12), F(8), gt))
            d.paste_scaled(fr, d.NUMS[q], xs[4], eq_y-10, 0.62*d.pop_scale(lf, t_eq+F(16), F(10), gt, pulse_amp=0.08, pulse_rate=2.0))
        return fr
    ev = [("pad", 0.0, chord, total/FPS, 0.045), ("tone", 0.0, chord[0], 0.10, 3.0, 0.25)]
    for i in range(N):
        ev.append(("tone", (pre+pint*i)/FPS, d.SCALE[i], 0.13, 6.5, 1))
        ev.append(("tone", (t_deal0+dint*i+mdur)/FPS, d.SCALE[(i % k)*2 % 10], 0.13, 7.0, 1))
    ev.append(("voice", t_num/FPS, d.NUMW[N]))
    for c in range(q):
        ev.append(("voice", (t_cnt+cint*c)/FPS, d.NUMW[c+1]))
    ev.append(("gliss", t_same/FPS, [0, 4, 7], 0.07, 0.12))
    ev.append(("jingle", (t_eq+F(16))/FPS, [0, 4, 7, 12], 0.07, 0.15))
    ev.append(("voice", (t_eq+F(16))/FPS + 0.05, d.NUMW[q]))
    return total, draw, ev

def division_video(seed):
    r = np.random.default_rng(seed)
    idx = sorted(r.choice(len(ALL), size=5, replace=False))
    eqs = sorted([ALL[i] for i in idx], key=lambda p: (p[0], p[1]))
    DIV = d.make_text("÷", 190, d.hx("#FF9F1C")); EQ_S = d.make_text("=", 190, d.hx("#37C871"))
    segs = [d.seg_title("Let's Share!", "÷")]
    segs[0][2].append(("voice", 0.9, "letsshare"))
    for loop, sp in ((0, 1.0), (1, 1.15)):
        for i, (N, k) in enumerate(eqs):
            segs.append(seg_div(N, k, sp, d.CHORDS[i % 4], seed + i*10 + loop*500, DIV, EQ_S))
    segs.append(d.seg_outro())
    print("equations:", eqs)
    d.build(f"division_{seed}", segs)

if __name__ == "__main__":
    seed = int(sys.argv[1])
    d.load_voice(os.environ.get("VOICE_DIR", os.path.join(d.OUT, "voice")))
    d.init_style(d.STYLES[seed % len(d.STYLES)])
    division_video(seed)
