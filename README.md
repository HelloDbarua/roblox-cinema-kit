# Roblox Cinema Kit (`roblox-cinema-kit`)

**Built on [cashddash/story-kit](https://github.com/cashddash/story-kit) and [Town Story Engine](https://github.com/CocajolaOffical/town-story-engine) (MIT License).**
Completely overhauled from a 9:16 vertical Shorts generator into a **16:9 30 fps Blender cinema pipeline** engineered to reproduce the **`@Ferds_world` Roblox animated thriller/storytelling look** — while keeping full backward compatibility with legacy vertical Shorts (`--mode shorts`).

---

## What Changed From `cashddash/story-kit`

| Layer | Original `cashddash/story-kit` | Upgraded `roblox-cinema-kit` (`@Ferds_world` Look) |
|---|---|---|
| **Format & FPS** | `9:16` vertical (`1080×1920`), `24 fps`, `30–150s` Shorts | **`16:9` widescreen (`1920×1080`), native `30 fps`**, multi-act films (`--mode shorts` still supported) |
| **Render Engine & Color** | EEVEE `Standard` LUT + harsh OpenCV `vivid` grade | **Blender 5 EEVEE Next Raytracing** OR **Cycles GPU (OPTIX/CUDA + OIDN)**, **`AgX` filmic tone mapping**, **`Fog Glow` bloom**, **`Lens Distortion` radial RGB chromatic aberration**, subtle `cinema` grade |
| **Motion & Optics** | Potemer 480 Hz spring-bounce overshoot, `0` motion blur, `3s` shot cap | **`style: 3` clean Bezier spline poses**, **physical `0.45` 3D shutter motion blur**, **live optical `rack_focus` pulls**, **`crane` pull-outs**, **`jump_zoom`**, **sparse 3-frame blinks**, shots up to `14s` |
| **R6 Rigs & Faces** | Beveled catalog meshes + 25 shared basic PNG faces | **`rig_style: "sharp"`** razor-crisp 90° flat-shaded R6 limbs + glossy faceted hair, **35 custom 512px anime/cartoon decals** (`assets/generated/faces_cinema/`), persistent **`outfits`** & **`damage`** (`soot`/`mud`/`scuff`) |
| **Cinema Sets & 3D VFX** | Small procedural school/town `Batch` sets + 4 billboard effects | **3 cinema sets** (`cinema_bedroom`, `cinema_street_night` w/ planar wet reflections, `cinema_rooftop_city`), **diegetic 3D glowing screens** (`darkweb`, `timer`, `radar`, `chat`, `call`), **3D ambient particles** (`feathers`, `sakura`, `rain`, `embers`, `confetti`), **volumetric blasts**, **sniper laser grids**, **cyan `#00F0FF` holographic blueprints**, **instanced R6 `crowd_ring`** (40–100 hitmen) |
| **Captions & Overlays** | Giant centered 1-word Fredoka Bold pop-in over chest | **V3 Cinema default (`captions: "none"`)**, toggleable **V1/V2 `cinema_subs`** (small bottom-third sans-serif chunks with `"quotes"` on dialogue), plus `sniper_scope`, `trunk_slit`, `desaturate`, and `outro_card` (`WATCH THIS VIDEO`) |
| **Voice & Audio Mix** | Single narrator pitched `1.26×–1.34×`, 1 looping song, mono `-14 LUFS` (`1.3 LU` LRA) | **Multi-character natural `1.0×` voices** (`audio_tools/cinema_voice.py`) + **diegetic FX** (`phone`, `megaphone`, `comms`, `underwater`), **dynamic per-scene stereo score + weaponized `silence`**, `-15 LUFS / 5.0 LU` cinema mastering |

---

## Quick Start

```bash
# 1. Check dependencies (Python 3.10+, Blender 4.2+/5.x, FFmpeg)
python setup_check.py --fix

# 2. Render the flagship 16:9 30fps @Ferds_world cinema showcase
python make_video.py cinema-demo                 # fast 960x540 preview -> bounce/clips/cinema_demo/out.mp4
python make_video.py cinema-demo --final         # full 1920x1080 30fps cinema render
python make_video.py cinema-demo --engine cycles # GPU path-traced Cycles render (RTX/OPTIX/CUDA)
python make_video.py cinema-demo --mode cinema_subs  # V1/V2 restrained lower-third captions

# 3. Start your own cinema story
python make_video.py new my_thriller --script my_script.txt
# Stage bounce/clips/my_thriller/plan.json (see examples/cinema_demo/plan.json & .claude/skills/cinema-directing)
python make_video.py voice my_thriller
python make_video.py check my_thriller
python make_video.py preview my_thriller
python make_video.py final my_thriller

# 4. Legacy 9:16 vertical Shorts mode (100% preserved)
python make_video.py demo
python make_video.py new my_short --mode shorts --text "In this town, ..."
```

---

## Modes Overview (`settings.py`)

| Mode | Resolution & FPS | Captions | Grade & View Transform | Voice & Audio |
|---|---|---|---|---|
| **`cinema`** *(default — V3 style)* | `1920×1080` (`960×540` preview), `30 fps` | None (`0` burned-in captions) | `AgX` + `cinema` + RGB dispersion | Multi-voice `1.0×` + FX + dynamic stereo score (`-15 LUFS`) |
| **`cinema_subs`** *(V1/V2 style)* | `1920×1080` (`960×540` preview), `30 fps` | Lower-third white sans-serif (`"quotes"` on dialogue) | `AgX` + `cinema` + RGB dispersion | Multi-voice `1.0×` + FX + dynamic stereo score (`-15 LUFS`) |
| **`shorts`** *(legacy story-kit)* | `1080×1920` (`540×960` preview), `24 fps` | Centered 1-word Fredoka Bold pop-in | `Standard` + `vivid` | Single pitched TTS (`1.26×`) + `town_music.mp3` (`-14 LUFS`) |

---

## Key New & Overhauled Files

- `settings.py` / `settings.example.json` — `cinema`, `cinema_subs`, and `shorts` profiles + multi-character voice cast mapping.
- `blender/rbx_import.py` — `rig_style="sharp"` flat-shaded R6 cuboid limbs, glossy faceted hair, persistent `outfit_path` and procedural `damage` (`soot`/`mud`/`scuff`).
- `bounce/render/cinema_fx.py` — Diegetic 3D glowing screens, planar reflection probes, wet asphalt & Voronoi caustics shaders, ambient 3D particle systems, volumetric fireballs + debris, converging sniper lasers, cyan `#00F0FF` holographic blueprints, and instanced R6 `crowd_ring`.
- `bounce/render/setlib/cinema_bedroom.py`, `cinema_street_night.py`, `cinema_rooftop_city.py` — Cinema-scale sets with wet reflections, cutaway rooms, glowing monitors, headlight spotlights, and city skylines.
- `bounce/render/blender_render.py` — Dual EEVEE Next raytracing / Cycles OPTIX-CUDA GPU, `AgX` filmic color management, `Fog Glow` + `Lens Distortion` chromatic aberration, landscape-accurate lens shift, live optical rack-focus, and `0.45` 3D shutter motion blur.
- `tools/generate_cinema_faces.py` & `assets/generated/faces_cinema/` — 35 supersampled anime/cartoon 2D expression decals.
- `audio_tools/cinema_voice.py` & `audio_tools/mix.py` — Multi-character unpitched TTS with exact `edge-tts` WordBoundary timing, diegetic audio FX (`phone`, `megaphone`, `comms`, `underwater`), dynamic multi-genre stereo score + weaponized `silence`.
- `bounce/tools/post.py` & `bounce/tools/grade.py` — `cinema_sub`, `outro_card`, `sniper_scope`, `trunk_slit`, `desaturate`, `black_cut`, and filmic `cinema` grade.
- `.claude/skills/cinema-thriller-script/` & `.claude/skills/cinema-directing/` — Agent skills for scripting and directing `@Ferds_world`-style cinema stories.
- `examples/cinema_demo/` — Complete 5-beat 16:9 30fps thriller showcase exercising every cinema feature.

## License & Attribution

MIT Licensed (see [LICENSE](LICENSE)), built on **Story Kit** by Cash Dash (`cashddash/story-kit`) and **Town Story Engine** by Cocajola (`CocajolaOffical/town-story-engine`). Third-party bundled Roblox assets, Kenney/BigSoundBank CC0 SFX, ambientCG textures, and SIL OFL fonts keep their respective licenses.
