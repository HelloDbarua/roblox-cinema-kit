---
name: cinema-directing
description: Direct and stage 16:9 30 fps @Ferds_world-style Roblox cinema scenes in plan.json — AgX filmic looks, sharp R6 rigs, custom anime face decals, diegetic 3D screens, ambient 3D particles, optical rack focus, crane pull-outs, volumetric blasts, and dynamic cinema scoring.
---

# Cinema Directing (`mode: "cinema"`, `style: 3`)

## The 7 Visual Pillars of the `@Ferds_world` Look

1. **16:9 Widescreen at Native 30 fps (`mode: "cinema"`, `style: 3`):**
   - `style: 3` disables bouncy Potemer spring wobble on characters (clean hand-keyed Bezier spline holds + physical `0.45` shutter motion blur + sparse 3-frame natural eye blinks).
   - Never use `9:16` framing or centered 1-word TikTok captions in cinema mode (V3 default: `"captions": "none"`; V1/V2 option: `"mode": "cinema_subs"` for restrained lower-third chunks with `"quotes"` on speech).
2. **Filmic Blender `AgX` Lighting & Per-Act Color Scripting:**
   - Pick distinct looks across acts: `cinema_day` (Tokyo/suburban sun) -> `cinema_thriller` (dark blue monitor + warm lamp) -> `cinema_night` (wet reflective asphalt + volumetric headlights) -> `cinema_sunset` (crimson-gold climax) -> `cinema_underwater` (Voronoi caustics).
   - Compositor automatically applies `Fog Glow` bloom and subtle radial RGB chromatic aberration (`chromatic_aberration: 0.010`).
3. **Keep Frames Alive (`<5%` Freeze Target — V3 Upgrade):**
   - Add pervasive 3D `particles` (`feathers`, `sakura`, `rain`, `embers`, `snow`, `confetti`, `sparks`) and subtle `0.14 %/fr` camera creep or `handheld: 0.12` so dialogue shots breathe like film instead of frozen slides.
   - Only lock a shot dead-still on purpose (e.g., deadpan comedy `jump_zoom` or readable diegetic monitor insert).
4. **Sharp R6 Rigs + Custom Anime Face Decals + Persistent Continuity:**
   - `rig_style: "sharp"` gives crisp 90-degree flat-shaded R6 limbs with smooth beveled heads and faceted glossy hair.
   - Use `faces_cinema` expressions (`manic_stare`, `smug`, `smirk_side`, `panic_blush`, `shadow_villain`, `furious_vein`, `deadpan`, `knockout_xx`, `dizzy`, `closed_smile`) — 1-frame hard swaps, zero lip-sync!
   - Carry wardrobe/damage forward across beats with `"outfits": {...}` and `"damage": {"leo": "soot"}`!
5. **Diegetic 3D UI Instead of Floating HUD Text:**
   - Place `"screens": [{"screen_kind": "darkweb"|"timer"|"radar"|"chat"|"call", ...}]` physically inside the 3D set with `glow_energy > 0` so monitors light the characters' faces!
6. **Hollywood Camera Moves:**
   - Use `"rack_focus": {"from": "leo", "to": "ruby", "at": "w2", "dur": 1.2, "fstop": 1.5}` for dramatic reveals.
   - Use `"crane": {"dur": 3.0, "dist_to": 38, "el_to": 44}` for encircling `crowd_ring` spectacles.
   - Use `"jump_zoom": {"at": "w3", "factor": 1.4}` for sudden horror or deadpan comedy stings.
7. **Cinema VFX & Post Overlays:**
   - `lasers` (sniper laser grid), `blasts` (3D volumetric fireball + orange bounce light + flying debris), `blueprints` (`#00F0FF` holographic Infinite IQ wireframes), `crowd_ring` (40-100 instanced modular R6 hitmen), and `overlays` (`sniper_scope`, `trunk_slit`, `desaturate`, `outro_card`).
