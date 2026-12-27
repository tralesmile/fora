"""Builds the website into dist/.

  python build.py                the real site from data/finds.json
  python build.py --preview X    the site in folder X, for looking at it without a server
"""
import argparse
import datetime
import json
import re
import shutil
from html import escape
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).parent
COLORS = {"tomato", "sun", "sky", "grass", "pink", "grape"}
KINDS = {"wtf": ("WTF find", "WTF finds"), "clever": ("Clever find", "clever finds"), "gift": ("Gift find", "gift finds")}
WHO = {"dad": "my dad", "coworker": "a coworker", "foodie": "a foodie", "host": "a party host", "prankster": "a prankster", "homebody": "a homebody"}
PRICE = {1: ("$", "Costs about as much as lunch"), 2: ("$$", "A normal gift"), 3: ("$$$", "A bit of a splurge")}
TITLE = "Crazy finds you can actually buy"
DESC = "Strange, clever and giftable things from Amazon, each with an honest note on the catch. Pick a mood, a person and a budget."
AMAZON = "As an Amazon Associate I earn from qualifying purchases."          # the exact sentence Amazon asks for
MARK = ('<svg viewBox="0 0 28 28" aria-hidden="true"><path d="M1 1h12v12H1zM15 15h12v12H15zM1 15h12v12H1z"/><path d="M16.6 -1.2l11.4 3.7-3.7 11.4-11.4-3.7z" transform="translate(1.6 1.6)"/></svg>')
ROOT_LINKS = (("/#finds", "All finds"), ("/about/", "How we pick"))


def tag(cfg):
    t = (cfg.get("amazon_tag") or "").strip()
    return t if re.fullmatch(r"[a-z0-9][a-z0-9-]{1,60}-20", t) else ""


def shop_link(find, cfg):
    if not re.fullmatch(r"[A-Z0-9]{10}", find.get("asin") or ""):
        return ""
    return f"https://www.amazon.com/dp/{find['asin']}" + (f"?tag={tag(cfg)}" if tag(cfg) else "")


def live(finds, cfg, today):
    """Finds whose day has come, newest first. A find with a later date waits in the queue."""
    return sorted((f for f in finds if f["added"] <= today.isoformat() and f["slug"] not in cfg["hide"]), key=lambda f: f["added"], reverse=True)


def find_of_the_day(finds, today):
    """Something added today wins. Otherwise a new one every day, and none returns before all have had a turn."""
    fresh = [f for f in finds if f["added"] == today.isoformat()]
    pool = fresh or finds
    return pool[0] if fresh else pool[today.toordinal() % len(pool)]


class Site:
    def __init__(self, cfg, finds, today):
        self.cfg, self.today = cfg, today
        self.finds = live(finds, cfg, today)
        self.base = cfg["url"].rstrip("/")
        self.star = find_of_the_day(self.finds, today)

    # ── pieces ──
    def picture(self, f, eager=False, alt=True):
        return f'<img src="/img/{f["slug"]}.webp" alt="{escape(f["name"]) + ", illustration" if alt else ""}" width="900" height="900" {"fetchpriority=high" if eager else "loading=lazy"}>'

    def button(self, f):
        link = shop_link(f, self.cfg)
        if not link:
            return ""
        note = "Ad link. If you buy, we may earn a commission. You pay the same." if tag(self.cfg) else "Opens Amazon, where you'll see today's price."
        return f'<a class="btn" href="{escape(link)}" target="_blank" rel="sponsored nofollow noopener">See it on Amazon</a><small>{note}</small>'

    def quilt(self):
        """All finds with a few double-width ones, so the last row is full with 4, 3 and 2 columns."""
        order = [f for f in self.finds if f is not self.star] + [self.star]
        n = len(order)
        wide = -n % 12 if -n % 12 <= n // 2 else -n % 4
        spots = {round(i * n / wide) for i in range(wide)} if wide else set()
        return "".join(self.tile(f, i in spots) for i, f in enumerate(order))

    def tile(self, f, wide=False):
        return (f'<article class="tile {"wide " if wide else ""}{f["color"]}" data-kind="{f["kind"]}" data-who="{" ".join(f["who"])}" data-price="{f["price"]}"><h3><a href="/f/{f["slug"]}/">{escape(f["name"])}</a></h3><p>{escape(f["line"])}</p>'
                f'{self.picture(f, alt=False)}<div class="meta"><span>{KINDS[f["kind"]][0]}</span><span title="{PRICE[f["price"]][1]}">{PRICE[f["price"]][0]}</span></div></article>')

    def page(self, path, title, desc, body, color, image="share.jpg", index=True):
        name = escape(self.cfg["name"])
        token = re.sub(r"[^a-zA-Z0-9]", "", self.cfg.get("analytics_token") or "")
        beacon = f'<script defer src="https://static.cloudflareinsights.com/beacon.min.js" data-cf-beacon=\'{{"token":"{token}"}}\'></script>' if token else ""
        nav = "".join(f'<a href="{h}">{t}</a>' for h, t in ROOT_LINKS)
        slugs = json.dumps([f["slug"] for f in self.finds])
        amazon = f"<p>{AMAZON}</p>" if tag(self.cfg) else ""
        return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{escape(title)} | {name}</title>
<meta name="description" content="{escape(desc)}">{"" if index else '<meta name="robots" content="noindex">'}<link rel="canonical" href="{self.base}{path}">
<meta property="og:site_name" content="{name}"><meta property="og:title" content="{escape(title)}"><meta property="og:description" content="{escape(desc)}"><meta property="og:type" content="website"><meta property="og:url" content="{self.base}{path}"><meta property="og:image" content="{self.base}/img/{image}"><meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="/icon.svg" type="image/svg+xml"><link rel="preload" href="/fonts/archivo.woff2" as="font" type="font/woff2" crossorigin><link rel="stylesheet" href="/site.css"></head><body>
<a class="skip" href="#main">Skip to content</a>
<header class="stage {color}"><div class="wrap"><a class="logo" href="/">{MARK}{name}</a><nav>{nav}<a class="random" href="/f/{self.finds[-1]["slug"]}/" data-random>Surprise me</a></nav></div></header>
{body}
<footer><div class="wrap"><a class="logo" href="/">{MARK}{name}</a><div>{amazon}<p>Pictures are our own illustrations, not photos of the products.</p></div><nav>{nav}<a href="/privacy/">Privacy</a></nav></div></footer>
<script type="application/json" id="finds-data">{slugs}</script><script src="/site.js" defer></script>{beacon}</body></html>"""

    # ── pages ──
    def home(self):
        s = self.star
        day = f"{self.today:%A, %B} {self.today.day}"
        opts = lambda first, items: f'<option value="">{first}</option>' + "".join(f'<option value="{k}">{t}</option>' for k, t in items)          # noqa: E731
        who = [(k, t) for k, t in WHO.items() if any(k in f["who"] for f in self.finds)]
        body = (f'<main id="main"><div class="stage {s["color"]}"><section class="wrap star"><div><h1>{TITLE}</h1><h2><a href="/f/{s["slug"]}/">{escape(s["name"])}</a></h2><p class="line">{escape(s["line"])}</p>'
                f'<div class="act"><a class="btn" href="/f/{s["slug"]}/">Read the honest version</a></div><p class="day">Find of the day for {day}</p></div><a class="big" href="/f/{s["slug"]}/" tabindex="-1" aria-hidden="true">{self.picture(s, True, False)}</a></section></div>'
                f'<section id="finds"><form class="wrap ask" aria-label="Filter the finds"><p>Show me <select name="kind" aria-label="Kind of find">{opts("everything", ((k, v[1]) for k, v in KINDS.items()))}</select> for <select name="who" aria-label="Who it is for">{opts("anyone", who)}</select> at <select name="price" aria-label="Price level">{opts("any price", ((k, v[0]) for k, v in PRICE.items()))}</select></p>'
                f'<output>{len(self.finds)} finds</output></form><div class="quilt">{self.quilt()}</div>'
                f'<div class="wrap none" hidden><p>Nothing that specific yet.</p><button class="btn" type="button" data-reset>Show everything</button></div></section></main>')
        return self.page("/", TITLE, DESC, body, s["color"])

    def find(self, f):
        i = self.finds.index(f)
        same = [q for q in self.finds if q is not f and q["kind"] == f["kind"]]
        rest = [q for q in self.finds if q is not f and q not in same]
        more, used = [], {f["color"]}
        for q in same[i % max(1, len(same)):] + same[:i % max(1, len(same))] + rest:                      # four different colours side by side
            if q["color"] not in used and len(more) < 4:
                more.append(q)
                used.add(q["color"])
        src = ", ".join(f'<a href="{escape(u)}" rel="nofollow noopener" target="_blank">{escape(urlparse(u).hostname.removeprefix("www."))}</a>' for u in f["sources"])
        body = (f'<main id="main"><div class="stage {f["color"]}"><section class="wrap star one"><div><h1>{escape(f["name"])}</h1><p class="line">{escape(f["line"])}</p><div class="act">{self.button(f)}</div></div><div class="big">{self.picture(f, True)}</div></section></div>'
                f'<section class="wrap story"><div class="read"><p class="what">{escape(f["what"])}</p><h2>Why it made the cut</h2><p>{escape(f["why"])}</p><h2>The catch</h2><p>{escape(f["catch"])}</p></div>'
                f'<div class="side"><dl><dt>Get it if</dt><dd>{escape(f["good"])}</dd><dt>Skip it if</dt><dd>{escape(f["skip"])}</dd><dt>Price level</dt><dd>{PRICE[f["price"]][0]} {PRICE[f["price"]][1]}</dd></dl><ul>{"".join(f"<li>{escape(x)}</li>" for x in f["facts"])}</ul>'
                f'<button class="line-btn" type="button" data-share="{escape(f["name"])}">Send it to someone</button><p class="src">We haven\'t tested this one ourselves. Facts from {src}.</p></div></section>'
                f'<section class="next"><h2 class="wrap">Keep scrolling, you were going to anyway</h2><div class="quilt four">{"".join(self.tile(q) for q in more)}</div></section></main>')
        return self.page(f'/f/{f["slug"]}/', f["name"], f'{f["line"]} {f["what"]}', body, f["color"], f'og/{f["slug"]}.jpg')

    def text(self, path, title, color, parts):
        body = f'<main id="main"><div class="stage {color}"><section class="wrap plain"><h1>{title}</h1></section></div><section class="wrap words">' + "".join((f"<h2>{h}</h2>" if h else "") + f"<p>{b}</p>" for h, b in parts) + "</section></main>"
        return self.page(path, title, re.sub("<[^>]+>", "", parts[0][1])[:150], body, color)

    def about(self):
        mail = escape(self.cfg.get("contact") or "")
        parts = [("", f"{escape(self.cfg['name'])} collects things that make you say “who made this?” and then “wait, I want one.” There are three kinds: WTF finds to send to a friend, clever finds that fix a small problem, and gift finds people keep."),
                 ("How something gets on the site", "We go through gift guides, maker pages and buyer complaints. A find has to be easy to explain in one sentence, sold on Amazon, and either funny, useful or both."),
                 ("What we don't do", "We don't test every product, and we say so on the page. That's why each find has a part called “The catch”, with the reasons not to buy it."),
                 ("Prices", "We show price levels, not exact prices, because prices on Amazon change all day. $ is about the cost of lunch, $$ is a normal gift and $$$ is a splurge."),
                 ("How this site earns money", (f"{AMAZON} " if tag(self.cfg) else "") + "Links to Amazon can be ad links. If you buy through one, Amazon may pay us a small commission, and you pay the same price. Brands don't pay to be here."),
                 ("Who sells the products", "Amazon and the sellers on it. Orders, shipping and returns are between you and them.")]
        if mail:
            parts.append(("Say hello", f'<a href="mailto:{mail}">{mail}</a>'))
        return self.text("/about/", "How we pick", "sky", parts)

    def privacy(self):
        return self.text("/privacy/", "Privacy", "grass", [
            ("", "We don't ask for your name, email or payment details, and this site sets no cookies."),
            ("Visits", "We may count visits with Cloudflare Web Analytics, which works without cookies and doesn't follow you to other sites. Cloudflare also hosts the site, so it handles technical data such as your IP address."),
            ("When you open Amazon", "Amazon can set its own cookies there and may see that you came from us. Its own privacy rules apply on its site.")])

    def all(self):
        out = {"/": self.home(), "/about/": self.about(), "/privacy/": self.privacy()}
        out.update({f'/f/{f["slug"]}/': self.find(f) for f in self.finds})
        return out

    def missing(self):
        return self.page("/404", "Lost it", "That page isn't here.", '<main id="main"><div class="stage tomato"><section class="wrap plain"><h1>This one got away</h1><p class="line">The page moved, or the thing was too weird to last.</p><a class="btn" href="/">See all finds</a></section></div></main>', "tomato", index=False)


HEADERS = """/*
  X-Content-Type-Options: nosniff
  Referrer-Policy: strict-origin-when-cross-origin
  X-Frame-Options: DENY
  Content-Security-Policy: default-src 'none'; script-src 'self' https://static.cloudflareinsights.com; style-src 'self'; font-src 'self'; img-src 'self' data:; connect-src 'self' https://cloudflareinsights.com; base-uri 'none'; form-action 'none'; frame-ancestors 'none'
/fonts/*
  Cache-Control: public, max-age=31536000, immutable
/img/*
  Cache-Control: public, max-age=604800
"""


def write(site, dist):
    if dist.exists():
        shutil.rmtree(dist)
    pages = site.all()
    for path, html in pages.items():
        f = dist / path.strip("/") / "index.html"
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(html, encoding="utf-8")
    (dist / "404.html").write_text(site.missing(), encoding="utf-8")
    for name in ("site.css", "site.js"):
        shutil.copy(ROOT / "site" / name, dist / name)
    shutil.copytree(ROOT / "site" / "img", dist / "img")
    shutil.copytree(ROOT / "site" / "fonts", dist / "fonts")
    (dist / "icon.svg").write_text(MARK.replace("<svg ", '<svg xmlns="http://www.w3.org/2000/svg" ').replace("<path d=\"M16", '<path fill="#ff5a3c" d="M16'))
    (dist / "_headers").write_text(HEADERS)
    (dist / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {site.base}/sitemap.xml\n")
    (dist / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">' + "".join(f"<url><loc>{escape(site.base + p)}</loc></url>" for p in pages) + "</urlset>\n")
    # what Clip Studio can read to make videos. The pictures are ours, so they may be used outside the site
    feed = [{"id": f["slug"], "url": f"{site.base}/f/{f['slug']}/", "image": f"{site.base}/img/{f['slug']}.webp", "color": f["color"], "kind": f["kind"], "name": f["name"], "hook": f["line"], "what": f["what"], "catch": f["catch"], "today": f is site.star, "ad": True} for f in site.finds]
    (dist / "feed.json").write_text(json.dumps(feed, ensure_ascii=False, indent=1), encoding="utf-8")
    return pages


def preview(site, folder):
    """The whole site as one page plus its files; links swap the page. Works without a server."""
    folder = Path(folder)
    if folder.exists():
        shutil.rmtree(folder)
    folder.mkdir(parents=True)
    shutil.copytree(ROOT / "site" / "img", folder / "img")
    shutil.copytree(ROOT / "site" / "fonts", folder / "fonts")
    (folder / "site.css").write_text((ROOT / "site" / "site.css").read_text(encoding="utf-8").replace("url(/fonts/", "url(fonts/"), encoding="utf-8")
    pages = {}
    for path, html in site.all().items():
        body = re.search(r"<body>(.*)<script src=", html, re.S)[1].replace('src="/img/', 'src="img/')
        pages[path] = {"t": re.search(r"<title>(.*?)</title>", html)[1], "b": body}
    nav = """
(() => { const P = JSON.parse(document.getElementById("pages").textContent), box = document.getElementById("view");
  window.siteOpen = (path, hash) => { const p = P[path]; if (!p) return; const d = document.createElement("textarea"); d.innerHTML = p.t; document.title = d.value; box.innerHTML = p.b;
    const e = hash && document.getElementById(hash); if (e) e.scrollIntoView(); else scrollTo(0, 0); };
  document.addEventListener("click", e => { const a = e.target.closest("a[href]"); if (!a || e.defaultPrevented) return; const h = a.getAttribute("href"); if (h[0] === "#") { e.preventDefault(); document.getElementById(h.slice(1))?.scrollIntoView(); return; }
    if (h[0] !== "/") return; e.preventDefault(); const [path, hash] = h.split("#"); siteOpen(path, hash); }); })();"""
    js = (ROOT / "site" / "site.js").read_text(encoding="utf-8")
    about = f"Preview of {site.cfg['name']}, a site with strange, clever and giftable finds from Amazon. A find of the day, a sentence that filters by kind, person and price level, a surprise button and a page with the catch for every find. Bold color blocks with 3D pictures."
    (folder / "index.html").write_text(f'<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>{pages["/"]["t"]}</title><meta name="claude:search" content="{escape(about)}"><meta name="viewport" content="width=device-width,initial-scale=1"><link rel="stylesheet" href="site.css"></head><body><div id="view">{pages["/"]["b"]}</div>'
                                       f'<script type="application/json" id="pages">{json.dumps(pages, ensure_ascii=False).replace("<", chr(92) + "u003c")}</script><script>{js}{nav}</script></body></html>', encoding="utf-8")


def make_site(today=None):
    return Site(json.loads((ROOT / "config.json").read_text(encoding="utf-8")), json.loads((ROOT / "data" / "finds.json").read_text(encoding="utf-8")), today or datetime.datetime.now(datetime.timezone.utc).date())


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("--preview")
    a.add_argument("--day", help="build as if it were this day, for example 2027-01-05")
    a = a.parse_args()
    s = make_site(datetime.date.fromisoformat(a.day) if a.day else None)
    if a.preview:
        preview(s, a.preview)
        print("preview:", a.preview)
    else:
        print(len(write(s, ROOT / "dist")), "pages,", len(s.finds), "finds, today:", s.star["name"], "" if tag(s.cfg) else "(no Amazon ID yet)")
