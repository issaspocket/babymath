#!/usr/bin/env python3
"""Baby Math measuring videos: two things are measured with little square units, then compared (> or <).
Usage: python3 measure_videos.py <YYYYMMDD seed>  -> measure_<seed>.mp4
Uses the engine in doman_videos.py (same folder)."""
import sys, math, os
import numpy as np
from PIL import Image, ImageDraw
import doman_videos as d

W, H, FPS, SS = d.W, d.H, d.FPS, d.SS
U = 104            # one square unit, in pixels
X0 = 230           # left edge where every object and its row of squares start
OH = 92            # object height

def _canvas(n):
    return Image.new("RGBA", (n*U*SS, OH*SS), (0, 0, 0, 0))

def _finish(im, n):
    return im.resize((n*U, OH), Image.LANCZOS)

def pencil(n, color):
    im = _canvas(n); dr = ImageDraw.Draw(im); L = n*U*SS; h = OH*SS; u = U*SS
    y0, y1 = int(h*0.14), int(h*0.86)
    dr.rounded_rectangle([0, y0, int(u*0.55), y1], radius=int(h*0.2), fill=(255, 140, 170, 255))      # eraser
    dr.rectangle([int(u*0.45), y0, int(u*0.72), y1], fill=(185, 190, 200, 255))                        # metal band
    dr.rectangle([int(u*0.72), y0, L-int(u*0.95), y1], fill=color+(255,))                              # body
    dr.rectangle([int(u*0.72), int(h*0.40), L-int(u*0.95), int(h*0.60)], fill=tuple(max(c-40, 0) for c in color)+(255,))
    dr.polygon([(L-int(u*0.95), y0), (L-int(u*0.95), y1), (L, h//2)], fill=(240, 205, 150, 255))       # wood
    dr.polygon([(L-int(u*0.30), int(h*0.385)), (L-int(u*0.30), int(h*0.615)), (L, h//2)], fill=(60, 60, 70, 255))
    return _finish(im, n)

def marker(n, color):
    im = _canvas(n); dr = ImageDraw.Draw(im); L = n*U*SS; h = OH*SS; u = U*SS
    dark = tuple(max(c-70, 0) for c in color)
    dr.rounded_rectangle([int(u*1.1), int(h*0.10), L-int(u*0.55), int(h*0.90)], radius=int(h*0.22), fill=color+(255,))
    dr.rounded_rectangle([0, int(h*0.04), int(u*1.35), int(h*0.96)], radius=int(h*0.25), fill=dark+(255,))    # cap
    dr.rectangle([int(u*0.25), int(h*0.04), int(u*0.33), int(h*0.96)], fill=color+(255,))
    dr.rounded_rectangle([L-int(u*0.62), int(h*0.30), L-int(u*0.18), int(h*0.70)], radius=int(h*0.08), fill=(200, 200, 210, 255))
    dr.polygon([(L-int(u*0.20), int(h*0.36)), (L-int(u*0.20), int(h*0.64)), (L, h//2)], fill=dark+(255,))
    return _finish(im, n)

def crayon(n, color):
    im = _canvas(n); dr = ImageDraw.Draw(im); L = n*U*SS; h = OH*SS; u = U*SS
    light = tuple(min(c+70, 255) for c in color)
    dr.rounded_rectangle([0, int(h*0.12), L-int(u*0.70), int(h*0.88)], radius=int(h*0.12), fill=color+(255,))
    dr.rectangle([int(u*0.35), int(h*0.12), L-int(u*1.05), int(h*0.88)], fill=light+(255,))               # paper wrapper
    for xx in (int(u*0.50), L-int(u*1.25)):
        dr.rectangle([xx, int(h*0.12), xx+int(u*0.07), int(h*0.88)], fill=color+(255,))
    dr.polygon([(L-int(u*0.70), int(h*0.24)), (L-int(u*0.70), int(h*0.76)), (L, h//2)], fill=color+(255,))
    return _finish(im, n)

def caterpillar(n, color):
    im = _canvas(n); dr = ImageDraw.Draw(im); h = OH*SS; u = U*SS
    c2 = tuple(min(c+55, 255) for c in color)
    for i in range(n):
        col = color if i % 2 == 0 else c2
        dr.ellipse([i*u + int(u*0.02), int(h*0.02), (i+1)*u - int(u*0.02), int(h*0.98)], fill=col+(255,))
    x = (n-1)*u                                                                  # head = last circle
    dr.ellipse([x+int(u*0.50), int(h*0.26), x+int(u*0.66), int(h*0.46)], fill=(255, 255, 255, 255))
    dr.ellipse([x+int(u*0.72), int(h*0.26), x+int(u*0.88), int(h*0.46)], fill=(255, 255, 255, 255))
    dr.ellipse([x+int(u*0.57), int(h*0.32), x+int(u*0.64), int(h*0.42)], fill=(40, 40, 50, 255))
    dr.ellipse([x+int(u*0.79), int(h*0.32), x+int(u*0.86), int(h*0.42)], fill=(40, 40, 50, 255))
    dr.arc([x+int(u*0.52), int(h*0.42), x+int(u*0.88), int(h*0.80)], 20, 160, fill=(40, 40, 50, 255), width=int(h*0.05))
    return _finish(im, n)

KINDS = [("pencil", pencil, 3), ("marker", marker, 3), ("crayon", crayon, 2), ("caterpillar", caterpillar, 2)]

def square_sprite(rgb):
    s = (U-8)*SS
    im = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    ImageDraw.Draw(im).rounded_rectangle([0, 0, s-1, s-1], radius=int(s*0.14), fill=rgb+(255,),
                                         outline=(255, 255, 255, 255), width=5*SS)
    return im.resize((U-8, U-8), Image.LANCZOS)

def seg_measure(A, B, chord, GT, LT):
    """A, B = (sprite, n, square sprite). Measure A, measure B, then compare."""
    F = lambda x: x
    rows = [(A, 215), (B, 505)]
    step = 20                                  # frames between counted squares
    t = 10; times = []
    for (spr, n, sq), y in rows:
        t_obj = t; t_sq0 = t_obj + 26; t_num = t_sq0 + step*n + 4
        times.append((t_obj, t_sq0, t_num)); t = t_num + 40
    t_cmp = t
    total = t_cmp + 118
    a, b = A[1], B[1]
    sign = GT if a > b else LT
    def draw(lf, gt):
        fr = d.draw_bg(gt)
        for ((spr, n, sq), y), (t_obj, t_sq0, t_num) in zip(rows, times):
            if lf < t_obj: continue
            p = min(1.0, (lf - t_obj)/16)
            bump = 0.0
            if lf >= t_cmp and n == max(a, b): bump = 0.05*max(0.0, math.sin(2*math.pi*1.2*(lf - t_cmp)/FPS))
            x = X0 + n*U/2 - (1 - d.ease_io(p))*900
            d.paste_scaled(fr, spr, x, y, 1.0 + bump)
            for i in range(n):
                ts = t_sq0 + step*i
                if lf >= ts:
                    d.paste_scaled(fr, sq, X0 + i*U + U/2, y + 112, d.pop_scale(lf, ts, 8, gt, pulse_amp=0.0))
            if lf >= t_num:
                d.paste_scaled(fr, d.NUMS_SMALL[n], X0 + n*U + 105, y + 60, 1.25*d.pop_scale(lf, t_num, 9, gt))
        if lf >= t_cmp:
            d.paste_scaled(fr, d.NUMS[a], W/2 - 330, 880, 0.62*d.pop_scale(lf, t_cmp, 10, gt))
            d.paste_scaled(fr, sign, W/2, 880, d.pop_scale(lf, t_cmp + 22, 10, gt, pulse_amp=0.08, pulse_rate=2.0))
            d.paste_scaled(fr, d.NUMS[b], W/2 + 330, 880, 0.62*d.pop_scale(lf, t_cmp + 56, 10, gt))
        return fr
    ev = [("pad", 0.0, chord, total/FPS, 0.045), ("tone", 0.0, chord[0], 0.10, 3.0, 0.25)]
    for ((spr, n, sq), y), (t_obj, t_sq0, t_num) in zip(rows, times):
        ev.append(("gliss", t_obj/FPS, [0, 4, 7], 0.06, 0.10))
        for i in range(n):
            ev.append(("tone", (t_sq0+step*i)/FPS, d.SCALE[i], 0.13, 6.5, 1))
            ev.append(("voice", (t_sq0+step*i)/FPS, d.NUMW[i+1]))
    ev.append(("voice", t_cmp/FPS, d.NUMW[a]))
    ev.append(("voice", (t_cmp+22)/FPS, "isgreaterthan" if a > b else "islessthan"))
    ev.append(("voice", (t_cmp+56)/FPS, d.NUMW[b]))
    ev.append(("jingle", (t_cmp+56)/FPS, [0, 4, 7, 12], 0.07, 0.13))
    return total, draw, ev

def measure_video(seed):
    r = np.random.default_rng(seed)
    GT = d.make_text(">", 300, d.hx("#FF5A5F")); LT = d.make_text("<", 300, d.hx("#5B6CF0"))
    sqs = [square_sprite(d.hx(c)) for c in d.PALETTE]
    segs = [d.seg_title("Let's Measure!", "1  2  3 ...")]
    segs[0][2].append(("voice", 0.9, "letsmeasure"))
    used = set()
    for i in range(6):
        while True:
            ka, kb = int(r.integers(0, 4)), int(r.integers(0, 4))
            a = int(r.integers(KINDS[ka][2], 10)); b = int(r.integers(KINDS[kb][2], 10))
            if a != b and ka != kb and abs(a - b) >= 1 and (a, b) not in used: break
        used.add((a, b))
        ca, cb = d.hx(d.PALETTE[int(r.integers(0, 10))]), d.hx(d.PALETTE[int(r.integers(0, 10))])
        A = (KINDS[ka][1](a, ca), a, sqs[int(r.integers(0, 10))])
        B = (KINDS[kb][1](b, cb), b, sqs[int(r.integers(0, 10))])
        print("compare", KINDS[ka][0], a, "vs", KINDS[kb][0], b)
        segs.append(seg_measure(A, B, d.CHORDS[i % 4], GT, LT))
    segs.append(d.seg_outro())
    d.build(f"measure_{seed}", segs)

if __name__ == "__main__":
    seed = int(sys.argv[1])
    d.load_voice(os.environ.get("VOICE_DIR", os.path.join(d.OUT, "voice")))
    d.init_style(d.STYLES[seed % len(d.STYLES)])
    measure_video(seed)
