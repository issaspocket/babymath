#!/usr/bin/env python3
"""Render one day's Baby Math videos and write a .json (title, description, tags,
publishAt, playlist) next to each. Usage: make_day.py [YYYY-MM-DD]  (default: today in Japan)"""
import sys, os, json, subprocess, shutil, datetime as dt

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REC = os.path.join(ROOT, "recipes")
OUT = os.path.join(ROOT, "out")
JST = dt.timezone(dt.timedelta(hours=9))
DAY0 = dt.date(2026, 8, 27)
AGE = "Made for babies and toddlers (6 months–4 years)"

DOTS = ("with colorful flashing dots and big friendly numbers. " + AGE +
        ": first the quantity appears, then the number — calm pacing, cheerful music, "
        "and a faster second round. New learning videos every day.\n\n"
        "#babymath #learntocount #toddlerlearning")
DOT_TAGS = ["baby math", "learn to count", "toddler learning", "counting 1 to 10",
            "doman method", "math for babies"]

IDEAS = [  # (script, kind or None, output stem, title, description lead, tags)
    ("division_videos.py", None, "division", "Sharing Equally · First Division with Dots",
     "Watch a tray of dots get shared out one by one into equal groups, then count each group.",
     ["division for kids", "sharing equally"]),
    ("measure_videos.py", None, "measure", "Measuring with Squares · Longer or Shorter?",
     "Measure a pencil, a marker and a crayon with little square units, then see which number is greater.",
     ["measuring for kids", "greater than less than"]),
    ("ideas_videos.py", "weigh", "weigh", "Heavier or Lighter? · The Balance Scale",
     "Put things on a balance scale and see which side goes down.", ["heavier lighter", "balance scale"]),
    ("ideas_videos.py", "tall", "tall", "Taller or Shorter? · Building Block Towers",
     "Build two block towers, count the blocks and see which tower is taller.", ["taller shorter", "comparing heights"]),
    ("ideas_videos.py", "halves", "halves", "One Whole, Two Halves · First Fractions",
     "See one whole split into two equal halves, again and again.", ["halves", "fractions for kids"]),
    ("ideas_videos.py", "pattern", "pattern", "What Comes Next? · Color Patterns",
     "Follow a color pattern and guess what comes next.", ["patterns for kids", "what comes next"]),
    ("ideas_videos.py", "sort", "sort", "Let's Sort! · Big and Small, Colors and Shapes",
     "Sort things by size, by color and by shape.", ["sorting for kids", "big and small"]),
    ("ideas_videos.py", "sides", "sides", "Sides and Corners · Getting to Know Shapes",
     "Count the sides and corners of a triangle, a square and more.", ["shapes for kids", "sides and corners"]),
]

def run(script, *args):
    env = dict(os.environ, VOICE_DIR=os.path.join(REC, "voice"))
    subprocess.run([sys.executable, os.path.join(REC, script), *map(str, args)], check=True, cwd=REC, env=env)

def take(stem, seed, name):
    src = os.path.join(REC, f"{stem}_{seed}.mp4")
    dst = os.path.join(OUT, name + ".mp4")
    shutil.move(src, dst)
    return dst

def meta(name, title, desc, tags, day, hour, playlist):
    when = dt.datetime(day.year, day.month, day.day, hour, 0, tzinfo=JST)
    with open(os.path.join(OUT, name + ".json"), "w", encoding="utf-8") as f:
        json.dump({"title": title, "description": desc, "tags": tags, "publishAt": when.isoformat(),
                   "categoryId": "27", "defaultLanguage": "en", "playlist": playlist}, f, ensure_ascii=False, indent=2)

def counting(day, seed, k, name):
    run("doman_videos.py", "scatter", seed); take("counting", seed, name)
    meta(name, f"Counting 1 to 10 · Colorful Dots & Numbers | Baby Math #{2*k}",
         "Help your baby learn to count from 1 to 10 " + DOTS, DOT_TAGS, day, 7, "Counting 1 to 10")

def addsub(day, seed, k, name):
    if k % 2 == 0:
        run("doman_videos.py", "add", seed); take("addition", seed, name)
        meta(name, f"Addition to 10 · Watch the Dots Add Up! | Baby Math #{2*k+1}",
             "Help your baby discover addition within 10 " + DOTS, DOT_TAGS, day, 19, "Addition to 10")
    else:
        run("doman_videos.py", "sub", seed); take("subtraction", seed, name)
        meta(name, f"Subtraction from 10 · Watch the Dots Go Away! | Baby Math #{2*k+1}",
             "Help your baby discover subtraction within 10 " + DOTS, DOT_TAGS, day, 19, "Subtraction to 10")

def idea(day, seed, k, name):
    script, kind, stem, title, lead, tags = IDEAS[k % 8]
    run(script, *( [kind, seed] if kind else [seed] )); take(stem, seed, name)
    meta(name, f"{title} | Baby Math Ideas #{k}",
         lead + " " + AGE + ": one idea at a time, calm pacing, a friendly voice and cheerful music. "
         "New learning videos every day.\n\n#babymath #mathforkids #toddlerlearning",
         ["baby math", "math for kids", "toddler learning", "preschool math"] + tags, day, 10, "Math Ideas")

def sensory(day, seed, k, name):
    run("sensory_videos.py", seed, 3); take("sensory", seed, name)
    meta(name, f"Baby Sensory · Calm Shapes, Colors & Gentle Music | Baby Math Sensory #{k}",
         "A calm sensory video for babies: slow, high-contrast shapes and soft colors moving to gentle music. "
         "No words, no fast cuts.\n\n#babysensory #babymath #sensoryvideo",
         ["baby sensory", "sensory video", "high contrast baby video", "calm baby video", "baby math"],
         day, 13, "Baby Sensory")

def week(day, name):
    """Sunday: the 14 counting/addition/subtraction lessons of Monday-Sunday in one long video."""
    tmp = os.path.join(OUT, "_week"); os.makedirs(tmp, exist_ok=True)
    parts = []
    for i in range(6, -1, -1):
        d = day - dt.timedelta(days=i); s = int(d.strftime("%Y%m%d")); k = (d - DAY0).days
        for which, stem in (("scatter", "counting"), ("add" if k % 2 == 0 else "sub", "addition" if k % 2 == 0 else "subtraction")):
            p = os.path.join(tmp, f"{stem}_{s}.mp4")
            run("doman_videos.py", which, s); shutil.move(os.path.join(REC, f"{stem}_{s}.mp4"), p); parts.append(p)
    lst = os.path.join(tmp, "list.txt")
    with open(lst, "w") as f:
        f.writelines(f"file '{p}'\n" for p in parts)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst,
                    "-c:v", "libx264", "-crf", "23", "-preset", "veryfast", "-pix_fmt", "yuv420p",
                    "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", os.path.join(OUT, name + ".mp4")], check=True)
    shutil.rmtree(tmp)
    wk = day.isocalendar()[1]
    meta(name, f"Baby Math Full Week · Counting, Addition & Subtraction to 10 | 30 Minutes · Week {wk}",
         "A full week of Baby Math in one video: count from 1 to 10, then add and subtract with colorful flashing dots "
         "and big friendly numbers. 14 short lessons back to back. " + AGE + ": first the quantity appears, then the "
         "number — calm pacing and cheerful music. New learning videos every day.\n\n"
         "#babymath #learntocount #toddlerlearning",
         ["baby math", "learn to count", "toddler learning", "counting 1 to 10", "addition for kids",
          "subtraction for kids", "math for babies", "baby learning compilation"], day, 13, "Baby Math Full Weeks")

def main():
    day = dt.date.fromisoformat(sys.argv[1]) if len(sys.argv) > 1 and sys.argv[1] else dt.datetime.now(JST).date()
    only = sys.argv[2].split(",") if len(sys.argv) > 2 and sys.argv[2] else None
    seed = int(day.strftime("%Y%m%d")); k = (day - DAY0).days
    os.makedirs(OUT, exist_ok=True)
    jobs = [("counting", lambda: counting(day, seed, k, f"{seed}_1_counting")),
            ("idea", lambda: idea(day, seed, k, f"{seed}_2_idea"))]
    if day.weekday() < 5:
        jobs.append(("sensory", lambda: sensory(day, seed, k, f"{seed}_3_sensory")))
    jobs.append(("addsub", lambda: addsub(day, seed, k, f"{seed}_4_addsub")))
    if day.weekday() == 6:
        jobs.append(("week", lambda: week(day, f"{seed}_5_week")))
    failed = ok = 0
    for label, job in jobs:
        if only and label not in only: continue
        try:
            job(); ok += 1; print("rendered", label, flush=True)
        except Exception as e:
            failed += 1; print("FAILED", label, e, flush=True)
    print(f"Rendered {ok}, failed {failed}.", flush=True)
    sys.exit(1 if failed and not ok else 0)

if __name__ == "__main__":
    main()
