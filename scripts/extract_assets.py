"""Original video bata app screenshot / icon crop garne (workflow ma aafai chalchha).
Usage: python scripts/extract_assets.py source.mp4"""
import glob
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
A = ROOT / "assets"
A.mkdir(exist_ok=True)
_c = [sys.argv[1]] if len(sys.argv) > 1 and Path(sys.argv[1]).exists() else sorted(glob.glob(str(ROOT / "*.mp4")))
if not _c:
    sys.exit("ERROR: repo ko root ma .mp4 video chhaina. Add file > Upload files garnus")
SRC = _c[0]

# (second, crop box x0,y0,x1,y1 on the 720x1280 frame, output name)
CROPS = [
    (1, (150, 440, 570, 880), "bank.png"),
    (54, (160, 490, 560, 880), "app_icon.png"),
    (58, (120, 500, 322, 702), "phonepe.png"),
    (58, (394, 494, 606, 706), "gpay.png"),
    (60, (120, 742, 322, 944), "upi3.png"),
    (60, (392, 732, 608, 948), "upi4.png"),
    (62, (120, 385, 600, 985), "voice_phone.png"),
    (66, (210, 385, 510, 990), "analytics_phone.png"),
    (86, (40, 362, 680, 985), "instagram_profile.png"),
    (90, (205, 370, 510, 970), "playstore_phone.png"),
    (93, (40, 362, 680, 985), "instagram_profile_dm.png"),
]
frames = {}
for t, box, name in CROPS:
    if t not in frames:
        f = A / f"_f{t}.png"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(t), "-i", SRC, "-frames:v", "1", str(f)], check=True)
        frames[t] = Image.open(f).convert("RGB")
    frames[t].crop(box).save(A / name)
for f in A.glob("_f*.png"):
    f.unlink()

# channel logo (replace assets/avatar.png with your own square logo if you want)
if not (A / "avatar.png").exists():
    S = 512
    im = Image.new("RGB", (S, S))
    px = im.load()
    for y in range(S):
        for x in range(S):
            t = (x + y) / (2 * S)
            px[x, y] = (int(20 + 90 * t), int(60 + 120 * (1 - t)), int(200 - 30 * t))
    m = Image.new("L", (S, S), 0)
    ImageDraw.Draw(m).ellipse((0, 0, S - 1, S - 1), fill=255)
    try:
        font = ImageFont.truetype(str(ROOT / "fonts" / "Poppins-Bold.ttf"), 230)
    except OSError:
        font = ImageFont.load_default(230)
    ImageDraw.Draw(im).text((S / 2, S / 2), "BI", font=font, fill="white", anchor="mm")
    out = Image.new("RGB", (S, S), (5, 8, 30))
    out.paste(im, mask=m)
    out.save(A / "avatar.png")
print("assets ready:", sorted(p.name for p in A.glob("*.png")))
