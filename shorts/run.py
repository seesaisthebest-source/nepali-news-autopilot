"""Pipeline: pick next script from queue/ -> voice -> video -> thumbnail -> scheduled YouTube upload.

  python -m shorts.run --no-upload                 # local test (video + thumbnail only)
  python -m shorts.run --slot auto                 # next 3 PM / 9 PM slot (config.json)
  python -m shorts.run --file queue/001-x.json --preview   # quick low-res preview
"""
import argparse
import json
import shutil
from pathlib import Path

from . import render, thumbnail, upload, voice

ROOT = Path(__file__).resolve().parent.parent


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--file")
    ap.add_argument("--slot", default="auto")
    ap.add_argument("--no-upload", action="store_true")
    ap.add_argument("--no-voice", action="store_true", help="skip TTS (estimated caption timing)")
    ap.add_argument("--preview", action="store_true", help="720p / 15fps quick render")
    ap.add_argument("--out", default=str(ROOT / "out"))
    a = ap.parse_args()

    cfg = json.loads((ROOT / "config.json").read_text(encoding="utf-8"))
    if a.file:
        qf = Path(a.file)
    else:
        files = sorted((ROOT / "queue").glob("*.json"))
        if not files:
            print("queue/ khali chha - naya script halnus.")
            return
        qf = files[0]
    script = voice.load_script(qf)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    work = out / f"work-{qf.stem}"
    print(f"[run] {qf.name}")

    tl = voice.build_timeline(script, cfg, work, use_voice=not a.no_voice)
    print(f"[run] duration {tl['total']:.1f}s, {len(tl['scenes'])} scenes")
    video = out / f"{qf.stem}.mp4"
    render.render_video(tl, cfg, video, work, fps=15 if a.preview else None, scale=1 if a.preview else None)
    thumb = out / f"{qf.stem}.jpg"
    thumbnail.make_thumbnail(script, cfg, thumb, work)
    print(f"[run] video: {video}\n[run] thumbnail: {thumb}")

    if a.no_upload:
        return
    when = upload.next_slot(cfg, a.slot)
    print(f"[run] publish time: {when.isoformat()}")
    upload.upload(video, thumb, script["meta"], cfg, when)
    done = ROOT / "queue" / "done"
    done.mkdir(exist_ok=True)
    if qf.parent == ROOT / "queue":
        shutil.move(str(qf), str(done / qf.name))
    shutil.rmtree(work, ignore_errors=True)


if __name__ == "__main__":
    main()
