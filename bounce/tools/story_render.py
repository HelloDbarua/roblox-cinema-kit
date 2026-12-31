"""Render a segmented cinema or Shorts story clip end to end.

    python bounce/tools/story_render.py <clip_dir> [--mode cinema|cinema_subs|shorts]
                                        [--res 1920x1080] [--samples 32] [--engine eevee|cycles]
                                        [--captions none|lower_third|word] [--grade cinema|vivid|none]
                                        [--quality preview|final] [--segs 0,3,5] [--only-post]
"""
import argparse
import glob
import importlib.util
import json
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
B = os.path.dirname(HERE)
ROOT = os.path.dirname(B)
sys.path.insert(0, HERE)
sys.path.insert(0, ROOT)
sys.path.append(os.path.join(ROOT, "audio_tools"))
import huss  # noqa: E402
import post  # noqa: E402
import settings  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("clip")
ap.add_argument("--mode", default=None, choices=["cinema", "cinema_subs", "shorts"])
ap.add_argument("--res", default=None)
ap.add_argument("--samples", type=int, default=None)
ap.add_argument("--engine", default=None, choices=["eevee", "cycles"])
ap.add_argument("--captions", default=None, choices=["none", "lower_third", "word"])
ap.add_argument("--quality", default=None)
ap.add_argument("--segs", default=None)
ap.add_argument("--only-post", action="store_true")
ap.add_argument("--no-post", action="store_true", help="only draw the scenes, no captions and sound yet")
ap.add_argument("--ambience", action="store_true", help="add per-set ambience beds (off by default)")
ap.add_argument("--jobs", type=int, default=2, help="segments rendered at the same time")
ap.add_argument("--grade", default=None, help="colour grade preset from grade.py: cinema | vivid | none")
ap.add_argument("--music-db", default="", help="how far the music stays under the voice, dB")
args = ap.parse_args()
clip = os.path.abspath(args.clip)

plan_path = os.path.join(clip, "plan.json")
plan_dict = json.load(open(plan_path, encoding="utf8")) if os.path.exists(plan_path) else {}
prof = settings.mode_profile(args.mode or plan_dict.get("mode"), {
    "engine": args.engine or plan_dict.get("engine"),
    "captions": args.captions or plan_dict.get("captions"),
})
IS_CINEMA = prof["mode"].startswith("cinema")
RES = args.res or (prof["final_res"] if args.quality == "final" else prof["preview_res"])
SAMPLES = args.samples if args.samples is not None else (prof["final_samples"] if args.quality == "final" else prof["preview_samples"])
GRADE = args.grade or prof["grade"]
CAP_MODE = args.captions or prof["captions"]

spec = importlib.util.spec_from_file_location("story", os.path.join(clip, "story.py"))
story = importlib.util.module_from_spec(spec)
spec.loader.exec_module(story)
FPS = story.FPS
segs = list(range(len(story.SEGMENTS))) if not args.segs else [int(s) for s in args.segs.split(",")]

# ------------------------------------------------------------------ 1. render segments
if not args.only_post:
    from concurrent.futures import ThreadPoolExecutor

    def render_seg(i):
        out = os.path.join(clip, "segs", str(i))
        cmd = [sys.executable, os.path.join(B, "run.py"), os.path.join(clip, "story.py"),
               "--mode", prof["mode"], "--fps", str(FPS),
               "--res", RES, "--samples", str(SAMPLES), "--engine", prof["engine"],
               "--sheet-only", "--out", out]
        if args.quality:
            cmd += ["--quality", args.quality]
        env = dict(os.environ, SEG=str(i))
        r = subprocess.run(cmd, env=env, capture_output=True, text=True)
        ok = "done ->" in r.stdout
        print("segment %d %s %s" % (i, story.SEGMENTS[i][0], "ok" if ok else "FAILED"), flush=True)
        if not ok:
            print(r.stdout[-2000:], r.stderr[-2000:], flush=True)
        return ok

    with ThreadPoolExecutor(max(1, args.jobs)) as ex:
        results = list(ex.map(render_seg, segs))
    if not all(results):
        sys.exit(1)
    if args.no_post:
        sys.exit(0)

# ------------------------------------------------------------------ 2. join frames + collect foley, overlays & flashes
fdir = os.path.join(clip, "frames")
os.makedirs(fdir, exist_ok=True)
for f in glob.glob(os.path.join(fdir, "*.png")):
    os.remove(f)
import foley  # noqa: E402
sfx, pairs, amb, post_effects = [], [], [], []
prev_set = None
prev_f1 = 0
for i, (name, t0, t1, set_name, fn) in enumerate(story.SEGMENTS):
    f0, f1 = story.frames_of(t0, t1)
    src = sorted(glob.glob(os.path.join(clip, "segs", str(i), "frames", "*.png")))
    if len(src) != f1 - f0:
        print("segment %d has %d frames, expected %d" % (i, len(src), f1 - f0))
    if f0 > prev_f1 and src:
        for gap_f in range(prev_f1, f0):
            pairs.append((src[0], os.path.join(fdir, "%04d.png" % (gap_f + 1))))
    for k, s in enumerate(src[: f1 - f0]):
        pairs.append((s, os.path.join(fdir, "%04d.png" % (f0 + k + 1))))
    prev_f1 = max(prev_f1, f0 + min(len(src), f1 - f0))
    bake = json.load(open(os.path.join(clip, "segs", str(i), "bake.json")))
    base = f0 / FPS
    fx, bed = foley.segment(bake, base, set_name, prev_set)
    sfx += fx
    if bed and args.ambience:
        amb.append(bed)
    prev_set = set_name
    for e in bake.get("effects", []):
        if e["kind"] == "sfx":
            sfx.append([round(base + e["t"], 3), e["name"], e.get("gain", 1.0), e.get("dur")])
        elif e["kind"] in ("flash", "overlay"):
            ev = dict(e)
            ev["t"] = round(base + float(ev.get("t", 0.0)), 3)
            if "until" in ev:
                ev["until"] = round(base + float(ev["until"]), 3)
            post_effects.append(ev)

if GRADE != "none":
    import grade
    grade.grade_files(pairs, GRADE)
else:
    for s, d in pairs:
        shutil.copyfile(s, d)

sfx.sort(key=lambda e: e[0])
ap_ = os.path.join(clip, "sfx_alias.json")
if os.path.exists(ap_):
    al = json.load(open(ap_, encoding="utf8"))
    for e in sfx:
        v = al.get(e[1])
        e[1] = v if isinstance(v, str) else next((n for q0, q1, n in v or [] if q0 <= e[0] < q1), e[1])
json.dump(sfx, open(os.path.join(clip, "sfx.json"), "w"))
json.dump(amb, open(os.path.join(clip, "amb.json"), "w"))

# ------------------------------------------------------------------ 3. captions & post overlays
tm = json.load(open(os.path.join(clip, "timings.json"), encoding="utf8"))
words, times = tm["words"], tm["times"]
cp = os.path.join(clip, "captions.json")
if os.path.exists(cp):
    c = json.load(open(cp, encoding="utf8"))
    words, times = c["words"], c["times"]

caps = []
if CAP_MODE == "word":
    for k, w in enumerate(words):
        t0 = times[k][0]
        t1 = times[k + 1][0] if k + 1 < len(words) else tm["duration"]
        text = "HUSS!" if huss.is_huss(w) else w.strip('".,!?;:¿¡').lower()
        if text:
            caps.append([t0, t1, text, "word"])
elif CAP_MODE == "lower_third":
    # @Ferds_world V1/V2 restrained lower-third 2-4 word chunks (with "quotes" around spoken character lines!)
    if tm.get("beats"):
        for b in tm["beats"]:
            bw, bt = b.get("words") or [], b.get("times") or []
            if not bw or len(bw) != len(bt):
                continue
            spoken = bool(b.get("spoken"))
            chunk_n = 4
            for k in range(0, len(bw), chunk_n):
                piece = bw[k:k + chunk_n]
                t0 = bt[k][0]
                t1 = bt[min(len(bt) - 1, k + chunk_n - 1)][1]
                txt = " ".join(piece).strip('"“”')
                if spoken:
                    txt = '"%s"' % txt
                if txt.strip('" '):
                    caps.append([t0, t1, txt, "cinema_sub"])
    else:
        for k in range(0, len(words), 4):
            piece = words[k:k + 4]
            t0 = times[k][0]
            t1 = times[min(len(times) - 1, k + 3)][1]
            caps.append([t0, t1, " ".join(piece), "cinema_sub"])

# CAP_MODE == "none": V3 cinema default — zero burned-in captions (only flashes/overlays apply)
post.captions(fdir, dict(fps=FPS, captions=caps, effects=post_effects))

# ------------------------------------------------------------------ 4. audio + encode
mix_env = dict(os.environ,
               MUSIC_DB=args.music_db,
               CINEMA_MODE="1" if IS_CINEMA else "0",
               TARGET_LUFS=str(prof["lufs"]),
               TARGET_LRA=str(prof["lra"]))
subprocess.run([sys.executable, os.path.join(ROOT, "audio_tools", "mix.py"), "%.3f" % tm["duration"]],
               cwd=clip, check=True, env=mix_env)
post.sheet(fdir, clip, FPS, per=FPS * 3, cols=6 if IS_CINEMA else 8, w=200 if IS_CINEMA else 120)
silent = os.path.join(clip, "silent.mp4")
post.encode(fdir, silent, FPS)
out = os.path.join(clip, "out.mp4")
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", silent, "-i", os.path.join(clip, "audio", "final_audio.wav"),
                "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", "-shortest", out], check=True)
print("done ->", out)
