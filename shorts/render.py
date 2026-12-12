"""Timeline -> MP4. HTML/CSS animation engine (Chromium) -> frames -> ffmpeg with the mixed audio."""
import json
import subprocess
from pathlib import Path

from . import audio

WEB = Path(__file__).parent / "web" / "player.html"


def render_video(timeline, cfg, out_path, workdir, fps=None, scale=None, start=0.0, end=None, mute=False):
    from playwright.sync_api import sync_playwright

    v = cfg["video"]
    fps = fps or v["fps"]
    scale = scale or v["scale"]
    out_path = Path(out_path)
    workdir = Path(workdir)
    workdir.mkdir(parents=True, exist_ok=True)
    total = timeline["total"]
    end = min(end or total, total)

    with sync_playwright() as p:
        browser = p.chromium.launch(args=["--font-render-hinting=none", "--disable-lcd-text"])
        ctx = browser.new_context(viewport={"width": v["width"], "height": v["height"]}, device_scale_factor=scale)
        page = ctx.new_page()
        page.on("console", lambda m: print("[page]", m.text) if m.type in ("error", "warning") else None)
        page.on("pageerror", lambda e: print("[page-error]", e))
        page.goto(WEB.resolve().as_uri())
        page.evaluate("cfg => init(cfg)", {k: timeline[k] for k in ("total", "scenes", "brand")})
        page.evaluate("finish()")

        sfx = page.evaluate("getSfx()")
        wav = workdir / "mix.wav"
        audio.mix(timeline, sfx, wav, cfg["music"]["volume"], cfg["music"]["bpm"])

        cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "image2pipe", "-framerate", str(fps), "-c:v", "mjpeg", "-i", "-",
               "-ss", str(start), "-i", str(wav), "-t", str(end - start),
               "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", "-r", str(fps),
               "-c:a", "aac", "-b:a", "192k", "-af", "loudnorm=I=-14:TP=-1.5:LRA=11",
               "-movflags", "+faststart", str(out_path)]
        ff = subprocess.Popen(cmd, stdin=subprocess.PIPE)
        n0, n1 = int(start * fps), int(end * fps)
        for i in range(n0, n1):
            page.evaluate("t => seek(t)", i / fps)
            ff.stdin.write(page.screenshot(type="jpeg", quality=94))
            if (i - n0) % (fps * 10) == 0:
                print(f"[render] {i / fps:5.1f}s / {end:.1f}s", flush=True)
        ff.stdin.close()
        ff.wait()
        browser.close()
    return out_path


def snapshot(timeline, cfg, times, out_dir, scale=1):
    """Save PNG stills at the given times (for quick visual checks)."""
    from playwright.sync_api import sync_playwright

    v = cfg["video"]
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        b = p.chromium.launch()
        page = b.new_context(viewport={"width": v["width"], "height": v["height"]}, device_scale_factor=scale).new_page()
        page.on("pageerror", lambda e: print("[page-error]", e))
        page.goto(WEB.resolve().as_uri())
        page.evaluate("cfg => init(cfg)", {k: timeline[k] for k in ("total", "scenes", "brand")})
        page.evaluate("finish()")
        for t in times:
            page.evaluate("t => seek(t)", t)
            page.screenshot(path=str(out_dir / f"t{t:06.2f}.png"))
        b.close()
