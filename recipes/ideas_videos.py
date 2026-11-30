#!/usr/bin/env python3
"""Baby Math "math idea" videos. Usage: python3 ideas_videos.py <type> <YYYYMMDD seed>  -> <type>_<seed>.mp4
Types: weigh (heavier/lighter), tall (taller/shorter), halves, pattern, sort, sides.
Uses the engine in doman_videos.py (same folder) and the voice clips in ./voice."""
import sys, math, os
import numpy as np
from PIL import Image, ImageDraw
import doman_videos as d

W, H, FPS, SS = d.W, d.H, d.FPS, d.SS
COL = {"red": (255, 90, 95), "blue": (43, 169, 240), "yellow": (255, 196, 0), "green": (55, 200, 113)}
PURPLE = (156, 91, 245)

def poly_pts(n, cx, cy, r, rot=-90.0):
    return [(cx + r*math.cos(math.radians(rot + 360*i/n)), cy + r*math.sin(math.radians(rot + 360*i/n))) for i in range(n)]

def shape_pts(kind, s):
    c = s/2
    if kind == "triangle": return poly_pts(3, c, c*1.12, c*0.94)
    if kind == "square": return [(s*0.08, s*0.08), (s*0.92, s*0.08), (s*0.92, s*0.92), (s*0.08, s*0.92)]
    if kind == "pentagon": return poly_pts(5, c, c*1.03, c*0.92)
    if kind == "hexagon": return poly_pts(6, c, c, c*0.92, rot=0)
    if kind == "star":
        return [(c + (c*0.94 if i % 2 == 0 else c*0.40)*math.cos(-math.pi/2 + i*math.pi/5),
                 c*1.04 + (c*0.94 if i % 2 == 0 else c*0.40)*math.sin(-math.pi/2 + i*math.pi/5)) for i in range(10)]
    if kind == "heart":
        pts = []
        for i in range(160):
            t = 2*math.pi*i/160
            x = 16*math.sin(t)**3; y = 13*math.cos(t) - 5*math.cos(2*t) - 2*math.cos(3*t) - math.cos(4*t)
            pts.append((c + x*s*0.0275, s*0.46 - y*s*0.0275))
        return pts
    return None

def shape_img(kind, rgb, dpx=220):
    s = dpx*SS
    im = Image.new("RGBA", (s, s), (0, 0, 0, 0)); dr = ImageDraw.Draw(im)
    dark = tuple(max(c-55, 0) for c in rgb)
    if kind == "circle":
        dr.ellipse([s*0.05, s*0.05, s*0.95, s*0.95], fill=rgb+(255,), outline=dark+(255,), width=int(s*0.03))
    else:
        pts = shape_pts(kind, s)
        dr.polygon(pts, fill=rgb+(255,))
        dr.line(pts + [pts[0], pts[1]], fill=dark+(255,), width=int(s*0.03), joint="curve")
    return im.resize((dpx, dpx), Image.LANCZOS)

def rrect(w, h, rgb, alpha=255, outline=None, radius=None):
    im = Image.new("RGBA", (w*SS, h*SS), (0, 0, 0, 0))
    ImageDraw.Draw(im).rounded_rectangle([2*SS, 2*SS, w*SS-2*SS, h*SS-2*SS], radius=(radius or min(w, h)//4)*SS,
                                         fill=rgb+(alpha,), outline=(outline+(255,)) if outline else None, width=5*SS)
    return im.resize((w, h), Image.LANCZOS)

def compare(fr, lf, gt, t_cmp, a, b, GT, LT, y=900, sc=0.55, dx=300):
    if lf < t_cmp: return
    d.paste_scaled(fr, d.NUMS[a], W/2 - dx, y, sc*d.pop_scale(lf, t_cmp, 10, gt))
    d.paste_scaled(fr, GT if a > b else LT, W/2, y, 0.85*d.pop_scale(lf, t_cmp + 22, 10, gt, pulse_amp=0.08, pulse_rate=2.0))
    d.paste_scaled(fr, d.NUMS[b], W/2 + dx, y, sc*d.pop_scale(lf, t_cmp + 56, 10, gt))

def compare_events(ev, t_cmp, a, b):
    ev.append(("voice", t_cmp/FPS, d.NUMW[a]))
    ev.append(("voice", (t_cmp+22)/FPS, "isgreaterthan" if a > b else "islessthan"))
    ev.append(("voice", (t_cmp+56)/FPS, d.NUMW[b]))
    ev.append(("jingle", (t_cmp+56)/FPS, [0, 4, 7, 12], 0.07, 0.13))

def base_events(chord, total):
    return [("pad", 0.0, chord, total/FPS, 0.045), ("tone", 0.0, chord[0], 0.10, 3.0, 0.25)]

# ------------------------------------------------------------------ weigh
def seg_weigh(a, b, chord, GT, LT, P):
    cx, py, L = W/2, 330, 430
    step = 18
    tA = 30; t_na = tA + step*a + 4; tB = t_na + 26; t_nb = tB + step*b + 4
    t_tilt = t_nb + 24; t_cmp = t_tilt + 44; total = t_cmp + 118
    def slot(i): return ((i % 3 - 1)*74, -(i // 3)*66)
    def draw(lf, gt):
        fr = d.draw_bg(gt)
        e = 0.0 if lf < t_tilt else d.ease_io(min(1.0, (lf - t_tilt)/30))
        th = math.radians(13)*e*(1 if a > b else -1)                 # positive = left side goes down
        d.paste_scaled(fr, P["stand"], cx, py + 165, 1.0)
        beam = P["beam"].rotate(math.degrees(th), resample=Image.BICUBIC, expand=True)
        fr.alpha_composite(beam, (int(cx - beam.width/2), int(py - beam.height/2)))
        ends = [(cx - L*math.cos(th), py + L*math.sin(th)), (cx + L*math.cos(th), py - L*math.sin(th))]
        for side, (n, t0, tn) in enumerate(((a, tA, t_na), (b, tB, t_nb))):
            ex, ey = ends[side]
            d.paste_scaled(fr, P["pan"], ex, ey + 115, 1.0)
            for i in range(n):
                ts = t0 + step*i
                if lf < ts: continue
                p = min(1.0, (lf - ts)/12)
                sx, sy = slot(i)
                y = ey + 150 + sy - 300*(1 - d.ease_out_bounce(p))
                d.paste_scaled(fr, d.DOTS[(i + side*5) % 10], ex + sx, y, 0.40)
            if lf >= tn:
                d.paste_scaled(fr, d.NUMS_SMALL[n], ex + (-250 if side == 0 else 250), ey + 120, 1.2*d.pop_scale(lf, tn, 9, gt))
        compare(fr, lf, gt, t_cmp, a, b, GT, LT, y=905)
        return fr
    ev = base_events(chord, total)
    for n, t0 in ((a, tA), (b, tB)):
        for i in range(n):
            ev.append(("tone", (t0+step*i)/FPS, d.SCALE[i], 0.13, 6.5, 1)); ev.append(("voice", (t0+step*i)/FPS, d.NUMW[i+1]))
    ev.append(("gliss", t_tilt/FPS, [7, 4, 0] if a > b else [0, 4, 7], 0.09, 0.14))
    compare_events(ev, t_cmp, a, b)
    return total, draw, ev

def weigh_video(seed):
    r = np.random.default_rng(seed)
    GT = d.make_text(">", 300, d.hx("#FF5A5F")); LT = d.make_text("<", 300, d.hx("#5B6CF0"))
    beam = rrect(900, 26, (120, 110, 150), radius=12)
    st = Image.new("RGBA", (260*SS, 330*SS), (0, 0, 0, 0))
    ImageDraw.Draw(st).polygon([(130*SS, 0), (250*SS, 320*SS), (10*SS, 320*SS)], fill=(150, 140, 180, 255))
    stand = st.resize((260, 330), Image.LANCZOS)
    pn = Image.new("RGBA", (330*SS, 250*SS), (0, 0, 0, 0)); dr = ImageDraw.Draw(pn)
    dr.line([(165*SS, 0), (14*SS, 160*SS)], fill=(120, 110, 150, 255), width=5*SS)
    dr.line([(165*SS, 0), (316*SS, 160*SS)], fill=(120, 110, 150, 255), width=5*SS)
    dr.chord([6*SS, 70*SS, 324*SS, 246*SS], 0, 180, fill=(120, 110, 150, 255))
    pan = pn.resize((330, 250), Image.LANCZOS)
    P = dict(beam=beam, stand=stand, pan=pan)
    segs = [d.seg_title("Let's Weigh!", "heavy or light?")]; segs[0][2].append(("voice", 0.9, "letsweigh"))
    used = set()
    for i in range(5):
        while True:
            a, b = int(r.integers(1, 10)), int(r.integers(1, 10))
            if a != b and (a, b) not in used: break
        used.add((a, b)); print("weigh", a, b)
        segs.append(seg_weigh(a, b, d.CHORDS[i % 4], GT, LT, P))
    segs.append(d.seg_outro()); d.build(f"weigh_{seed}", segs)

# ------------------------------------------------------------------ tall
def seg_tall(a, b, chord, GT, LT, blocks, ground, ci):
    GY, BH, step = 770, 66, 18
    xs = [560, 1360]
    tA = 24; t_na = tA + step*a + 4; tB = t_na + 26; t_nb = tB + step*b + 4
    t_cmp = t_nb + 34; total = t_cmp + 118
    def draw(lf, gt):
        fr = d.draw_bg(gt)
        d.paste_scaled(fr, ground, W/2, GY + 10, 1.0)
        for side, (n, t0, tn) in enumerate(((a, tA, t_na), (b, tB, t_nb))):
            for i in range(n):
                ts = t0 + step*i
                if lf < ts: continue
                p = min(1.0, (lf - ts)/12)
                y = GY - BH/2 - i*BH - 320*(1 - d.ease_out_bounce(p))
                d.paste_scaled(fr, blocks[(ci + side*3 + i) % len(blocks)], xs[side], y, 1.0)
            if lf >= tn:
                d.paste_scaled(fr, d.NUMS_SMALL[n], xs[side] + 190, GY - n*BH/2, 1.25*d.pop_scale(lf, tn, 9, gt))
        compare(fr, lf, gt, t_cmp, a, b, GT, LT, y=930, sc=0.5)
        return fr
    ev = base_events(chord, total)
    for n, t0 in ((a, tA), (b, tB)):
        for i in range(n):
            ev.append(("tone", (t0+step*i)/FPS, d.SCALE[i], 0.13, 6.5, 1)); ev.append(("voice", (t0+step*i)/FPS, d.NUMW[i+1]))
    compare_events(ev, t_cmp, a, b)
    return total, draw, ev

def tall_video(seed):
    r = np.random.default_rng(seed)
    GT = d.make_text(">", 300, d.hx("#FF5A5F")); LT = d.make_text("<", 300, d.hx("#5B6CF0"))
    blocks = [rrect(170, 66, d.hx(c), outline=(255, 255, 255), radius=14) for c in d.PALETTE]
    ground = rrect(1500, 18, (150, 140, 180), radius=9)
    segs = [d.seg_title("Let's Build!", "tall or short?")]; segs[0][2].append(("voice", 0.9, "letsbuild"))
    used = set()
    for i in range(5):
        while True:
            a, b = int(r.integers(1, 10)), int(r.integers(1, 10))
            if a != b and (a, b) not in used: break
        used.add((a, b)); print("tall", a, b)
        segs.append(seg_tall(a, b, d.CHORDS[i % 4], GT, LT, blocks, ground, int(r.integers(0, 10))))
    segs.append(d.seg_outro()); d.build(f"tall_{seed}", segs)

# ------------------------------------------------------------------ halves
def seg_half(kind, rgb, chord, HALF):
    D = 460; cy = 400
    whole = shape_img(kind, rgb, D)
    left = whole.crop((0, 0, D//2, D)); right = whole.crop((D//2, 0, D, D))
    t_line, t_split, t_lab, t_join = 54, 96, 132, 222
    total = t_join + 90
    def draw(lf, gt):
        fr = d.draw_bg(gt)
        if lf < t_split:
            d.paste_scaled(fr, whole, W/2, cy, d.pop_scale(lf, 0, 12, gt, pulse_amp=0.0))
            if lf >= t_line:
                p = min(1.0, (lf - t_line)/24)
                dr = ImageDraw.Draw(fr); y0 = cy - D/2 - 30; y1 = y0 + (D + 60)*p; y = y0
                while y < y1:
                    dr.rectangle([W/2 - 5, y, W/2 + 5, min(y + 26, y1)], fill=(255, 255, 255, 255)); y += 44
        else:
            if lf < t_join: off = 170*d.ease_io(min(1.0, (lf - t_split)/24))
            else: off = 170*(1 - d.ease_io(min(1.0, (lf - t_join)/24)))
            fr.alpha_composite(left, (int(W/2 - D/2 - off), int(cy - D/2)))
            fr.alpha_composite(right, (int(W/2 + off), int(cy - D/2)))
            if t_lab <= lf < t_join:
                for sgn in (-1, 1):
                    d.paste_scaled(fr, HALF, W/2 + sgn*(off + D/4), cy + D/2 + 150, d.pop_scale(lf, t_lab + (0 if sgn < 0 else 14), 10, gt))
        return fr
    ev = base_events(chord, total)
    ev.append(("voice", 12/FPS, "onewhole")); ev.append(("gliss", t_line/FPS, [12, 9, 7, 4, 0], 0.10, 0.10))
    ev.append(("jingle", t_split/FPS, [0, 7], 0.12, 0.14)); ev.append(("voice", t_lab/FPS, "twohalves"))
    ev.append(("jingle", (t_join+24)/FPS, [0, 4, 7, 12], 0.07, 0.13)); ev.append(("voice", (t_join+26)/FPS, "onewhole"))
    return total, draw, ev

def halves_video(seed):
    r = np.random.default_rng(seed)
    HALF = d.make_text("½", 230, d.hx("#FF9F1C"))
    kinds = list(r.permutation(["circle", "square", "heart", "triangle", "star", "hexagon"]))[:6]
    segs = [d.seg_title("Halves!", "two equal parts")]; segs[0][2].append(("voice", 0.9, "letshalves"))
    for i, k in enumerate(kinds):
        segs.append(seg_half(str(k), d.hx(d.PALETTE[int(r.integers(0, 10))]), d.CHORDS[i % 4], HALF))
    segs.append(d.seg_outro()); d.build(f"halves_{seed}", segs)

# ------------------------------------------------------------------ pattern
def seg_pattern(names, sprites, chord, QM):
    xs = [330 + i*210 for i in range(7)]; y = 430; step = 22
    t0 = 16; t_q = t0 + step*6 + 8; t_ans = t_q + 84; total = t_ans + 84
    def draw(lf, gt):
        fr = d.draw_bg(gt)
        for i in range(6):
            ts = t0 + step*i
            if lf >= ts: d.paste_scaled(fr, sprites[names[i]], xs[i], y, d.pop_scale(lf, ts, 9, gt, pulse_amp=0.03, ph=i))
        if t_q <= lf < t_ans:
            d.paste_scaled(fr, QM, xs[6], y, d.pop_scale(lf, t_q, 9, gt, pulse_amp=0.12, pulse_rate=2.0))
        if lf >= t_ans:
            d.paste_scaled(fr, sprites[names[6]], xs[6], y, 1.25*d.pop_scale(lf, t_ans, 10, gt, pulse_amp=0.08, pulse_rate=2.0))
        return fr
    ev = base_events(chord, total)
    order = sorted(set(names))
    for i in range(6):
        ev.append(("tone", (t0+step*i)/FPS, d.SCALE[order.index(names[i])*2], 0.14, 6.0, 1))
        ev.append(("voice", (t0+step*i)/FPS, names[i]))
    ev.append(("voice", t_q/FPS, "whatcomesnext"))
    ev.append(("jingle", t_ans/FPS, [0, 4, 7, 12], 0.07, 0.14)); ev.append(("voice", t_ans/FPS + 0.05, names[6]))
    return total, draw, ev

def pattern_video(seed):
    r = np.random.default_rng(seed)
    QM = d.make_text("?", 230, d.hx("#FF9F1C"))
    color_spr = {n: shape_img("circle", c, 160) for n, c in COL.items()}
    shape_spr = {n: shape_img(n, PURPLE, 170) for n in ["circle", "square", "triangle", "star", "heart"]}
    structs = ["AB", "AB", "AAB", "ABC", "ABB", "ABC"]
    segs = [d.seg_title("What Comes Next?", "find the pattern")]; segs[0][2].append(("voice", 0.9, "letspattern"))
    for i, stc in enumerate(structs):
        spr = color_spr if i % 2 == 0 else shape_spr
        pick = [str(x) for x in r.permutation(list(spr.keys()))][:len(set(stc))]
        m = dict(zip(sorted(set(stc)), pick))
        names = [m[stc[j % len(stc)]] for j in range(7)]
        print("pattern", names)
        segs.append(seg_pattern(names, spr, d.CHORDS[i % 4], QM))
    segs.append(d.seg_outro()); d.build(f"pattern_{seed}", segs)

# ------------------------------------------------------------------ sort
def seg_sort(items, labels, chord, binspr):
    """items: list of (sprite, bin 0/1, voice name); labels: (sprite0, sprite1) shown above the bins."""
    n = len(items); step = 40
    sx = [W/2 + (i - (n-1)/2)*200 for i in range(n)]; sy = 230
    bx = [560, 1360]; by = 720
    cnt = [0, 0]; tgt = []
    for spr, b, nm in items:
        k = cnt[b]; cnt[b] += 1
        tgt.append((bx[b] + (k % 4 - 1.5)*152, by + 20))
    t0 = 44; t_end = t0 + step*n + 10; total = t_end + 96
    def draw(lf, gt):
        fr = d.draw_bg(gt)
        for b in range(2):
            d.paste_scaled(fr, binspr, bx[b], by, d.pop_scale(lf, 6, 10, gt, pulse_amp=0.0))
            d.paste_scaled(fr, labels[b], bx[b], by - 215, 0.62*d.pop_scale(lf, 14, 10, gt, pulse_amp=0.0))
            if lf >= t_end:
                d.paste_scaled(fr, d.NUMS_SMALL[cnt[b]], bx[b], by + 235, 1.2*d.pop_scale(lf, t_end + b*16, 9, gt))
        for i, (spr, b, nm) in enumerate(items):
            a = d.pop_scale(lf, 4 + i*3, 9, gt, pulse_amp=0.0)
            if a <= 0: continue
            ts = t0 + step*i
            p = 0.0 if lf < ts else min(1.0, (lf - ts)/20)
            e = d.ease_io(p)
            x = sx[i] + (tgt[i][0] - sx[i])*e
            y = sy + (tgt[i][1] - sy)*e - 90*math.sin(math.pi*p)
            d.paste_scaled(fr, spr, x, y, a)
        return fr
    ev = base_events(chord, total)
    for i, (spr, b, nm) in enumerate(items):
        ev.append(("tone", (t0+step*i+20)/FPS, d.SCALE[0 if b == 0 else 4], 0.14, 6.0, 1))
        ev.append(("voice", (t0+step*i)/FPS, nm))
    ev.append(("jingle", t_end/FPS, [0, 4, 7, 12], 0.07, 0.13))
    return total, draw, ev

def sort_video(seed):
    r = np.random.default_rng(seed)
    binspr = rrect(680, 250, (91, 108, 240), alpha=46, outline=(91, 108, 240), radius=50)
    segs = [d.seg_title("Let's Sort!", "who goes where?")]; segs[0][2].append(("voice", 0.9, "letssort"))
    modes = ["size", "color", "shape", "color", "size", "shape"]
    for i, mode in enumerate(modes):
        na = int(r.integers(2, 5)); nb = 6 - na
        if mode == "size":
            c = d.hx(d.PALETTE[int(r.integers(0, 10))]); k = str(r.choice(["circle", "star", "heart", "square"]))
            A, B = shape_img(k, c, 146), shape_img(k, c, 74); names = ("big", "small")
        elif mode == "color":
            ca, cb = [str(x) for x in r.permutation(list(COL.keys()))][:2]; k = str(r.choice(["circle", "square", "star"]))
            A, B = shape_img(k, COL[ca], 112), shape_img(k, COL[cb], 112); names = (ca, cb)
        else:
            ka, kb = [str(x) for x in r.permutation(["circle", "square", "triangle", "star", "heart"])][:2]
            c = d.hx(d.PALETTE[int(r.integers(0, 10))])
            A, B = shape_img(ka, c, 112), shape_img(kb, c, 112); names = (ka, kb)
        order = [0]*na + [1]*nb; order = [int(x) for x in r.permutation(order)]
        items = [((A, B)[b], b, names[b]) for b in order]
        print("sort", mode, names, order)
        segs.append(seg_sort(items, (A, B), d.CHORDS[i % 4], binspr))
    segs.append(d.seg_outro()); d.build(f"sort_{seed}", segs)

# ------------------------------------------------------------------ sides and corners
def sides_sprites(n, rgb, D=560):
    s = D*SS; c = s/2
    pts = poly_pts(n, c, c*(1.10 if n == 3 else 1.0), c*0.80, rot=(-90 if n % 2 else (45 if n == 4 else 0)))
    pale = tuple(int(255 - (255 - v)*0.30) for v in rgb)
    out = {}
    for k in range(0, n+1):
        for cn in ([0] if k < n else range(0, n+1)):
            im = Image.new("RGBA", (s, s), (0, 0, 0, 0)); dr = ImageDraw.Draw(im)
            dr.polygon(pts, fill=pale+(255,))
            for i in range(n):
                p0, p1 = pts[i], pts[(i+1) % n]
                on = i < k
                dr.line([p0, p1], fill=(rgb if on else (190, 185, 205))+(255,), width=int(s*(0.034 if on else 0.016)))
            for i in range(n):
                rr = s*0.017
                dr.ellipse([pts[i][0]-rr, pts[i][1]-rr, pts[i][0]+rr, pts[i][1]+rr], fill=(rgb if i < k or k == n else (190, 185, 205))+(255,))
            for i in range(cn):
                rr = s*0.050
                dr.ellipse([pts[i][0]-rr, pts[i][1]-rr, pts[i][0]+rr, pts[i][1]+rr], fill=(255, 255, 255, 255), outline=(60, 60, 80, 255), width=int(s*0.012))
            out[(k, cn)] = im.resize((D, D), Image.LANCZOS)
    return out

def seg_sides(n, rgb, chord, T_SIDES, T_CORN):
    spr = sides_sprites(n, rgb); cy = 400; step = 22
    t_e0 = 30; t_s = t_e0 + step*n + 6; t_c0 = t_s + 56; t_c = t_c0 + step*n + 6; total = t_c + 92
    def draw(lf, gt):
        fr = d.draw_bg(gt)
        k = 0 if lf < t_e0 else min(n, (lf - t_e0)//step + 1)
        cn = 0 if lf < t_c0 else min(n, (lf - t_c0)//step + 1)
        d.paste_scaled(fr, spr[(k, cn if k == n else 0)], W/2, cy, d.pop_scale(lf, 0, 12, gt, pulse_amp=0.0))
        if t_s <= lf < t_c0 + step*n:
            d.paste_scaled(fr, d.NUMS[n], W/2 - 300, 900, 0.5*d.pop_scale(lf, t_s, 9, gt)*d.shrink_scale(lf, t_c - 8, 8))
            d.paste_scaled(fr, T_SIDES, W/2 + 110, 905, d.pop_scale(lf, t_s + 6, 9, gt)*d.shrink_scale(lf, t_c - 8, 8))
        if lf >= t_c:
            d.paste_scaled(fr, d.NUMS[n], W/2 - 420, 900, 0.5*d.pop_scale(lf, t_c, 9, gt))
            d.paste_scaled(fr, T_CORN, W/2 + 110, 905, d.pop_scale(lf, t_c + 6, 9, gt))
        return fr
    ev = base_events(chord, total)
    for i in range(n):
        ev.append(("tone", (t_e0+step*i)/FPS, d.SCALE[i], 0.14, 6.0, 1)); ev.append(("voice", (t_e0+step*i)/FPS, d.NUMW[i+1]))
        ev.append(("tone", (t_c0+step*i)/FPS, d.SCALE[i]+12, 0.12, 7.0, 1)); ev.append(("voice", (t_c0+step*i)/FPS, d.NUMW[i+1]))
    ev.append(("voice", (t_s+8)/FPS, "sides")); ev.append(("voice", (t_c+8)/FPS, "corners"))
    ev.append(("jingle", t_c/FPS, [0, 4, 7, 12], 0.07, 0.13))
    return total, draw, ev

def sides_video(seed):
    r = np.random.default_rng(seed)
    T_SIDES = d.make_text("sides", 170, d.hx("#5B6CF0")); T_CORN = d.make_text("corners", 170, d.hx("#F45FC0"))
    segs = [d.seg_title("Sides and Corners", "let's count")]; segs[0][2].append(("voice", 0.9, "letssides"))
    order = [3, 4, 5, 6] + [int(x) for x in r.permutation([3, 4, 5, 6])][:2]
    for i, n in enumerate(order):
        segs.append(seg_sides(n, d.hx(d.PALETTE[int(r.integers(0, 10))]), d.CHORDS[i % 4], T_SIDES, T_CORN))
    segs.append(d.seg_outro()); d.build(f"sides_{seed}", segs)

VIDEOS = dict(weigh=weigh_video, tall=tall_video, halves=halves_video, pattern=pattern_video, sort=sort_video, sides=sides_video)

if __name__ == "__main__":
    kind, seed = sys.argv[1], int(sys.argv[2])
    d.load_voice(os.environ.get("VOICE_DIR", os.path.join(d.OUT, "voice")))
    d.init_style(d.STYLES[seed % len(d.STYLES)])
    VIDEOS[kind](seed)
