"""Download Mukta (Devanagari) + Poppins into fonts/ (used by the renderer and the thumbnail)."""
import urllib.request
from pathlib import Path

BASE = "https://github.com/google/fonts/raw/main/ofl/"
FILES = {"mukta/Mukta-SemiBold.ttf": "Mukta-SemiBold.ttf", "mukta/Mukta-Bold.ttf": "Mukta-Bold.ttf",
         "mukta/Mukta-ExtraBold.ttf": "Mukta-ExtraBold.ttf", "poppins/Poppins-SemiBold.ttf": "Poppins-SemiBold.ttf",
         "poppins/Poppins-Bold.ttf": "Poppins-Bold.ttf", "poppins/Poppins-ExtraBold.ttf": "Poppins-ExtraBold.ttf"}
dest = Path(__file__).resolve().parent.parent / "fonts"
dest.mkdir(exist_ok=True)
for src, name in FILES.items():
    f = dest / name
    if f.exists():
        continue
    print("downloading", name)
    urllib.request.urlretrieve(BASE + src, f)
