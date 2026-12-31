# Roblox Cinema Kit (`roblox-cinema-kit`): Read This First

This repository is a full cinema overhaul of `cashddash/story-kit` designed to produce **`@Ferds_world`-style 16:9 30 fps Roblox animated thriller/storytelling films** in Blender (EEVEE Next raytracing or Cycles GPU), while preserving legacy 9:16 vertical Shorts (`--mode shorts`).

## Modes (`settings.json` -> `"mode"`)

- **`cinema`** *(default — V3 style)*: `1920×1080`, `30 fps`, `AgX` filmic lighting, sharp R6 rigs, custom anime faces (`faces_cinema`), physical `0.45` shutter motion blur, optical rack-focus, subtle radial chromatic aberration, multi-character unpitched voices + diegetic FX, dynamic stereo score + silence drops, **zero burned-in captions**.
- **`cinema_subs`** *(V1/V2 style)*: Same cinema look with restrained lower-third white sans-serif captions (`"quotes"` around spoken character dialogue, unquoted narration).
- **`shorts`** *(legacy story-kit)*: `1080×1920`, `24 fps`, `Standard` LUT + `vivid` grade, Potemer spring bounce, single pitched narrator, 1-word centered Fredoka captions.

## Skills

| when the user wants... | use skill |
|---|---|
| a `@Ferds_world`-style thriller/heist/survival cinema script | `cinema-thriller-script` |
| to stage `plan.json` for 16:9 cinema (rack focus, diegetic screens, particles, blasts, lasers, crowd rings) | `cinema-directing` |
| legacy 30–60s "In this town..." vertical Short script | `viral-town-script` / `town-story-scripts` |
| legacy Shorts camera & acting | `camera-and-acting` |
| a new Roblox character | `new-character` |
| installation / troubleshooting | `setup` |

## Commands

```bash
python make_video.py cinema-demo [--final] [--engine eevee|cycles] [--mode cinema|cinema_subs]
python make_video.py new <name> [--mode cinema|cinema_subs|shorts] --script script.txt
python make_video.py voice <name>
python make_video.py check <name>
python make_video.py preview <name> [--engine eevee|cycles]
python make_video.py final <name> [--engine eevee|cycles]
python make_video.py post <name> [--captions none|lower_third|word]
python make_video.py demo            # legacy 9:16 Short test
python make_video.py cast
```

## House Rules (Cinema Mode)

1. **Zero lip-sync, high-craft 2D anime decals:** Swap faces cleanly in 1 frame (`faces_cinema`), pair with crisp 30fps body gestures and sparse 3-frame blinks.
2. **Never leave frames dead-still by accident:** Use pervasive 3D `particles` (`feathers`, `sakura`, `rain`, `embers`, `sparks`) and subtle `0.14 %/fr` camera creep (`style: 3`) — only hold dead-still for intentional deadpan comedy (`jump_zoom`) or readable diegetic screens.
3. **Diegetic UI first:** Put counters, chats, radars, timers, and calls on lit 3D `screens` inside the world rather than floating text boxes.
4. **Dynamic audio & weaponized silence:** Cast distinct voices per `"speaker"` in `plan.json`, use `"fx"` (`phone`, `megaphone`, `comms`, `underwater`), shift `"music"` mood per scene, and cut to `"music": "silence"` right before twists and stings.
