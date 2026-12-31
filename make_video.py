"""One command for a full @Ferds_world-style Roblox Cinema film OR legacy vertical Short.

    python make_video.py cinema-demo [--final]                  build the flagship 16:9 30fps cinema test film
    python make_video.py demo [--final]                         legacy 9:16 24fps vertical Short test video
    python make_video.py new <name> [--mode cinema|cinema_subs|shorts] [--script my_script.txt | --text "..."]
    python make_video.py voice <name> [--target 89]             cinema: multi-character unpitched voices + FX;
                                                                shorts: single pitched voice + word timings
    python make_video.py check <name>                           validates staging, collisions, camera sightlines
    python make_video.py preview <name> [--engine eevee|cycles] fast preview render (960x540 cinema / 540x960 shorts)
    python make_video.py final <name> [--engine eevee|cycles]   full render (1920x1080 cinema / 1080x1920 shorts)
    python make_video.py post <name> [--captions none|lower_third|word]  redo grade / captions / audio mix only
    python make_video.py cast                                   list all bundled Roblox characters
    python make_video.py dub <name>_es                          translated copy of a finished clip
"""
import argparse
import glob
import json
import math
import os
import re
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
B = os.path.join(ROOT, "bounce")
CLIPS = os.path.join(B, "clips")
STUB = '''import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tools"))
import plan_story  # noqa: E402
FPS, SEGMENTS, frames_of, build = plan_story.load(os.path.dirname(os.path.abspath(__file__)))
'''


def clip_dir(name):
    return os.path.join(CLIPS, name)


def _clip_profile(d, a=None):
    sys.path.insert(0, ROOT)
    import settings
    pp = os.path.join(d, "plan.json")
    p = json.load(open(pp, encoding="utf8")) if os.path.exists(pp) else {}
    return settings.mode_profile(
        (getattr(a, "mode", None) if a else None) or p.get("mode"),
        {
            "engine": (getattr(a, "engine", None) if a else None) or p.get("engine"),
            "captions": (getattr(a, "captions", None) if a else None) or p.get("captions"),
        },
    )


def main_character(must_exist=True):
    sys.path.insert(0, ROOT)
    import settings
    hero = (settings.load().get("main_character") or "").strip().lower()
    if hero and must_exist and not os.path.exists(os.path.join(ROOT, "assets", "avatars_classic", hero, "avatar.json")):
        sys.exit('settings.json says the main character is "%s", but there is no character with that name. '
                 "See all the names with: python make_video.py cast" % hero)
    return hero


def cmd_new(a):
    d = clip_dir(a.name)
    os.makedirs(os.path.join(d, "audio"), exist_ok=True)
    text = a.text or (open(a.script, encoding="utf8").read() if a.script else "")
    text = re.sub(r"\s+", " ", text).strip()
    if text:
        open(os.path.join(d, "script.txt"), "w", encoding="utf8").write(text)
    if not os.path.exists(os.path.join(d, "story.py")):
        open(os.path.join(d, "story.py"), "w").write(STUB)
    pp = os.path.join(d, "plan.json")
    prof = _clip_profile(d, a)
    if text and not os.path.exists(pp):
        sents = re.findall(r"[^.!?]+[.!?\"]*", text)
        is_cin = prof["mode"].startswith("cinema")
        default_set = "cinema_bedroom" if is_cin else "baseplate"
        beats = []
        for s in sents:
            s = s.strip()
            if not s:
                continue
            b = dict(text=s, set=default_set, place={}, do=[])
            if is_cin:
                b["speaker"] = "narrator"
                b["music"] = "thriller"
            beats.append(b)
        hero = main_character()
        plan = dict(mode=prof["mode"], style=prof["style"], cast={"hero": hero} if hero else {}, beats=beats)
        json.dump(plan, open(pp, "w", encoding="utf8"), indent=2)
    print("ready (%s mode):" % prof["mode"], d)
    print("next: stage plan.json, then: python make_video.py voice", a.name)


def make_voice(d):
    sys.path.insert(0, os.path.join(ROOT, "audio_tools"))
    import make_voice as MV
    MV.make(d)
    return True


def cmd_voice(a):
    d = clip_dir(a.name)
    prof = _clip_profile(d, a)
    if prof["mode"].startswith("cinema") and os.path.exists(os.path.join(d, "plan.json")):
        # Multi-character cinema voice engine with diegetic audio FX & dynamic score cues
        subprocess.run([sys.executable, os.path.join(ROOT, "audio_tools", "cinema_voice.py"), d], check=True)
        return
    if not os.path.exists(os.path.join(d, "script.txt")):
        sys.exit("no script.txt in %s yet: run  python make_video.py new %s --script your_script.txt" % (d, a.name))
    have = glob.glob(os.path.join(d, "audio", "vo_raw.*"))
    if not have or a.redo:
        make_voice(d)
    subprocess.run([sys.executable, os.path.join(B, "tools", "vo_prep.py"), d, os.path.join(d, "script.txt"),
                    str(a.target)], check=True)


def cmd_dub(a):
    d = clip_dir(a.name)
    cfg = glob.glob(os.path.join(d, "beats_*.json"))
    if not cfg:
        sys.exit("write " + os.path.join(d, "beats_es.json") + " first (see bounce/tools/dub.py)")
    c = json.load(open(cfg[0], encoding="utf8"))
    open(os.path.join(d, "script.txt"), "w", encoding="utf8").write(" ".join(c["beats"]))
    os.makedirs(os.path.join(d, "audio"), exist_ok=True)
    if not glob.glob(os.path.join(d, "audio", "vo_raw.*")):
        make_voice(d)
    subprocess.run([sys.executable, os.path.join(B, "tools", "dub.py"), d], check=True)


def _story(d):
    import importlib.util
    spec = importlib.util.spec_from_file_location("story_" + os.path.basename(d), os.path.join(d, "story.py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def _prop_xyz(path, t):
    keys = sorted(path, key=lambda k: k[0])
    pt = lambda k: (k[1], k[2], k[4] if len(k) > 4 else 0.0)
    if t <= keys[0][0]:
        return pt(keys[0])
    for k0, k1 in zip(keys, keys[1:]):
        if t <= k1[0]:
            u = (t - k0[0]) / max(1e-6, k1[0] - k0[0])
            return tuple(a + (b - a) * u for a, b in zip(pt(k0), pt(k1)))
    return pt(keys[-1])


def _hook_action(S, secs=1.0, fps=24):
    fr = S.bake(fps)["frames"][:int(secs * fps)]
    people = size = 0.0
    for n in fr[0]["actors"]:
        p0, g0 = fr[0]["actors"][n]["loc"], fr[0]["actors"][n].get("girth", 0.0)
        s0 = fr[0]["actors"][n].get("scale", 1.0)
        for f in fr:
            people = max(people, math.dist(p0, f["actors"][n]["loc"]))
            size = max(size, abs(f["actors"][n].get("girth", 0.0) - g0), abs(f["actors"][n].get("scale", 1.0) - s0) * 1.5)
    props = 0.0
    for p in S.props:
        if p.get("path") and len(p["path"]) > 1:
            q0 = _prop_xyz(p["path"], 0.0)
            props = max(props, max(math.dist(q0, _prop_xyz(p["path"], j / fps)) for j in range(len(fr))))
    ok = people >= 2.5 or props >= 2.5 or size >= 0.3
    return ok, "people move max %.1f studs, props %.1f, size change %.2f" % (people, props, size)


def cmd_check(a):
    d = clip_dir(a.name)
    prof = _clip_profile(d, a)
    is_cin = prof["mode"].startswith("cinema")
    hero = "" if (a.name in ("demo", "cinema_demo") or is_cin) else main_character()
    first, looks, shown = None, 0, 0
    sys.path.insert(0, ROOT)
    import settings
    want_huss = (not is_cin) and a.name != "demo" and settings.load().get("huss", False)
    sys.path[:0] = [os.path.join(B, "core"), os.path.join(B, "moves"), os.path.join(B, "camera")]
    import setinfo
    st = _story(d)
    bad, report = 0, None
    sys.path.insert(0, os.path.join(B, "tools"))
    pp = os.path.join(d, "plan.json")
    if os.path.exists(pp):
        import picture_check
        plan = json.load(open(pp, encoding="utf8"))
        hero = plan.get("main_character", hero)
        want_huss = plan.get("huss", want_huss)
        if not is_cin and int(plan.get("style", 1)) >= 2:
            import motion_report
            report = motion_report.Report(hero)
        if not is_cin:
            for i, missing, waived, warn in picture_check.check_plan(plan):
                for word, need in missing:
                    bad += 1
                    print("beat %2d PICTURE: the line says %r but the beat stages none of: %s" % (i, word, need))
                for word, why in waived:
                    print("beat %2d picture waiver %r: %s   <- show the user" % (i, word, why))
                for x in warn:
                    print("beat %2d picture warning: %s" % (i, x))
    for i, seg in enumerate(st.SEGMENTS):
        name, t0, t1, set_name = seg[:4]
        os.environ["SEG"] = str(i)
        S = st.build(i)
        msgs = []
        if set_name.replace("_night", "") not in setinfo.SETS and set_name not in setinfo.SETS:
            msgs.append("unknown set %r: build it (render/setlib) first" % set_name)
        for t, x, y, ov in S.collisions():
            msgs.append("bodies overlap: %s + %s at %.2fs (%.2f studs)" % (x, y, t, ov))
        import shot_check
        msgs += shot_check.check(S)
        heroes = [x for x in S.actors if hero and x.avatar == hero and not getattr(x, "extra", False)]
        for j in range(max(1, int(S.duration * 4))):
            looks += 1
            if any(shot_check.on_screen(S, x, j / 4) for x in heroes):
                shown += 1
                first = t0 + j / 4 if first is None else first
        cuts = sorted([c[0] for c in S.cuts] + [S.duration])
        max_shot = prof["max_shot"]
        for c0, c1 in zip(cuts, cuts[1:]):
            if report and (getattr(S.camera_at(c0 + 0.01), "info", None) or {}).get("ride"):
                if c1 - c0 > 12:
                    msgs.append("shot %.1f-%.1fs: %.0f s in one travelling shot is too long, cut once" % (c0, c1, c1 - c0))
            elif c1 - c0 > max_shot:
                msgs.append("shot %.1f-%.1fs is %.1fs long (max %.1fs)" % (c0, c1, c1 - c0, max_shot))
        if report:
            report.add(S, t0)
        if i == 0 and not is_cin:
            ok, what = _hook_action(S)
            if not ok:
                msgs.append("HOOK: nothing big happens in the first second (%s)" % what)
        print("beat %2d %-14s %5.2f-%5.2f %-20s %s" % (i, name, t0, t1, set_name, "ok" if not msgs else ""))
        for m in msgs:
            print("    - " + m)
        bad += len(msgs)
    if hero and first is None:
        bad += 1
        print("MAIN CHARACTER: %s is never on screen." % hero)
    elif hero:
        print("main character %s: first on screen at %.1fs, on screen %d%% of the video"
              % (hero, first, round(100 * shown / looks)))
    if want_huss:
        bad += _huss_report(d)
    if report:
        print("\nACTING AND CAMERA")
        print("\n".join(report.lines()))
    print("\n[%s mode] %d problem(s)" % (prof["mode"], bad))


def _huss_report(d):
    sys.path.append(os.path.join(ROOT, "audio_tools"))
    import huss
    tp = os.path.join(d, "timings.json")
    if os.path.exists(tp):
        tm = json.load(open(tp, encoding="utf8"))
        words, times = tm["words"], tm["times"]
    else:
        words, times = open(os.path.join(d, "script.txt"), encoding="utf8").read().split(), None
    at = [i for i, w in enumerate(words) if huss.is_huss(w) and not (i and huss.is_huss(words[i - 1]))]
    if not at:
        print('HUSS: nobody goes "HUSS HUSS HUSS!" in this video.')
        return 1
    print("HUSS HUSS HUSS: %d place(s)" % len(at))
    return 0


def _render(a, extra):
    d = clip_dir(a.name)
    prof = _clip_profile(d, a)
    cmd = [sys.executable, os.path.join(B, "tools", "story_render.py"), d, "--mode", prof["mode"]]
    if getattr(a, "engine", None):
        cmd += ["--engine", a.engine]
    if getattr(a, "captions", None):
        cmd += ["--captions", a.captions]
    cmd += extra
    subprocess.run(cmd, check=True)


def cmd_cinema_demo(a):
    """Flagship @Ferds_world cinema showcase: 16:9 30fps, AgX, sharp R6, anime faces, multi-voice, rack focus."""
    d = clip_dir("cinema_demo")
    os.makedirs(os.path.join(d, "audio"), exist_ok=True)
    for f in ("script.txt", "plan.json"):
        shutil.copy(os.path.join(ROOT, "examples", "cinema_demo", f), os.path.join(d, f))
    if not os.path.exists(os.path.join(d, "story.py")):
        open(os.path.join(d, "story.py"), "w").write(STUB)
    a.name, a.target, a.redo = "cinema_demo", 20.0, False
    a.mode = a.mode or "cinema"
    print("1/3 generating multi-character cinema voices + FX...")
    cmd_voice(a)
    print("2/3 checking cinema staging...")
    cmd_check(a)
    print("3/3 rendering 16:9 30fps cinema film in Blender...")
    prof = _clip_profile(d, a)
    if a.final:
        _render(a, ["--res", prof["final_res"], "--samples", str(prof["final_samples"]), "--quality", "final", "--jobs", a.jobs])
    else:
        _render(a, ["--res", prof["preview_res"], "--samples", str(prof["preview_samples"]), "--jobs", a.jobs])
    print("\nYOUR CINEMA FILM IS READY: " + os.path.join(d, "out.mp4"))


def cmd_demo(a):
    """Legacy 9:16 24fps vertical Short test video."""
    d = clip_dir("demo")
    os.makedirs(os.path.join(d, "audio"), exist_ok=True)
    for f in ("script.txt", "plan.json"):
        shutil.copy(os.path.join(ROOT, "examples", "demo", f), os.path.join(d, f))
    # Tag demo plan explicitly as legacy shorts mode
    pp = os.path.join(d, "plan.json")
    p = json.load(open(pp, encoding="utf8"))
    p["mode"] = "shorts"
    json.dump(p, open(pp, "w", encoding="utf8"), indent=2)
    if not os.path.exists(os.path.join(d, "story.py")):
        open(os.path.join(d, "story.py"), "w").write(STUB)
    a.name, a.target, a.redo, a.mode = "demo", 15.0, False, "shorts"
    print("1/3 making legacy Short voice...")
    cmd_voice(a)
    print("2/3 checking staging...")
    cmd_check(a)
    print("3/3 rendering 9:16 Short...")
    if a.final:
        _render(a, ["--res", "1080x1920", "--samples", "24", "--quality", "final", "--jobs", a.jobs])
    else:
        _render(a, ["--res", "540x960", "--samples", "8", "--jobs", "4"])
    print("\nYOUR SHORT TEST VIDEO IS READY: " + os.path.join(d, "out.mp4"))


def cmd_cast():
    base = os.path.join(ROOT, "assets", "avatars_classic")
    names = sorted(n for n in os.listdir(base) if os.path.exists(os.path.join(base, n, "avatar.json")))
    roles = {}
    for n in names:
        spec = os.path.join(ROOT, "avatars_classic", n + ".json")
        if os.path.exists(spec):
            roles[n] = json.load(open(spec, encoding="utf8")).get("role", "")
    print("%d characters (picture: assets/cast_lineup.jpg):" % len(names))
    hero = main_character(must_exist=False)
    for n in names:
        print("  %-12s %s" % (n, "MAIN CHARACTER" if n == hero else roles.get(n, "")))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["new", "voice", "check", "preview", "final", "post", "dub", "cast", "demo", "cinema-demo"])
    ap.add_argument("name", nargs="?")
    ap.add_argument("--script")
    ap.add_argument("--text")
    ap.add_argument("--target", type=float, default=89.0)
    ap.add_argument("--jobs", default=None)
    ap.add_argument("--mode", default=None, choices=["cinema", "cinema_subs", "shorts"])
    ap.add_argument("--engine", default=None, choices=["eevee", "cycles"])
    ap.add_argument("--captions", default=None, choices=["none", "lower_third", "word"])
    ap.add_argument("--redo", action="store_true", help="voice: make a new voice even if one exists")
    ap.add_argument("--final", action="store_true", help="demo/cinema-demo: full 1080p quality")
    a = ap.parse_args()
    if a.cmd == "cast":
        return cmd_cast()
    if a.jobs is None:
        sys.path.insert(0, ROOT)
        import settings
        a.jobs = str(settings.load().get("render_jobs", 2))
    if a.cmd == "cinema-demo":
        return cmd_cinema_demo(a)
    if a.cmd == "demo":
        return cmd_demo(a)
    if not a.name:
        ap.error("give the video's name, e.g.  python make_video.py %s my_video" % a.cmd)
    if a.cmd == "new":
        cmd_new(a)
    elif a.cmd == "voice":
        cmd_voice(a)
    elif a.cmd == "check":
        cmd_check(a)
    elif a.cmd == "preview":
        prof = _clip_profile(clip_dir(a.name), a)
        _render(a, ["--res", prof["preview_res"], "--samples", str(prof["preview_samples"]), "--jobs", a.jobs])
        subprocess.run([sys.executable, os.path.join(B, "tools", "frame_qc.py"), clip_dir(a.name)])
    elif a.cmd == "final":
        prof = _clip_profile(clip_dir(a.name), a)
        _render(a, ["--res", prof["final_res"], "--samples", str(prof["final_samples"]), "--quality", "final", "--jobs", a.jobs])
    elif a.cmd == "dub":
        cmd_dub(a)
    elif a.cmd == "post":
        _render(a, ["--only-post"])


if __name__ == "__main__":
    main()
