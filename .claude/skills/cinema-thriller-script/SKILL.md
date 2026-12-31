---
name: cinema-thriller-script
description: Write multi-act @Ferds_world-style 16:9 Roblox cinema thriller/heist/survival scripts (3 to 18 minutes) with cold opens in medias res, multi-character dialogue, Chekhov's guns, numerical progress stakes, emotional heart, dark comedy, and zero-fat endings.
---

# Cinema Thriller Script (`@Ferds_world` Blueprint)

Unlike 45-second vertical "In this town..." Shorts, cinema films hold viewers for **8 to 18 minutes** through
**feature-film plotting, multi-character voice acting, escalating set-pieces, and interlocking Chekhov's guns**.

## Core Structure (4 Acts)

1. **Cold Open *In Medias Res* (0:00–0:20):**
   - Start at peak spectacle in the first 10 seconds (e.g., 100 hitmen surrounding the street, a missile rising toward a plane window, 100 laser sights locking onto a bed).
   - Deliver an instant twist or question before explaining *how* we got here. Zero channel intros.
2. **Act I — Petty/Relatable Inciting Incident + Hard Mechanical Rule:**
   - Ground absurdly huge stakes in a relatable petty spark (a broken hamster tablet, a 1% battery unplug, visiting grandma).
   - Establish **one crystal-clear mechanical rule** with a **visible numerical tension counter** (`100 -> 1 hitmen` / `$10k -> $1M bounty`, `9:00 -> 11:00 train deadline`, `7 bends / 11 IQ stages`).
3. **Act II — Escalating Set-Pieces Solved by Wit (Every 90–150 s):**
   - Shift to a brand-new visually iconic location every 1.5–2.5 minutes.
   - Each obstacle is beaten by **clever physics, psychology, or an early planted detail**, never brute force.
   - Plant **Chekhov's guns organically** 3–8 minutes before payoff (background signage/ads, a character habit like pickpocketing during hugs, a physical button or rule).
   - Anchor the midpoint with **genuine emotional stakes** (sibling apology, a kind mentor's sacrifice) so viewers care about the climax.
4. **Act III — Betrayal Twist, Counter-Heist & Zero-Fat Ending:**
   - Reframe an earlier ally or clue as the mastermind twist.
   - Pay off the earliest planted rule/detail to reverse the trap.
   - End cleanly on a sharp **silent visual punchline** or **cliffhanger smash-cut to black** + minimalist `WATCH THIS VIDEO` card (`outro_card`). **Never beg for likes/subscribes.**

## Dialogue & Voice Rules (`plan.json`)

- Use **natural conversational pacing** (~165–180 WPM, unpitched `1.0x` voices — never speed-pitched chipmunk TTS).
- Tag every beat with `"speaker"` (`"narrator"`, `"leo"`, `"ruby"`, `"mom"`, `"villain"`, `"officer"`, `"todd"`, `"oldman"`) and `"spoken": true` whenever a character speaks aloud (wraps `"quotes"` automatically if `cinema_subs` captions are enabled).
- Use `"fx"` for diegetic voice treatment (`"phone"`, `"megaphone"`, `"comms"`, `"underwater"`, `"reverb_hall"`).
- Put `"music": "silence"` + `"pause_after": 0.4–1.0` directly before betrayals, deadpan comedy punchlines, and shock reveals.
