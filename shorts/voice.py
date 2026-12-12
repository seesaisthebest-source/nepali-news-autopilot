"""Script (JSON) -> timeline: Nepali voice-over (edge-tts) + word timings for karaoke captions."""
import asyncio
import json
import re
import subprocess
from pathlib import Path


def probe_duration(path):
    out = subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=nw=1:nk=1", str(path)]
    )
    return float(out.decode().strip())


def estimate_words(text, total=None):
    """Fallback when TTS is unavailable: spread words over an estimated duration."""
    words = re.findall(r"\S+", text)
    weights = [len(w) + 2 for w in words]
    total = total or sum(weights) * 0.06
    t, out = 0.0, []
    for w, wt in zip(words, weights):
        d = total * wt / sum(weights)
        out.append({"w": w, "t0": t, "t1": t + d})
        t += d
    return out, total


async def _edge(text, voice, rate, pitch, out_path):
    import edge_tts

    kw = dict(rate=rate, pitch=pitch)
    try:
        comm = edge_tts.Communicate(text, voice, boundary="WordBoundary", **kw)
    except TypeError:  # older edge-tts versions only emit word boundaries
        comm = edge_tts.Communicate(text, voice, **kw)
    words = []
    with open(out_path, "wb") as f:
        async for ch in comm.stream():
            if ch["type"] == "audio":
                f.write(ch["data"])
            elif ch["type"] == "WordBoundary":
                words.append({"w": ch["text"], "t0": ch["offset"] / 1e7,
                              "t1": (ch["offset"] + ch["duration"]) / 1e7})
    return words


def remap_caption(words, caption):
    """Show `caption` (e.g. Roman Nepali) but keep the timing of the spoken words."""
    rw = re.findall(r"\S+", caption)
    if not words or not rw:
        return words
    if len(rw) == len(words):
        return [{"w": r, "t0": w["t0"], "t1": w["t1"]} for r, w in zip(rw, words)]
    tot_d = float(sum(len(w["w"]) for w in words)) or 1.0
    cs, ts, acc = [], [], 0.0
    for w in words:
        cs.append(acc / tot_d)
        ts.append(w["t0"])
        acc += len(w["w"])
    cs.append(1.0)
    ts.append(words[-1]["t1"])
    tot = float(sum(len(r) for r in rw))
    out, acc = [], 0.0
    for r in rw:
        a = _interp(acc / tot, cs, ts)
        acc += len(r)
        b = _interp(acc / tot, cs, ts)
        out.append({"w": r, "t0": a, "t1": b})
    return out


def _interp(x, xs, ys):
    for i in range(1, len(xs)):
        if x <= xs[i]:
            span = (xs[i] - xs[i - 1]) or 1e-9
            return ys[i - 1] + (ys[i] - ys[i - 1]) * (x - xs[i - 1]) / span
    return ys[-1]


def synth(text, cfg, out_path):
    v = cfg["voice"]
    words = asyncio.run(_edge(text, v["name"], v["rate"], v["pitch"], out_path))
    dur = probe_duration(out_path)
    if not words:  # no boundary events -> distribute words across the real audio length
        words, _ = estimate_words(text, dur)
    return words, dur


def build_timeline(script, cfg, workdir, use_voice=True):
    workdir = Path(workdir)
    workdir.mkdir(parents=True, exist_ok=True)
    lead, tail = cfg["voice"]["lead"], cfg["voice"]["tail"]
    t = 0.45  # short intro before the first scene's voice
    scenes, voices = [], []
    for i, sc in enumerate(script["scenes"]):
        text = sc["say"].strip()
        mp3 = workdir / f"v{i:02d}.mp3"
        words, vdur, ok = None, None, False
        if use_voice:
            try:
                words, vdur = synth(text, cfg, mp3)
                ok = True
            except Exception as e:  # offline / edge-tts missing
                print(f"[voice] scene {i}: TTS failed ({e}); using estimated timing")
        if not ok:
            words, vdur = estimate_words(text)
        if sc.get("caption"):
            words = remap_caption(words, sc["caption"])
        words = [{"w": w["w"], "t0": w["t0"] + lead, "t1": w["t1"] + lead} for w in words]
        dur = max(2.2, lead + vdur + tail)
        s = dict(sc)
        s.update(start=round(t, 3), dur=round(dur, 3), words=words, cont=bool(sc.get("cont")))
        scenes.append(s)
        if ok:
            voices.append({"file": str(mp3), "start": t + lead})
        t += dur
    total = t + 0.9
    return {"total": total, "scenes": scenes, "voices": voices, "brand": cfg["brand"]}


def load_script(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)
