"""Share pictures (1200x630) for every find and the home page. Needs Playwright with Chrome.  python tools/pictures/share.py"""
import html
import json
import re
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[2]
finds = json.loads((ROOT / "data" / "finds.json").read_text(encoding="utf-8"))
colors = dict(re.findall(r"\.(\w+)\{--c:(#\w+)\}", (ROOT / "site" / "site.css").read_text()))
out = ROOT / "site" / "img" / "og"
out.mkdir(exist_ok=True)
base = (ROOT / "site").as_uri()
HEAD = f'<style>@font-face{{font-family:A;src:url({base}/fonts/archivo.woff2);font-weight:100 900;font-stretch:62% 125%}}*{{margin:0;box-sizing:border-box}}body{{width:1200px;height:630px;font:800 86px/.98 A;font-stretch:125%;letter-spacing:-.05em;color:#17110d;overflow:hidden}}b{{font-size:30px;letter-spacing:-.03em}}</style>'

with sync_playwright() as pw:
    g = pw.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"]).new_page(viewport={"width": 1200, "height": 630})
    tmp = out / "_.html"

    def shot(body, path):
        tmp.write_text(HEAD + body, encoding="utf-8")
        g.goto(tmp.as_uri())
        g.evaluate("document.fonts.ready")
        g.wait_for_timeout(80)
        g.screenshot(path=str(path), type="jpeg", quality=82)

    for f in finds:
        size = 86 if max(map(len, f["name"].split())) < 10 and len(f["name"]) < 24 else 68
        shot(f'<div style="background:{colors[f["color"]]};height:630px;display:grid;grid-template-columns:600px 1fr;align-items:center;padding:48px"><div style="align-self:stretch;display:flex;flex-direction:column;justify-content:space-between"><div style="font-size:{size}px;padding-top:20px">{html.escape(f["name"])}</div><b>Ludo Finds</b></div><img src="{base}/img/{f["slug"]}.webp" style="width:560px"></div>', out / f'{f["slug"]}.jpg')
    six = [next(f for f in finds if f["slug"] == s) for s in ("giant-gummy-bear", "yodeling-pickle", "tortilla-blanket", "dance-button", "umbrella-hat", "baguette-slippers")]
    tiles = "".join(f'<div style="background:{colors[f["color"]]}"><img src="{base}/img/{f["slug"]}.webp" style="width:200px;height:200px;object-fit:contain;display:block;margin:5px auto"></div>' for f in six)
    shot(f'<div style="display:grid;grid-template-columns:580px 1fr;height:630px"><div style="padding:52px;display:flex;flex-direction:column;justify-content:space-between;font-size:82px"><div>Crazy finds you can actually buy</div><b>Ludo Finds</b></div><div style="display:grid;grid-template-columns:1fr 1fr;grid-template-rows:repeat(3,210px)">{tiles}</div></div>', ROOT / "site" / "img" / "share.jpg")
    tmp.unlink()
print(len(finds) + 1, "share pictures")
