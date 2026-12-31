"""Cinema & Shorts audio mixer: places dialogue, dynamic multi-mood score (or single song), SFX & ambience,
ducks score smoothly under dialogue, supports weaponized silence drops, and masters to EBU R128 loudness.

Usage:
    python audio_tools/mix.py [total_seconds]   (run inside clip folder)

Upgraded for roblox-cinema-kit:
- True stereo (48 kHz, 2-channel) cinema mixing with subtle stereo width on score & SFX.
- Reads audio/music_cues.json for per-scene genre-shifting score ("thriller", "piano", "action",
  "stealth", "tension", "heist", "silence", or path to any .mp3/.wav track) with crisp silence dropouts!
- Cinema mode masters at -15.0 LUFS / LRA=5.0 (preserving @Ferds_world 4.2-4.9 LU theatrical range);
  legacy Shorts mode retains -14.0 LUFS + music/town_music.mp3.
"""
import glob
import json
import os
import subprocess
import sys
import wave

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.append(os.path.join(ROOT, "bounce", "core"))
sys.path.insert(0, ROOT)
from names import plain  # noqa: E402
import settings  # noqa: E402

SR = 48000
rs = np.random.RandomState(7)


def load_mono(p):
    tmp = "audio/_t.wav"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", p, "-ar", str(SR), "-ac", "1", tmp], check=True)
    f = wave.open(tmp)
    x = np.frombuffer(f.readframes(f.getnframes()), dtype=np.int16).astype(np.float32) / 32768.0
    f.close()
    return x


def load_stereo(p):
    tmp = "audio/_ts.wav"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", p, "-ar", str(SR), "-ac", "2", tmp], check=True)
    f = wave.open(tmp)
    x = np.frombuffer(f.readframes(f.getnframes()), dtype=np.int16).astype(np.float32).reshape(-1, 2) / 32768.0
    f.close()
    if os.path.exists(tmp):
        os.remove(tmp)
    return x


def save_stereo(p, x):
    w = wave.open(p, "w")
    w.setnchannels(2)
    w.setsampwidth(2)
    w.setframerate(SR)
    w.writeframes((np.clip(x, -1.0, 1.0) * 32767).astype(np.int16).tobytes())
    w.close()


rms = lambda x: 20 * np.log10(np.sqrt(np.mean(x * x)) + 1e-9)
t_ = lambda d: np.arange(int(d * SR)) / SR
def env(d, a=0.005, r=None): t = t_(d); r = r or d; return np.minimum(1, t / a) * np.exp(-t / (r / 4))
def tone(f, d, a=0.004, harm=(1, 0.3, 0.1)): t = t_(d); return sum(h * np.sin(2 * np.pi * f * (i + 1) * t) for i, h in enumerate(harm)) * env(d, a)
def noise(d): return rs.randn(int(d * SR))
def smooth(x, n): return np.convolve(x, np.ones(n) / n, "same")


# Synth SFX fallbacks (includes cinema gunshots, glass shatter, horror sting, sub-bass riser)
SFX = {
    "whoosh": lambda: smooth(noise(0.34), 60) * np.sin(np.pi * t_(0.34) / 0.34) ** 2 * 5.0,
    "pop": lambda: np.sin(2 * np.pi * (520 * t_(0.09) + 2600 * t_(0.09) ** 2)) * env(0.09, 0.002),
    "sparkle": lambda: sum(np.pad(tone(f, 0.5, 0.002, (1, 0.2)), (int(i * 0.045 * SR), int((4 - i) * 0.045 * SR))) for i, f in enumerate([1568, 1976, 2349, 3136, 3951])) * 0.5,
    "ding": lambda: tone(1760, 0.7, 0.002, (1, 0.4, 0.15)) * 0.7,
    "boing": lambda: np.sin(2 * np.pi * np.cumsum(180 + 240 * np.abs(np.sin(2 * np.pi * 7 * t_(0.38)))) / SR) * env(0.38, 0.004),
    "thud": lambda: np.sin(2 * np.pi * np.cumsum(120 * np.exp(-t_(0.25) * 14) + 45) / SR) * env(0.25, 0.002) * 1.4,
    "boom": lambda: (np.sin(2 * np.pi * np.cumsum(95 * np.exp(-t_(1.1) * 4.5) + 32) / SR) + 0.55 * smooth(noise(1.1), 18)) * env(1.1, 0.003, 0.9),
    "gunshot": lambda: (noise(0.45) * env(0.45, 0.001, 0.18) * 1.6 + np.sin(2 * np.pi * np.cumsum(180 * np.exp(-t_(0.45) * 28) + 48) / SR) * env(0.45, 0.001, 0.22)),
    "lock_click": lambda: (tone(2200, 0.045, 0.001, (1, 0.5)) + noise(0.045) * env(0.045, 0.001, 0.02) * 0.6),
    "horror_sting": lambda: (tone(55, 1.4, 0.01, (1, 0.7, 0.5, 0.4)) + tone(58.5, 1.4, 0.01, (0.8, 0.5))) * env(1.4, 0.02, 1.2),
    "riser": lambda: (np.sin(2 * np.pi * np.cumsum(48 + 90 * (t_(2.2) / 2.2) ** 2.2) / SR) + 0.35 * smooth(noise(2.2), 25) * (t_(2.2) / 2.2)) * (t_(2.2) / 2.2) ** 1.5,
    "phone_ring": lambda: sum(np.pad(tone(f, 0.14, 0.002, (1, 0.25)), (int(i * 0.13 * SR), int((5 - i) * 0.13 * SR))) for i, f in enumerate([1046, 1318, 1568, 1318, 1568, 2093])) * 0.5,
    "sad": lambda: np.concatenate([tone(392, 0.28, 0.01, (1, 0.5)), tone(311, 0.5, 0.01, (1, 0.5))]) * 0.6,
    "rise": lambda: np.sin(2 * np.pi * np.cumsum(300 + 900 * (t_(0.5) / 0.5) ** 2) / SR) * np.sin(np.pi * t_(0.5) / 0.5) * 0.6,
    "fall": lambda: np.sin(2 * np.pi * np.cumsum(1100 - 800 * (t_(0.5) / 0.5)) / SR) * np.sin(np.pi * t_(0.5) / 0.5) * 0.6,
    "tick": lambda: tone(2400, 0.04, 0.001, (1,)) * 0.5,
}


# ---- Dynamic Multi-Genre Cinema Score Synthesizer (stereo fallback when no custom score .mp3 is provided)
def _synth_mood(mood, dur):
    n = max(1, int(dur * SR))
    t = np.arange(n, dtype=np.float32) / SR
    m = (mood or "thriller").lower()
    if m == "silence":
        return np.zeros((n, 2), dtype=np.float32)
    L = np.zeros(n, dtype=np.float32)
    R = np.zeros(n, dtype=np.float32)
    if m in ("thriller", "tension"):
        # Dark pulsing sub-bass + ticking 16th hi-hat + eerie minor pad (Ferds V1 dark-web / V2 camp)
        pulse = 0.55 + 0.45 * np.sin(2 * np.pi * 2.0 * t)
        sub = (0.55 * np.sin(2 * np.pi * 55.0 * t) + 0.25 * np.sin(2 * np.pi * 110.0 * t)) * pulse
        pad_l = 0.16 * np.sin(2 * np.pi * 220.0 * t) + 0.14 * np.sin(2 * np.pi * 261.63 * t)
        pad_r = 0.16 * np.sin(2 * np.pi * 221.2 * t) + 0.14 * np.sin(2 * np.pi * 329.63 * t)
        L += sub + pad_l
        R += sub + pad_r
        step = int(0.25 * SR)
        tk = tone(1850, 0.035, 0.001, (1, 0.2)) * 0.18
        for i in range(0, n - len(tk), step):
            L[i:i + len(tk)] += tk
            R[i:i + len(tk)] += tk * 0.85
    elif m == "piano":
        # Emotional slow solo minor-major arpeggio piano (Ferds V1 apology / V2 Old Man 0041)
        notes = [220.0, 261.63, 329.63, 392.0, 174.61, 220.0, 261.63, 329.63]
        beat = 0.72
        k = 0
        while k * beat < dur:
            f = notes[k % len(notes)]
            nt = tone(f, min(1.4, dur - k * beat), 0.012, (1.0, 0.32, 0.12, 0.05)) * 0.42
            i = int(k * beat * SR)
            m_len = min(len(nt), n - i)
            pan = 0.42 if k % 2 == 0 else 0.58
            L[i:i + m_len] += nt[:m_len] * (1 - pan) * 1.4
            R[i:i + m_len] += nt[:m_len] * pan * 1.4
            k += 1
    elif m in ("action", "heist"):
        # Driving 132 BPM cinematic bass & taiko percussion pulse (Ferds V1 standoff / V3 chase)
        beat = 60.0 / 132.0
        riff = [73.42, 73.42, 87.31, 98.0, 73.42, 73.42, 110.0, 98.0]
        k = 0
        while k * beat < dur:
            i = int(k * beat * SR)
            f = riff[k % len(riff)]
            bnote = tone(f, 0.22, 0.004, (1.0, 0.55, 0.25)) * 0.55
            m_len = min(len(bnote), n - i)
            L[i:i + m_len] += bnote[:m_len]
            R[i:i + m_len] += bnote[:m_len]
            if k % 2 == 0:
                kick = np.sin(2 * np.pi * np.cumsum(130 * np.exp(-t_(0.16) * 22) + 42) / SR) * env(0.16, 0.002) * 0.65
                kl = min(len(kick), n - i)
                L[i:i + kl] += kick[:kl]
                R[i:i + kl] += kick[:kl]
            k += 1
    elif m == "stealth":
        # Mischievous pizzicato stealth plucks (Ferds V3 hitman website / V1 pickpocket)
        beat = 0.34
        notes = [196.0, 233.08, 293.66, 261.63, 196.0, 246.94, 311.13, 293.66]
        k = 0
        while k * beat < dur:
            i = int(k * beat * SR)
            pl = tone(notes[k % len(notes)], 0.14, 0.002, (1.0, 0.2)) * 0.38
            ml = min(len(pl), n - i)
            L[i:i + ml] += pl[:ml] * (0.8 if k % 2 else 1.1)
            R[i:i + ml] += pl[:ml] * (1.1 if k % 2 else 0.8)
            k += 1
    else:
        # Upbeat bright marimba fallback (legacy Shorts bed)
        beat = 60.0 / 112.0
        chords = [[261.6, 329.6, 392.0], [196.0, 246.9, 293.7], [220.0, 261.6, 329.6], [174.6, 220.0, 261.6]]
        b = 0
        while b * beat < dur:
            ch = chords[(b // 4) % 4]
            step = b % 4
            for freq, off, g in ((ch[0] / 2, 0.0, 0.45), (ch[[0, 2, 1, 2][step]] * 2, 0.0, 0.32), (ch[[1, 0, 2, 1][step]] * 2, 0.5, 0.25)):
                i = int((b + off) * beat * SR)
                x = tone(freq, 0.28, 0.003, (1, 0.25)) * g
                ml = min(len(x), n - i)
                if ml > 0:
                    L[i:i + ml] += x[:ml]
                    R[i:i + ml] += x[:ml]
            b += 1
    return np.stack([L, R], axis=-1)


def _build_music_stereo(n, cfg, is_cinema):
    cues_path = os.path.join("audio", "music_cues.json")
    if os.path.exists(cues_path):
        cues = json.load(open(cues_path, encoding="utf8"))
        out = np.zeros((n, 2), dtype=np.float32)
        for c in cues:
            i0 = max(0, int(float(c["t0"]) * SR))
            i1 = min(n, int(float(c["t1"]) * SR))
            if i1 <= i0:
                continue
            spec = str(c["music"])
            if spec.lower() == "silence":
                continue
            # Custom audio file path OR built-in synth cinema mood
            fp = spec if os.path.isfile(spec) else os.path.join(ROOT, spec)
            if os.path.isfile(fp):
                tr = load_stereo(fp)
                seg = np.tile(tr, (1 + (i1 - i0) // max(1, len(tr)), 1))[:i1 - i0]
            else:
                seg = _synth_mood(spec, (i1 - i0 + 32) / SR)[:i1 - i0]
            r_cur = rms(seg)
            if r_cur > -80:
                seg = seg * 10 ** ((-22.0 - r_cur) / 20.0)
            fade = min(int(0.18 * SR), len(seg) // 3)
            if fade > 1:
                seg[:fade] *= np.linspace(0, 1, fade)[:, None]
                seg[-fade:] *= np.linspace(1, 0, fade)[:, None]
            m_len = min(len(seg), i1 - i0)
            out[i0:i0 + m_len] += seg[:m_len]
        return out, "dynamic_cinema_score"

    mfile = next((f for f in sorted(glob.glob("audio/music.*"))), None)
    if not mfile and not is_cinema:
        p = os.path.join(settings.ROOT, cfg.get("music") or "-")
        mfile = p if os.path.isfile(p) else None
    if mfile:
        tr = load_stereo(mfile)
        tiled = np.tile(tr, (1 + n // max(1, len(tr)), 1))[:n]
        return tiled, os.path.basename(mfile)
    return _synth_mood("thriller" if is_cinema else "shorts", n / SR), ("cinema_thriller_bed" if is_cinema else "synth_bed")


# ------------------------------------------------------------------ main mix
vo = load_mono("audio/vo.wav")
n = int(float(sys.argv[1]) * SR) if len(sys.argv) > 1 else len(vo) + int(0.35 * SR)
vo = np.pad(vo, (0, max(0, n - len(vo))))[:n]

CFG = settings.load()
IS_CINEMA = os.environ.get("CINEMA_MODE", "1" if CFG.get("mode", "cinema").startswith("cinema") else "0") == "1"

music, music_label = _build_music_stereo(n, CFG, IS_CINEMA)

LIB = os.path.join(ROOT, "assets", "sfx")
ALIAS = {"thud": "hit_soft", "pop": "ui_pop", "tick": "ui_toggle", "whoosh": "whoosh"}
_lib = {}


def sample(name, t):
    name = ALIAS.get(name, name)
    if name not in _lib:
        plain(name)
        fs = sorted(glob.glob(os.path.join(LIB, name + "_[0-9]*.wav"))) or sorted(glob.glob(os.path.join(LIB, name + ".wav")))
        _lib[name] = [load_mono(f) for f in fs]
    v = _lib[name]
    if not v:
        return None
    return v[int(t * 1000 + 7) % len(v)]


active_vo = vo[np.abs(vo) > 0.01]
vr = float(rms(active_vo)) if len(active_vo) else -20.0
K = 10 ** ((vr + (6 if IS_CINEMA else 5)) / 20.0) / 0.9

sfx_st = np.zeros((n, 2), dtype=np.float32)
for ev in (json.load(open("sfx.json")) if os.path.exists("sfx.json") else []):
    t, name, gain = ev[:3]
    x = sample(name, t)
    if x is None and name in SFX:
        x = SFX[name]()
        x = x / (np.abs(x).max() + 1e-9) * 0.9
    if x is None:
        continue
    if len(ev) > 3 and ev[3]:
        L_trim = int(ev[3] * SR)
        if L_trim < len(x):
            x = x[:L_trim].copy()
            f = min(L_trim // 2, int(0.25 * SR))
            x[-f:] *= np.linspace(1, 0, f)
    i = int(max(0, t) * SR)
    m = min(len(x), n - i)
    if m > 0:
        # Subtle deterministic stereo spread on SFX so gunshots/foley breathe cleanly
        pan = 0.5 + 0.14 * np.sin(t * 13.7)
        sfx_st[i:i + m, 0] += x[:m] * gain * K * (1.0 - pan * 0.3)
        sfx_st[i:i + m, 1] += x[:m] * gain * K * (0.7 + pan * 0.3)

amb = np.zeros((n, 2), dtype=np.float32)
for t0, t1, name, db in (json.load(open("amb.json")) if os.path.exists("amb.json") else []):
    x = sample(name, 0)
    if x is None:
        continue
    i0, i1 = int(t0 * SR), min(n, int(t1 * SR))
    if i1 <= i0:
        continue
    off = int((t0 * 7.3 % (len(x) / SR)) * SR)
    seg = np.tile(x, 2 + (i1 - i0) // len(x))[off:off + i1 - i0]
    seg = seg * 10 ** ((vr - db - rms(x)) / 20.0)
    f = min(int(0.15 * SR), len(seg) // 2)
    seg[:f] *= np.linspace(0, 1, f)
    seg[-f:] *= np.linspace(1, 0, f)
    amb[i0:i1, 0] += seg
    amb[i0:i1, 1] += seg

# Smooth score ducking under dialogue (respects intentional silence sections!)
e_env = smooth(np.abs(vo), int(0.14 * SR))
duck = 1.0 - (0.50 if IS_CINEMA else 0.45) * np.clip(e_env / (e_env.max() * 0.25 + 1e-9), 0, 1)
active_m = music[np.abs(music) > 1e-4]
if len(active_m):
    m_db = float(os.environ.get("MUSIC_DB") or CFG.get("music_db", 18 if IS_CINEMA else 14))
    music *= 10 ** ((vr - m_db - rms(active_m)) / 20.0)
    music *= duck[:, None]

vo_st = np.stack([vo, vo], axis=-1)
mix = vo_st + music + sfx_st + amb
fade = min(int(0.05 * SR), n // 2)
if fade > 1:
    mix[-fade:] *= np.linspace(1, 0, fade)[:, None]
save_stereo("audio/mix.wav", mix * 0.8)

target_lufs = float(os.environ.get("TARGET_LUFS") or (-15.0 if IS_CINEMA else -14.0))
target_lra = float(os.environ.get("TARGET_LRA") or (5.0 if IS_CINEMA else 5.0))
comp = "acompressor=threshold=-20dB:ratio=2.2:attack=8:release=110" if IS_CINEMA else "acompressor=threshold=-18dB:ratio=3:attack=5:release=80"
subprocess.run([
    "ffmpeg", "-v", "error", "-y", "-i", "audio/mix.wav",
    "-af", "%s,loudnorm=I=%.1f:TP=-1:LRA=%.1f" % (comp, target_lufs, target_lra),
    "-ar", "48000", "-ac", "2", "audio/final_audio.wav",
], check=True)
print(json.dumps({
    "mode": "cinema" if IS_CINEMA else "shorts",
    "seconds": round(n / SR, 2),
    "voice_rms_db": round(vr, 1),
    "music": music_label,
    "target_lufs": target_lufs,
    "sfx_events": int(len(json.load(open("sfx.json")))) if os.path.exists("sfx.json") else 0,
}))
if os.path.exists("audio/_t.wav"):
    os.remove("audio/_t.wav")
