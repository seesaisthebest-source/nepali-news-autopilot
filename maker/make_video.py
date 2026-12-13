#!/usr/bin/env python3
"""
topic.json  ->  720x1280 explainer Short (animated cards + AI voice + subtitles + progress bar)

Run:   python maker/make_video.py maker/topic.json
Test:  python maker/make_video.py maker/topic.json --silent   (no voice, quick layout check)
"""
import argparse, asyncio, html, json, math, os, re, shutil, socket, subprocess, sys
from pathlib import Path

W, H = 720, 1280

# name: (main color, gradient1, gradient2)
PALETTE = {
    "blue":   ("#1f4fbf", "#1b3fa0", "#2f64d8"),
    "red":    ("#d63a22", "#c8301a", "#ef5a3a"),
    "green":  ("#0f6b3a", "#0d5c33", "#1f8a52"),
    "purple": ("#6a2c91", "#5a2380", "#8d44b8"),
    "teal":   ("#0f6a86", "#0d5f7a", "#1f87a8"),
    "orange": ("#e0701a", "#d9600f", "#f59a3c"),
    "ink":    ("#1d2a3a", "#1d2a3a", "#3a4a5e"),
}


# ----------------------------------------------------------------- helpers
def rich(text):
    """Escape html, then turn {{blue|Debit Card}} into a coloured span."""
    t = html.escape(str(text)).replace("&lt;br&gt;", "<br>")
    return re.sub(r"\{\{(\w+)\|(.+?)\}\}", r'<span class="c-\1">\2</span>', t)


def probe_duration(path):
    out = subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "default=nw=1:nk=1", str(path)], text=True)
    return float(out.strip())


def run(cmd):
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)


def chunk_text(txt, maxw=7):
    """Split narration into short subtitle phrases (balanced word groups)."""
    parts = re.split(r"(?<=[।.!?,;:])\s+", txt.strip())
    out = []
    for p in parts:
        words = p.split()
        if not words:
            continue
        k = math.ceil(len(words) / maxw)
        size = math.ceil(len(words) / k)
        for i in range(0, len(words), size):
            out.append(" ".join(words[i:i + size]))
    return out


def can_reach(host):
    try:
        socket.create_connection((host, 443), 3).close()
        return True
    except OSError:
        return False


# ----------------------------------------------------------------- html
def css():
    rules = []
    for name, (c, g1, g2) in PALETTE.items():
        rules.append(f".k-{name}{{--c:{c};--g1:{g1};--g2:{g2}}} .c-{name}{{color:{c}}}")
    return "\n".join(rules)


def build_scene_html(scene, topic, dur, chunks, start, total, web_fonts):
    brand = topic.get("brand", "THE PUBLIC RECORD")
    blocks = scene.get("blocks", [])
    units = sum(len(b.get("items", [])) if b["type"] in ("cards", "boxes") else 1 for b in blocks)
    units = max(units, 1)
    step = min(0.8, max(0.25, dur * 0.5 / units))
    counter = {"i": 0}

    def d():
        v = 0.45 + counter["i"] * step
        counter["i"] += 1
        return f"--d:{v:.2f}s"

    body = []
    for b in blocks:
        t = b["type"]
        if t == "cards":
            cells = []
            for it in b["items"]:
                if "tag" in it:
                    cells.append(card_html(it, d(), small=True))
                else:
                    cells.append(
                        f'<div class="plain blk" style="{d()}"><div>{rich(it.get("title",""))}</div>'
                        f'<small>{rich(it.get("sub",""))}</small></div>')
            body.append(f'<div class="grid">{"".join(cells)}</div>')
        elif t == "card":
            body.append(f'<div class="single">{card_html(b, d(), small=False)}</div>')
        elif t == "boxes":
            sep = b.get("sep")
            cells = []
            for n, it in enumerate(b["items"]):
                if sep and n > 0:
                    cells.append(f'<div class="sep blk" style="{d()}">{html.escape(sep)}</div>')
                col = it.get("color", "ink")
                cells.append(
                    f'<div class="box k-{col} blk" style="{d()}">'
                    f'<div class="ic">{html.escape(it.get("icon",""))}</div>{rich(it.get("text",""))}</div>')
            body.append(f'<div class="row n{len(b["items"])}">{"".join(cells)}</div>')
        elif t == "pill":
            body.append(f'<div class="pill blk" style="{d()}">{rich(b["text"])}</div>')
        elif t == "stat":
            col = b.get("color", "green")
            body.append(
                f'<div class="stat k-{col} blk" style="{d()}"><small>{rich(b.get("small",""))}</small>'
                f'<big>{rich(b["big"])}</big></div>')
        elif t == "note":
            body.append(f'<div class="note blk" style="{d()}">{rich(b["text"])}</div>')

    fonts = ('<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Poppins:wght@500;600;700'
             '&family=Noto+Sans+Devanagari:wght@500;600;700&display=swap">') if web_fonts else ""
    data = json.dumps({"chunks": chunks, "start": start, "total": total}, ensure_ascii=False)

    return f"""<!doctype html><html><head><meta charset="utf-8">{fonts}
<style>
*{{box-sizing:border-box;margin:0;padding:0}}
html,body{{width:{W}px;height:{H}px;overflow:hidden}}
body{{font-family:'Poppins','Noto Sans Devanagari','Noto Sans','Hind',sans-serif;
 background:linear-gradient(180deg,#eaeff2 0%,#d8dee2 100%);color:#1d2a3a;position:relative}}
{css()}
.blk{{animation:pop .55s cubic-bezier(.2,.8,.2,1) both;animation-delay:var(--d,0s)}}
@keyframes pop{{from{{opacity:0;transform:translateY(26px) scale(.95)}}to{{opacity:1;transform:none}}}}
#body{{flex:1;width:100%;display:flex;flex-direction:column;justify-content:center;align-items:center;gap:26px;padding-bottom:30px}}
#stage{{position:absolute;left:40px;right:40px;top:130px;height:860px;display:flex;flex-direction:column;
 align-items:center;gap:24px}}
h1{{font-size:46px;font-weight:700;text-align:center;line-height:1.35;margin-bottom:6px}}
.grid{{display:grid;grid-template-columns:1fr 1fr;gap:18px;width:100%}}
.card{{position:relative;overflow:hidden;border-radius:20px;color:#fff;padding:18px 20px;
 background:linear-gradient(135deg,var(--g1),var(--g2));box-shadow:0 10px 24px rgba(0,0,0,.22);
 height:185px;display:flex;flex-direction:column;justify-content:space-between}}
.card::after{{content:"";position:absolute;right:-40px;top:-50px;width:150px;height:150px;border-radius:50%;
 background:rgba(255,255,255,.13)}}
.chip{{width:42px;height:32px;border-radius:7px;background:linear-gradient(135deg,#f4d36b,#d3a02c)}}
.tag{{position:absolute;right:18px;top:16px;font-size:15px;font-weight:700;letter-spacing:1px;z-index:1}}
.num{{font-size:17px;letter-spacing:2px;opacity:.85}}
.lbl{{font-size:19px;font-weight:700;letter-spacing:.5px}}
.single{{display:flex;justify-content:center;width:100%}}
.single .card{{width:420px;height:256px;padding:26px 28px}}
.single .chip{{width:56px;height:42px}} .single .num{{font-size:23px}} .single .lbl{{font-size:25px}}
.single .tag{{font-size:19px;right:26px;top:24px}}
.plain{{background:#fffdf8;border:3px solid #1d2a3a;border-radius:18px;display:flex;flex-direction:column;
 align-items:center;justify-content:center;height:185px;font-weight:700;font-size:26px;text-align:center;gap:6px}}
.plain small{{font-size:21px;font-weight:600;color:#e0701a}}
.row{{display:flex;flex-wrap:nowrap;gap:12px;align-items:center;justify-content:center;width:100%}}
.box{{flex:1 1 0;min-width:0;background:#fffdf8;border:3px solid var(--c);color:var(--c);border-radius:18px;
 padding:16px 14px;text-align:center;font-weight:700;font-size:28px;line-height:1.3;
 box-shadow:0 6px 14px rgba(0,0,0,.08)}}
.box .ic{{font-size:36px;margin-bottom:4px}}
.row.n3 .box{{font-size:23px;padding:14px 6px}}
.row.n4 .box{{font-size:19px;padding:12px 4px}}
.sep{{flex:0 0 auto}}
.sep{{font-size:42px;font-weight:700;color:#3b5a8a}}
.pill{{background:#e3eaf5;border:2px solid #cdd8ea;color:#3b5a8a;border-radius:40px;padding:10px 26px;
 font-size:25px;font-weight:600;text-align:center}}
.stat{{width:100%;background:#fffdf8;border:3px solid var(--c);border-top:12px solid var(--c);
 border-radius:16px;padding:16px 20px 20px;text-align:center}}
.stat small{{display:block;font-size:21px;color:#6b7580;font-weight:600;margin-bottom:6px}}
.stat big{{display:block;font-size:54px;font-weight:700;color:var(--c);line-height:1.25}}
.note{{font-size:21px;font-style:italic;color:#6b7580;text-align:center;line-height:1.4}}
#sub{{position:absolute;left:0;right:0;top:1015px;height:118px;display:flex;align-items:center;
 justify-content:center;padding:0 46px;text-align:center;background:linear-gradient(90deg,#f6d6c4,#fbe7dc);
 font-style:italic;font-weight:600;font-size:32px;line-height:1.35;color:#c0471a}}
#brand{{position:absolute;left:50%;transform:translateX(-50%);top:1168px;background:#2b2f36;color:#fff;
 border-radius:30px;padding:12px 42px;font-weight:700;font-size:21px;letter-spacing:1.6px;white-space:nowrap}}
#bar{{position:absolute;left:40px;right:40px;top:1244px;height:4px;background:#c4c9cd;border-radius:2px}}
#bar i{{display:block;height:100%;width:0;background:#e0592a;border-radius:2px}}
</style></head><body>
<div id="stage"><h1 class="blk" style="--d:0s">{rich(scene.get("title",""))}</h1><div id="body">{"".join(body)}</div></div>
<div id="sub"></div><div id="brand">{html.escape(brand)}</div><div id="bar"><i></i></div>
<script>
(function(){{
  var D={data};
  var sub=document.getElementById('sub'),bar=document.querySelector('#bar i');
  window.setT=function(t){{
    document.getAnimations().forEach(function(a){{a.pause();a.currentTime=t*1000;}});
    var c=D.chunks.find(function(c){{return t>=c.t0&&t<c.t1;}});
    sub.textContent=c?c.text:'';
    bar.style.width=((D.start+t)/D.total*100)+'%';
  }};
}})();
</script></body></html>"""


def card_html(it, delay, small):
    col = it.get("color", "blue")
    return (f'<div class="card k-{col} blk" style="{delay}"><div class="chip"></div>'
            f'<div class="tag">{html.escape(it.get("tag",""))}</div>'
            f'<div class="num">•••• •••• •••• 1234</div>'
            f'<div class="lbl">{html.escape(it.get("label",""))}</div></div>')


# ----------------------------------------------------------------- voice
async def tts(text, path, voice, rate):
    import edge_tts
    last = None
    for _ in range(3):
        try:
            await edge_tts.Communicate(text, voice, rate=rate).save(str(path))
            return
        except Exception as e:  # network hiccup -> retry
            last = e
            await asyncio.sleep(2)
    raise RuntimeError(f"edge-tts failed: {last}")


def make_scene_audio(i, scene, topic, tmp, silent):
    """Returns (scene_duration, wav_path, voice_seconds)."""
    lead, tail = 0.3, 0.7
    text = scene["narration"]
    if silent:
        voice_s = max(2.5, len(text) / 14)
        dur = lead + voice_s + tail
        wav = tmp / f"a{i}.wav"
        run(["ffmpeg", "-y", "-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo", "-t", f"{dur:.3f}", str(wav)])
        return dur, wav, voice_s
    mp3 = tmp / f"a{i}.mp3"
    if topic.get("engine", "edge") == "gtts":      # Google Nepali voice
        from gtts import gTTS
        gTTS(text=text, lang=topic.get("gtts_lang", "ne")).save(str(mp3))
    else:                                          # Edge voice (default)
        asyncio.run(tts(text, mp3, topic.get("voice", "hi-IN-SwaraNeural"), topic.get("rate", "+0%")))
    voice_s = probe_duration(mp3)
    dur = lead + voice_s + tail
    wav = tmp / f"a{i}.wav"
    run(["ffmpeg", "-y", "-i", str(mp3), "-af", f"adelay={int(lead*1000)}|{int(lead*1000)},apad=whole_dur={dur:.3f}",
         "-t", f"{dur:.3f}", "-ar", "44100", "-ac", "2", str(wav)])
    return dur, wav, voice_s


# ----------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("topic")
    ap.add_argument("--out", default="out")
    ap.add_argument("--fps", type=int, default=15)
    ap.add_argument("--silent", action="store_true", help="skip voice (layout test only)")
    a = ap.parse_args()

    topic = json.loads(Path(a.topic).read_text(encoding="utf-8"))
    slug = re.sub(r"[^a-zA-Z0-9]+", "-", Path(a.topic).stem).strip("-") or "video"
    out_dir = Path(a.out); out_dir.mkdir(parents=True, exist_ok=True)
    tmp = Path("tmp_build"); shutil.rmtree(tmp, ignore_errors=True)
    (tmp / "frames").mkdir(parents=True)

    scenes = topic["scenes"]
    print(f"[1/3] Voice for {len(scenes)} scenes ...")
    info = []
    for i, sc in enumerate(scenes):
        dur, wav, voice_s = make_scene_audio(i, sc, topic, tmp, a.silent)
        info.append((dur, wav, voice_s))
        print(f"   scene {i+1}: {dur:.1f}s")
    total = sum(x[0] for x in info)

    # one voice track
    lst = tmp / "list.txt"
    lst.write_text("".join(f"file '{x[1].name}'\n" for x in info))
    run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", str(tmp / "voice.wav")])

    print(f"[2/3] Rendering frames ({total:.0f}s @ {a.fps}fps) ...")
    from playwright.sync_api import sync_playwright
    web_fonts = can_reach("fonts.googleapis.com")
    n = 0
    start = 0.0
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": W, "height": H})
        for i, sc in enumerate(scenes):
            dur, _, voice_s = info[i]
            words = chunk_text(sc["narration"])
            weights = [max(len(w), 1) for w in words]
            t = 0.3
            chunks = []
            for w, wt in zip(words, weights):
                span = voice_s * wt / sum(weights)
                chunks.append({"t0": round(t, 3), "t1": round(t + span, 3), "text": w})
                t += span
            page.set_content(build_scene_html(sc, topic, dur, chunks, start, total, web_fonts),
                             wait_until="load")
            page.evaluate("document.fonts.ready")
            frames = int(round(dur * a.fps))
            for f in range(frames):
                page.evaluate(f"setT({f / a.fps})")
                page.screenshot(path=str(tmp / "frames" / f"{n:06d}.jpg"), type="jpeg", quality=92)
                n += 1
            start += dur
        browser.close()

    print("[3/3] Encoding mp4 ...")
    out = out_dir / f"{slug}.mp4"
    run(["ffmpeg", "-y", "-framerate", str(a.fps), "-i", str(tmp / "frames" / "%06d.jpg"),
         "-i", str(tmp / "voice.wav"), "-c:v", "libx264", "-preset", "medium", "-crf", "20",
         "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-shortest",
         "-movflags", "+faststart", str(out)])

    meta = topic.get("youtube", {"title": topic.get("title", slug), "description": "", "tags": []})
    (out_dir / f"{slug}.meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    shutil.rmtree(tmp, ignore_errors=True)
    print("DONE ->", out)


if __name__ == "__main__":
    main()
