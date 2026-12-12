"""YouTube thumbnail (1280x720 JPEG < 2 MB) rendered from HTML, same look as the video."""
from pathlib import Path

HTML = """<!doctype html><html><head><meta charset="utf-8"><style>
*{box-sizing:border-box;margin:0;padding:0}
body{width:1280px;height:720px;overflow:hidden;font-family:Poppins,Mukta,'Noto Sans Devanagari',FreeSans,sans-serif;color:#fff;
background:radial-gradient(900px 700px at 8% 0%,rgba(20,60,170,.85),transparent 62%),radial-gradient(800px 800px at 100% 60%,rgba(110,40,220,.7),transparent 62%),radial-gradient(700px 400px at 0% 100%,rgba(0,120,160,.45),transparent 65%),#040617}
.brand{position:absolute;left:44px;top:36px;display:flex;align-items:center;gap:12px;padding:8px 26px 8px 10px;border-radius:50px;border:2px solid rgba(90,130,255,.5);background:rgba(12,22,64,.7);font-weight:800;font-size:28px}
.brand img{width:52px;height:52px;border-radius:50%}.brand b{color:#22d3ee}
.txt{position:absolute;left:50px;top:140px;width:720px}
.top{font-weight:800;font-size:74px;line-height:1.2;text-shadow:0 4px 20px rgba(0,0,0,.6)}
.hot{font-family:Poppins;font-weight:800;font-size:210px;line-height:1.05;letter-spacing:2px;background:linear-gradient(180deg,#fde047,#f97316);-webkit-background-clip:text;background-clip:text;color:transparent;filter:drop-shadow(0 6px 0 #7c2d12) drop-shadow(0 0 28px rgba(249,115,22,.55))}
.sub{display:inline-block;margin-top:14px;padding:10px 34px;border-radius:50px;border:3px solid #22d3ee;background:rgba(34,211,238,.14);color:#67e8f9;font-weight:800;font-size:52px}
.art{position:absolute;right:30px;top:90px;width:520px;height:520px;display:flex;align-items:center;justify-content:center}
.art .ring{position:absolute;width:520px;height:520px;border-radius:50%;border:3px solid rgba(80,140,255,.4);box-shadow:0 0 80px rgba(80,140,255,.35)}
.art img{width:500px;-webkit-mask-image:radial-gradient(closest-side,#000 82%,transparent 100%);mix-blend-mode:lighten}
.warn{position:absolute;right:0;top:10px}
</style></head><body>
<div class="brand"><img src="AVATAR"><span>NAME <b>NAME2</b></span></div>
<div class="txt"><div class="top">TOP</div><div class="hot">HOT</div><div class="sub">SUB</div></div>
<div class="art"><div class="ring"></div><img src="ICON"><div class="warn"><svg viewBox="0 0 100 100" width="170" height="170"><path d="M50 10 L92 84 Q95 91 87 91 L13 91 Q5 91 8 84 Z" fill="#ef4444" stroke="#ef4444" stroke-width="9" stroke-linejoin="round"/><rect x="46" y="36" width="8" height="28" rx="4" fill="#fff"/><circle cx="50" cy="75" r="5" fill="#fff"/></svg></div></div>
</body></html>"""

ICONS = {"bank": "bank.png", "app_icon": "app_icon.png"}


def make_thumbnail(script, cfg, out_path, tmp_dir):
    from playwright.sync_api import sync_playwright

    th = script["thumbnail"]
    root = Path(__file__).resolve().parent.parent
    html = (HTML.replace("AVATAR", (root / "assets" / cfg["brand"]["avatar"]).as_uri())
            .replace("ICON", (root / "assets" / ICONS.get(th.get("icon", "bank"), "bank.png")).as_uri())
            .replace("NAME2", cfg["brand"]["name2"]).replace("NAME", cfg["brand"]["name"])
            .replace("TOP", th["top"]).replace("HOT", th["hot"]).replace("SUB", th["sub"]))
    tmp = Path(tmp_dir)
    tmp.mkdir(parents=True, exist_ok=True)
    f = tmp / "thumb.html"
    f.write_text(html, encoding="utf-8")
    with sync_playwright() as p:
        b = p.chromium.launch()
        page = b.new_page(viewport={"width": 1280, "height": 720})
        page.goto(f.resolve().as_uri())
        page.evaluate("document.fonts.ready")
        page.wait_for_timeout(300)
        page.screenshot(path=str(out_path), type="jpeg", quality=90)
        b.close()
    return out_path
