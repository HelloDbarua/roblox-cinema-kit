"""Multi-character cinema voice engine for roblox-cinema-kit (@Ferds_world dialogue pipeline).

Reads <clip>/plan.json beats, synthesizes each beat with its character's own voice at natural 1.0x pitch
(or loads user recording audio/beat_NN.(wav|mp3)), applies optional diegetic audio FX (phone, megaphone,
comms, underwater, reverb_hall), preserves intentional dramatic pauses, aligns every word cleanly, and writes:
  - <clip>/audio/vo.wav           (48 kHz mono clean master dialogue track)
  - <clip>/timings.json           (word times + exact per-beat windows, speakers, spoken flags)
  - <clip>/audio/music_cues.json  (per-beat dynamic cinema music mood / track / silence cues)

Usage:
    python audio_tools/cinema_voice.py <clip_dir>
"""
import asyncio
import json
import os
import re
import subprocess
import sys
import wave

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import narrate as N  # noqa: E402
import settings  # noqa: E402

SR = 48000

# Diegetic audio FX filter chains (FFmpeg -af) matching @Ferds_world V1/V2/V3
FX_FILTERS = {
    "phone":       "highpass=f=320,lowpass=f=3300,acompressor=threshold=-20dB:ratio=4:attack=3:release=40,volume=1.15",
    "megaphone":   "highpass=f=520,lowpass=f=2700,acrusher=bits=10:mix=0.25,aecho=0.8:0.7:35:0.35,acompressor=threshold=-16dB:ratio=5",
    "comms":       "highpass=f=380,lowpass=f=2900,acompressor=threshold=-22dB:ratio=4,volume=1.08",
    "underwater":  "lowpass=f=480,aecho=0.8:0.8:55:0.4,volume=1.25",
    "reverb_hall": "aecho=0.85:0.8:45|90:0.25|0.15",
    "whisper":     "highpass=f=180,acompressor=threshold=-28dB:ratio=3,volume=0.85",
}


def _read_wav48(path):
    tmp = path + ".48k.wav"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", path, "-ar", str(SR), "-ac", "1", tmp], check=True)
    f = wave.open(tmp)
    a = np.frombuffer(f.readframes(f.getnframes()), dtype=np.int16).astype(np.float32) / 32768.0
    f.close()
    os.remove(tmp)
    return a


def _write_wav48(path, a):
    w = wave.open(path, "w")
    w.setnchannels(1)
    w.setsampwidth(2)
    w.setframerate(SR)
    w.writeframes((np.clip(a, -1.0, 1.0) * 32767).astype(np.int16).tobytes())
    w.close()


def _apply_fx(path, fx_name):
    flt = FX_FILTERS.get((fx_name or "").lower())
    if not flt:
        return path
    out = path + ".fx.wav"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", path, "-af", flt, "-ar", str(SR), "-ac", "1", out], check=True)
    os.replace(out, path)
    return path


def _trim_edges(a, sr=SR, pad_lead=0.03, pad_tail=0.06):
    hop = int(sr * 0.01)
    e = np.sqrt(np.convolve(a * a, np.ones(hop * 2) / (hop * 2), "same"))[::hop]
    db = 20 * np.log10(e + 1e-7)
    loud = db > np.percentile(db, 95) - 40
    idx = np.nonzero(loud)[0]
    if len(idx) == 0:
        return a
    i0 = max(0, idx[0] * hop - int(pad_lead * sr))
    i1 = min(len(a), (idx[-1] + 1) * hop + int(pad_tail * sr))
    return a[i0:i1]


async def _edge_synth_with_timings(text, voice, rate_str, out_mp3):
    """Synthesize with edge-tts AND collect exact WordBoundary timestamps for free."""
    import edge_tts
    comm = edge_tts.Communicate(text, voice, rate=rate_str)
    word_events = []
    with open(out_mp3, "wb") as fp:
        async for chunk in comm.stream():
            if chunk["type"] == "audio":
                fp.write(chunk["data"])
            elif chunk["type"] == "WordBoundary":
                t0 = chunk["offset"] / 1e7
                dt = chunk["duration"] / 1e7
                word_events.append((chunk["text"], t0, t0 + dt))
    return word_events


def _resolve_voice(speaker, plan_voices, cfg_voice):
    sp = (speaker or "narrator").lower()
    cast_map = dict(cfg_voice.get("cast_voices") or {})
    cast_map.update(plan_voices or {})
    entry = cast_map.get(sp)
    if isinstance(entry, str):
        return entry
    if isinstance(entry, dict):
        prov = cfg_voice.get("provider", "edge")
        return entry.get(prov) or entry.get("edge") or cfg_voice.get("edge_voice", "en-US-AndrewNeural")
    return cfg_voice.get("edge_voice", "en-US-AndrewNeural")


def _weight_times(words, dur):
    ws = [N.weight(w) for w in words]
    tot = sum(ws) or 1.0
    out, t = [], 0.0
    for w, wt in zip(words, ws):
        d = dur * wt / tot
        out.append([t, t + d])
        t += d
    return out


def make_cinema_voice(clip):
    cfg = settings.load()["voice"]
    plan = json.load(open(os.path.join(clip, "plan.json"), encoding="utf8"))
    beats = plan["beats"]
    plan_voices = plan.get("voices") or {}
    adir = os.path.join(clip, "audio")
    os.makedirs(adir, exist_ok=True)

    segments = []
    all_words, all_times = [], []
    beat_meta = []
    music_cues = []
    cur_t = 0.0

    for i, b in enumerate(beats):
        text = (b.get("text") or "").strip()
        speaker = b.get("speaker") or "narrator"
        spoken = bool(b.get("spoken", speaker != "narrator" and text.startswith('"')))
        fx = b.get("fx")
        pause_before = float(b.get("pause_before", 0.0))
        pause_after = float(b.get("pause_after", 0.28 if text else 0.0))
        min_dur = float(b.get("dur", 0.0))
        music = b.get("music")

        if pause_before > 0:
            segments.append(np.zeros(int(pause_before * SR), dtype=np.float32))
            cur_t += pause_before

        t0_beat = cur_t
        clean_text = text.strip('"“”').strip()
        b_words = [w for w in text.split() if w.strip()]

        # Check user-supplied custom beat recording first (audio/beat_00.wav or .mp3)
        custom = next((os.path.join(adir, "beat_%02d%s" % (i, ext))
                       for ext in (".wav", ".mp3", ".m4a")
                       if os.path.exists(os.path.join(adir, "beat_%02d%s" % (i, ext)))), None)

        if not clean_text:
            # Silent visual beat (e.g., aerial reveal, explosion, stinger, outro card)
            d_sil = max(0.5, min_dur)
            segments.append(np.zeros(int(d_sil * SR), dtype=np.float32))
            b_times = [[cur_t, cur_t + d_sil]]
            cur_t += d_sil
        else:
            beat_wav = os.path.join(adir, "_beat_%02d.wav" % i)
            raw_events = []
            if custom:
                a = _read_wav48(custom)
            else:
                voice = _resolve_voice(speaker, plan_voices, cfg)
                spd = float(b.get("speed", cfg.get("speed", 1.0)))
                rate_str = "%+d%%" % round((spd - 1.0) * 100)
                tmp_mp3 = os.path.join(adir, "_beat_%02d.mp3" % i)
                for attempt in range(3):
                    try:
                        raw_events = asyncio.run(_edge_synth_with_timings(clean_text, voice, rate_str, tmp_mp3))
                        if os.path.getsize(tmp_mp3) > 500:
                            break
                    except Exception:
                        if attempt == 2:
                            raise
                a = _read_wav48(tmp_mp3)
                os.remove(tmp_mp3)

            # Trim excessive silence tails while keeping natural breathing
            raw_len = len(a) / SR
            a = _trim_edges(a, SR)
            _write_wav48(beat_wav, a)
            if fx:
                _apply_fx(beat_wav, fx)
                a = _read_wav48(beat_wav)
            os.remove(beat_wav)

            # Normalize per-beat dialogue RMS cleanly so quiet voices match narrator presence
            rms_v = float(np.sqrt(np.mean(a * a)) + 1e-9)
            a = a * (0.14 / rms_v) * float(b.get("voice_gain", 1.0))
            a = np.clip(a, -0.95, 0.95)
            d_speech = len(a) / SR

            # Map word timestamps onto beat audio cleanly
            if raw_events and len(raw_events) == len(b_words):
                scale = d_speech / max(0.05, raw_events[-1][2])
                b_times = [[round(cur_t + s * scale, 3), round(cur_t + e * scale, 3)] for _, s, e in raw_events]
            else:
                b_times = [[round(cur_t + s, 3), round(cur_t + e, 3)] for s, e in _weight_times(b_words, d_speech)]

            segments.append(a)
            cur_t += d_speech
            all_words += b_words
            all_times += b_times

            # Pad if beat explicitly requests minimum screen time (`dur`) or dramatic `pause_after`
            extra = max(pause_after, min_dur - d_speech)
            if extra > 0.01:
                segments.append(np.zeros(int(extra * SR), dtype=np.float32))
                cur_t += extra

        t1_beat = cur_t
        beat_meta.append(dict(
            index=i, t0=round(t0_beat, 3), t1=round(t1_beat, 3),
            speaker=speaker, spoken=spoken, text=text, fx=fx,
            words=b_words, times=b_times,
        ))
        if music is not None:
            music_cues.append(dict(t0=round(t0_beat, 3), t1=round(t1_beat, 3), music=music))
        elif music_cues:
            music_cues[-1]["t1"] = round(t1_beat, 3)

    vo = np.concatenate(segments) if segments else np.zeros(SR, dtype=np.float32)
    out_wav = os.path.join(adir, "vo.wav")
    _write_wav48(out_wav, vo)
    dur = round(len(vo) / SR, 3)

    json.dump(dict(words=all_words, times=all_times, duration=dur, beats=beat_meta),
              open(os.path.join(clip, "timings.json"), "w", encoding="utf8"), indent=2)
    if music_cues:
        json.dump(music_cues, open(os.path.join(adir, "music_cues.json"), "w", encoding="utf8"), indent=2)
    print("cinema voice: %d beats, %.2fs, %d words -> %s" % (len(beats), dur, len(all_words), out_wav))
    return out_wav


if __name__ == "__main__":
    make_cinema_voice(os.path.abspath(sys.argv[1]))
