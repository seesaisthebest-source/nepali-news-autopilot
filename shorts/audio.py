"""Audio mix: voice-over + synthesized background music (auto-ducked) + synthesized SFX. No copyrighted audio."""
import subprocess
import wave

import numpy as np

SR = 44100
rng = np.random.default_rng(7)


def _decode(path):
    raw = subprocess.check_output(
        ["ffmpeg", "-v", "error", "-i", str(path), "-f", "f32le", "-ac", "1", "-ar", str(SR), "-"]
    )
    return np.frombuffer(raw, dtype=np.float32).astype(np.float64)


def _smooth(x, n):
    k = np.ones(n) / n
    return np.convolve(x, k, mode="same")


# ---------------- SFX ----------------
def _t(d):
    return np.arange(int(d * SR)) / SR


def sfx_pop():
    t = _t(.14)
    ph = 2 * np.pi * np.cumsum(np.linspace(760, 260, len(t))) / SR
    return np.sin(ph) * np.exp(-t * 34) * .7


def sfx_ding():
    t = _t(.9)
    s = sum(a * np.sin(2 * np.pi * f * t) for f, a in ((1318.5, 1), (1976, .45), (2637, .2)))
    return s * np.exp(-t * 6.5) * .35


def sfx_alert():
    out = np.zeros(int(.45 * SR))
    for k, f in enumerate((880, 660)):
        t = _t(.11)
        b = np.sign(np.sin(2 * np.pi * f * t)) * .25 * np.exp(-t * 14) + np.sin(2 * np.pi * f * t) * .3
        i = int(k * .16 * SR)
        out[i:i + len(b)] += b
    return out


def sfx_hit():
    t = _t(.5)
    ph = 2 * np.pi * np.cumsum(np.linspace(150, 42, len(t))) / SR
    return (np.sin(ph) * np.exp(-t * 9) + rng.standard_normal(len(t)) * np.exp(-t * 60) * .25) * .9


def sfx_tick():
    t = _t(.05)
    return np.sin(2 * np.pi * 2200 * t) * np.exp(-t * 110) * .45


def sfx_whoosh():
    n = int(.6 * SR)
    t = np.arange(n) / SR
    noise = rng.standard_normal(n)
    air = noise - _smooth(noise, 28)            # high-passed noise
    env = np.sin(np.pi * np.clip(t / .6, 0, 1)) ** 2.2
    sweep = np.sin(2 * np.pi * np.cumsum(np.linspace(260, 1500, n)) / SR) * .06
    return (air * .22 + sweep) * env


SFX = {"pop": sfx_pop, "ding": sfx_ding, "alert": sfx_alert, "hit": sfx_hit, "tick": sfx_tick, "whoosh": sfx_whoosh}
GAIN = {"pop": .55, "ding": .55, "alert": .5, "hit": .7, "tick": .4, "whoosh": .6}


# ---------------- music ----------------
def music(dur, bpm=96):
    n = int(dur * SR)
    t = np.arange(n) / SR
    beat = 60 / bpm
    bar = beat * 4
    chords = [(110.0, 130.81, 164.81), (87.31, 130.81, 174.61), (130.81, 164.81, 196.0), (98.0, 123.47, 196.0)]  # Am F C G
    pad = np.zeros(n)
    bass = np.zeros(n)
    arp = np.zeros(n)
    for b in range(int(dur / bar) + 2):
        c = chords[b % 4]
        i0, i1 = int(b * bar * SR), min(n, int((b + 1) * bar * SR + .4 * SR))
        if i0 >= n:
            break
        tt = np.arange(i1 - i0) / SR
        env = np.minimum(tt / .35, 1) * np.exp(-np.maximum(tt - bar, 0) * 5)
        for f in c:
            for det in (-.4, .4):
                pad[i0:i1] += np.sin(2 * np.pi * (f * 2 + det) * tt) * env * .05 + np.sin(2 * np.pi * (f * 4 + det) * tt) * env * .015
        bt = np.arange(int(bar * 2 * SR / 2)) / SR
        for k in (0, 2):
            j = i0 + int(k * beat * SR)
            seg = np.sin(2 * np.pi * (c[0] / 2) * bt[:int(beat * 1.8 * SR)]) * np.exp(-bt[:int(beat * 1.8 * SR)] * 2.2) * .35
            m = min(len(seg), n - j)
            if m > 0:
                bass[j:j + m] += seg[:m]
        for k in range(8):
            f = c[k % 3] * 4
            j = i0 + int(k * beat / 2 * SR)
            ta = np.arange(int(.35 * SR)) / SR
            seg = np.sin(2 * np.pi * f * ta) * np.exp(-ta * 9) * .06
            m = min(len(seg), n - j)
            if m > 0:
                arp[j:j + m] += seg[:m]
    drums = np.zeros(n)
    for k in range(int(dur / beat) + 1):
        j = int(k * beat * SR)
        if k % 2 == 0:  # soft kick
            tk = np.arange(int(.22 * SR)) / SR
            seg = np.sin(2 * np.pi * np.cumsum(np.linspace(120, 46, len(tk))) / SR) * np.exp(-tk * 16) * .5
            m = min(len(seg), n - j)
            if m > 0:
                drums[j:j + m] += seg[:m]
        h = j + int(beat / 2 * SR)  # off-beat hat
        th = np.arange(int(.04 * SR))
        seg = (rng.standard_normal(len(th)) * np.exp(-th / SR * 90))
        seg = (seg - _smooth(seg, 6)) * .08
        m = min(len(seg), n - h)
        if m > 0 and h > 0:
            drums[h:h + m] += seg[:m]
    m = pad + bass + arp + drums
    fade = np.clip((dur - t) / 1.5, 0, 1) * np.clip(t / .8, 0, 1)
    return m * fade


# ---------------- mix ----------------
def mix(timeline, sfx_events, out_wav, music_volume=.28, bpm=96):
    dur = timeline["total"]
    n = int(dur * SR) + SR
    voice = np.zeros(n)
    for v in timeline["voices"]:
        sig = _decode(v["file"])
        i = int(v["start"] * SR)
        voice[i:i + len(sig)] += sig[:max(0, n - i)]
    mus = music(dur + 1, bpm)
    mus = np.pad(mus, (0, max(0, n - len(mus))))[:n]
    env = _smooth(np.abs(voice), int(.18 * SR))
    env = np.clip(env / (np.percentile(env[env > 1e-4], 90) if (env > 1e-4).any() else 1), 0, 1)
    duck = 1 - .68 * _smooth(env, int(.25 * SR))
    fx = np.zeros(n)
    for ev in sfx_events:
        s = SFX.get(ev["type"])
        if not s:
            continue
        sig = s() * GAIN.get(ev["type"], .5)
        i = int(max(0, ev["t"]) * SR)
        m = min(len(sig), n - i)
        if m > 0:
            fx[i:i + m] += sig[:m]
    left = voice + mus * music_volume * duck + fx * .5
    d = int(.012 * SR)  # tiny Haas delay on music/fx side for width
    right = voice + np.roll(mus, d) * music_volume * duck + np.roll(fx, d) * .5
    st = np.stack([left, right], 1)
    st /= max(1e-6, np.abs(st).max()) / .9
    pcm = (st * 32767).astype("<i2")
    with wave.open(str(out_wav), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())
    return out_wav
