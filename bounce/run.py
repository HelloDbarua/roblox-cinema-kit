"""Cinema & bounce engine runner: scene script -> baked JSON -> Blender frames -> post -> MP4 + contact sheet.

    python bounce/run.py bounce/scenes/demo.py                             # defaults to 16:9 30 fps cinema
    python bounce/run.py bounce/scenes/demo.py --mode shorts               # legacy 9:16 24 fps vertical Short
    python bounce/run.py bounce/scenes/demo.py --engine cycles --res 1920x1080 --samples 32
"""
import argparse
import glob
import importlib.util
import os
import subprocess
import sys


def _settings():
    p = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "settings.py"))
    spec = importlib.util.spec_from_file_location("settings", p)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(HERE, "core"))
sys.path.insert(0, os.path.join(HERE, "moves"))
sys.path.insert(0, os.path.join(HERE, "tools"))
import anim  # noqa: E402


def blender_exe():
    return _settings().blender_exe()


def load_scene(path):
    spec = importlib.util.spec_from_file_location("scene_mod", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.build()


def main():
    prof = _settings().mode_profile()
    ap = argparse.ArgumentParser()
    ap.add_argument("scene")
    ap.add_argument("--mode", default=None, choices=["cinema", "cinema_subs", "shorts"])
    ap.add_argument("--fps", type=int, default=None)
    ap.add_argument("--res", default=None)
    ap.add_argument("--samples", type=int, default=None)
    ap.add_argument("--engine", default=None, choices=["eevee", "cycles"])
    ap.add_argument("--blur", type=float, default=None)
    ap.add_argument("--dof", type=float, default=0)
    ap.add_argument("--ca", type=float, default=None)
    ap.add_argument("--view-transform", default=None)
    ap.add_argument("--view-look", default=None)
    ap.add_argument("--rig-style", default=None, choices=["sharp", "classic"])
    ap.add_argument("--face-pack", default=None)
    ap.add_argument("--out", default=None)
    ap.add_argument("--frames", default=None, help="a-b (1-based) render only these")
    ap.add_argument("--curves", action="store_true", help="plot channel curves only, no render")
    ap.add_argument("--sheet-only", action="store_true")
    ap.add_argument("--quality", default=None, help="preview | final (renderer default: auto by resolution)")
    ap.add_argument("--look", default=None, help="look preset override")
    args = ap.parse_args()

    if args.mode:
        prof = _settings().mode_profile(args.mode)
    fps = args.fps if args.fps is not None else prof["fps"]
    res = args.res or prof["preview_res"]
    samples = args.samples if args.samples is not None else prof["preview_samples"]

    sc = load_scene(args.scene)
    meta = dict(prof)
    meta.update(getattr(sc, "cinema", None) or {})
    if args.engine:
        meta["engine"] = args.engine
    if args.blur is not None:
        meta["blur"] = args.blur
    if args.ca is not None:
        meta["chromatic_aberration"] = args.ca
    if args.view_transform:
        meta["view_transform"] = args.view_transform
    if args.view_look:
        meta["view_look"] = args.view_look
    if args.rig_style:
        meta["rig_style"] = args.rig_style
    if args.face_pack:
        meta["face_pack"] = args.face_pack
    sc.cinema = meta

    out = args.out or os.path.join(HERE, "out", sc.name)
    os.makedirs(out, exist_ok=True)
    data = sc.bake(fps)
    bake = os.path.join(out, "bake.json")
    anim.save(data, bake)
    import plot_curves
    plot_curves.plot(sc, os.path.join(out, "curves.png"), fps=30)
    print("baked", len(data["frames"]), "frames ->", bake)
    if args.curves:
        return

    fdir = os.path.join(out, "frames")
    if os.path.isdir(fdir) and not args.frames:
        for f in glob.glob(os.path.join(fdir, "*.png")):
            os.remove(f)
    gpu = _settings().load().get("gpu_backend")
    cmd = ([blender_exe(), "-b"] + (["--gpu-backend", gpu] if gpu else []) +
           ["--python", os.path.join(HERE, "render", "blender_render.py"), "--", bake, fdir,
            "--res", res, "--samples", str(samples), "--engine", meta["engine"],
            "--blur", str(meta["blur"]), "--dof", str(args.dof),
            "--view-transform", meta["view_transform"], "--view-look", meta["view_look"],
            "--ca", str(meta["chromatic_aberration"]),
            "--rig-style", meta["rig_style"], "--face-pack", meta["face_pack"]])
    if args.quality:
        cmd += ["--quality", args.quality]
    if args.look:
        cmd += ["--look", args.look]
    n_total = len(data["frames"])
    if args.frames:
        f_a, f_b = (int(x) for x in args.frames.split("-"))
    else:
        f_a, f_b = 1, n_total
    env_b = dict(os.environ, HOST_PYTHON=sys.executable)
    cur_a = f_a
    r = None
    for attempt in range(8):
        run_cmd = list(cmd) + ["--frames", "%d-%d" % (cur_a, f_b)]
        r = subprocess.run(run_cmd, capture_output=True, text=True, env=env_b)
        if "RENDERED" in r.stdout:
            break
        nxt = cur_a
        while nxt <= f_b:
            fp = os.path.join(fdir, "%04d.png" % nxt)
            if not (os.path.isfile(fp) and os.path.getsize(fp) > 1024):
                break
            nxt += 1
        if nxt > f_b:
            break
        if nxt <= cur_a and attempt >= 2:
            break
        print("render interrupted at frame %d/%d — resuming (attempt %d)..." % (nxt, f_b, attempt + 2), flush=True)
        cur_a = nxt
    missing = [k for k in range(f_a, f_b + 1)
               if not (os.path.isfile(os.path.join(fdir, "%04d.png" % k))
                       and os.path.getsize(os.path.join(fdir, "%04d.png" % k)) > 1024)]
    if missing:
        print(r.stdout[-4000:] if r else "")
        print(r.stderr[-4000:] if r else "")
        sys.exit("render failed (%d missing frames starting at %d)" % (len(missing), missing[0]))
    import post
    post.captions(fdir, data)
    post.sheet(fdir, out, data["fps"])
    if not args.sheet_only:
        post.encode(fdir, os.path.join(out, "out.mp4"), data["fps"])
    print("done ->", out)


if __name__ == "__main__":
    main()
