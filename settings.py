"""Shared settings: settings.json (your choices), keys.env (your private keys), and where Blender is.

roblox-cinema-kit defaults to V3 Cinema mode (16:9 1920x1080 30 fps, AgX filmic Blender look,
sharp R6 rigs, custom anime face decals, multi-character unpitched voices, dynamic cinema score,
and zero burned-in captions). Toggle `mode` to "cinema_subs" (V1/V2 restrained lower-third captions)
or "shorts" (legacy cashddash/story-kit 9:16 24 fps vertical Shorts).
"""
import glob
import json
import os
import shutil
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
SETTINGS = os.path.join(ROOT, "settings.json")
KEYS = os.path.join(ROOT, "keys.env")
DOTENV = os.path.join(ROOT, ".env")

MODES = {
    "cinema": {
        "aspect": 16 / 9.0,
        "fps": 30,
        "preview_res": "960x540",
        "final_res": "1920x1080",
        "preview_samples": 16,
        "final_samples": 32,
        "engine": "eevee",              # "eevee" (Blender 5 EEVEE Next raytraced) | "cycles" (path-traced GPU)
        "blur": 0.45,                   # true physical 3D shutter motion blur
        "view_transform": "AgX",
        "view_look": "AgX - Medium High Contrast",
        "chromatic_aberration": 0.010,  # subtle Blender Lens Distortion dispersion
        "grade": "cinema",              # subtle filmic rolloff (not crushed sRGB vivid)
        "captions": "none",             # V3 default: zero burned-in captions
        "rig_style": "sharp",           # razor-crisp un-beveled R6 limbs + beveled head
        "face_pack": "faces_cinema",    # bespoke 1024px anime/cartoon face decals
        "style": 3,                     # cinema spline animation (no mandatory Potemer spring wobble)
        "lufs": -15.0,
        "lra": 5.0,
        "max_shot": 14.0,
    },
    "cinema_subs": {
        "aspect": 16 / 9.0,
        "fps": 30,
        "preview_res": "960x540",
        "final_res": "1920x1080",
        "preview_samples": 16,
        "final_samples": 32,
        "engine": "eevee",
        "blur": 0.45,
        "view_transform": "AgX",
        "view_look": "AgX - Medium High Contrast",
        "chromatic_aberration": 0.010,
        "grade": "cinema",
        "captions": "lower_third",      # V1/V2 restrained white bottom-third chunks + "quotes" on dialogue
        "rig_style": "sharp",
        "face_pack": "faces_cinema",
        "style": 3,
        "lufs": -15.0,
        "lra": 5.0,
        "max_shot": 14.0,
    },
    "shorts": {
        "aspect": 9 / 16.0,
        "fps": 24,
        "preview_res": "540x960",
        "final_res": "1080x1920",
        "preview_samples": 8,
        "final_samples": 24,
        "engine": "eevee",
        "blur": 0.0,
        "view_transform": "Standard",
        "view_look": "None",
        "chromatic_aberration": 0.0,
        "grade": "vivid",
        "captions": "word",             # legacy 1-word centered Fredoka Bold pop-in
        "rig_style": "classic",
        "face_pack": "faces",
        "style": 2,
        "lufs": -14.0,
        "lra": 5.0,
        "max_shot": 3.05,
    },
}

DEFAULTS = {
    "mode": "cinema",                   # "cinema" (V3 default) | "cinema_subs" (V1/V2) | "shorts" (legacy)
    "engine": "eevee",                  # "eevee" | "cycles"
    "captions": "",                     # "" = use mode default ("none" | "lower_third" | "word")
    "rig_style": "",                    # "" = use mode default ("sharp" | "classic")
    "voice": {
        "provider": "edge",
        "speed": 1.0,
        "edge_voice": "en-US-AndrewNeural",
        "edge_higher": 1.0,             # 1.0 = natural cinema pitch (legacy Shorts used 1.26)
        "kokoro_voice": "am_puck",
        "kokoro_higher": 1.0,
        "elevenlabs_voice": "pNInz6obpgDQGcFmaJgB",
        "elevenlabs_model": "eleven_multilingual_v2",
        "elevenlabs_higher": 1.0,
        "elevenlabs_tempo": 1.0,
        "cast_voices": {
            "narrator": {"edge": "en-US-AndrewNeural", "kokoro": "am_puck"},
            "leo":      {"edge": "en-US-AndrewNeural", "kokoro": "am_puck"},
            "hero":     {"edge": "en-US-AndrewNeural", "kokoro": "am_puck"},
            "ruby":     {"edge": "en-US-AnaNeural", "kokoro": "af_bella"},
            "sister":   {"edge": "en-US-AnaNeural", "kokoro": "af_bella"},
            "kid":      {"edge": "en-US-AnaNeural", "kokoro": "af_bella"},
            "mom":      {"edge": "en-US-AvaNeural", "kokoro": "af_heart"},
            "woman":    {"edge": "en-US-JennyNeural", "kokoro": "af_nicole"},
            "villain":  {"edge": "en-US-ChristopherNeural", "kokoro": "am_adam"},
            "boss":     {"edge": "en-US-ChristopherNeural", "kokoro": "am_adam"},
            "zero":     {"edge": "en-US-ChristopherNeural", "kokoro": "am_adam"},
            "officer":  {"edge": "en-US-GuyNeural", "kokoro": "am_michael"},
            "chief":    {"edge": "en-US-GuyNeural", "kokoro": "am_michael"},
            "todd":     {"edge": "en-US-BrianNeural", "kokoro": "am_echo"},
            "oldman":   {"edge": "en-GB-RyanNeural", "kokoro": "bm_george"},
        },
    },
    "huss": False,
    "music": "",                        # "" = dynamic per-scene cinema score (legacy Shorts: "music/town_music.mp3")
    "music_db": 18,                     # cinema score sits 16-20 dB beneath dialogue with natural dynamic swells
    "main_character": "",
    "blender": "",
    "render_jobs": 2,
    "gpu_backend": "",
}


def load():
    cfg = json.loads(json.dumps(DEFAULTS))
    if os.path.exists(SETTINGS):
        mine = json.load(open(SETTINGS, encoding="utf8"))
        for k, v in mine.items():
            if isinstance(v, dict) and isinstance(cfg.get(k), dict):
                for sk, sv in v.items():
                    if isinstance(sv, dict) and isinstance(cfg[k].get(sk), dict):
                        cfg[k][sk].update(sv)
                    else:
                        cfg[k][sk] = sv
            else:
                cfg[k] = v
    return cfg


def mode_profile(mode=None, overrides=None):
    """Resolved profile dict for `mode` ("cinema" | "cinema_subs" | "shorts") plus settings.json & plan overrides."""
    cfg = load()
    m = (mode or cfg.get("mode") or "cinema").strip().lower()
    if m not in MODES:
        m = "cinema"
    prof = dict(MODES[m])
    prof["mode"] = m
    for k in ("engine", "captions", "rig_style"):
        if cfg.get(k):
            prof[k] = cfg[k]
    if overrides:
        for k, v in overrides.items():
            if v is not None and v != "":
                prof[k] = v
    return prof


def key(name):
    """A key from the environment, keys.env or .env (lines like NAME=value). Never printed."""
    if os.environ.get(name):
        return os.environ[name].strip()
    for path in (KEYS, DOTENV):
        if not os.path.exists(path):
            continue
        for line in open(path, encoding="utf8"):
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                if k.strip() == name and v.strip().strip('"'):
                    return v.strip().strip('"')
    return None


def blender_exe(required=True):
    """Find Blender: settings.json "blender", the BLENDER env var, PATH, then the usual install folders."""
    cands = [load().get("blender") or "", os.environ.get("BLENDER", ""), shutil.which("blender") or ""]
    if sys.platform == "win32":
        for base in (os.environ.get("ProgramFiles", r"C:\Program Files"), os.environ.get("LOCALAPPDATA", "")):
            cands += sorted(glob.glob(os.path.join(base, "Blender Foundation", "Blender*", "blender.exe")),
                            key=_ver, reverse=True)
        cands += sorted(glob.glob(os.path.join(os.environ.get("ProgramFiles", r"C:\Program Files"), "WindowsApps",
                                               "BlenderFoundation.Blender*", "Blender", "blender.exe")), reverse=True)
        cands += sorted(glob.glob(r"C:\Program Files (x86)\Steam\steamapps\common\Blender\blender.exe"))
    elif sys.platform == "darwin":
        cands += ["/Applications/Blender.app/Contents/MacOS/Blender",
                  os.path.expanduser("~/Applications/Blender.app/Contents/MacOS/Blender")]
    else:
        cands += ["/usr/bin/blender", "/snap/bin/blender"]
    for c in cands:
        if c and os.path.isfile(c):
            return c
    if required:
        sys.exit("Blender was not found. Install it free from https://www.blender.org/download/ "
                 "(or run: python setup_check.py) and try again.")
    return None


def _ver(path):
    import re
    m = re.search(r"Blender\s*([\d.]+)", path)
    return tuple(int(x) for x in m.group(1).split(".") if x) if m else (0,)
