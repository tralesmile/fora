import json, re, shutil, subprocess, tempfile, unittest
from html.parser import HTMLParser
from pathlib import Path
import build
from finder.price import door

ROOT = Path(__file__).parent.parent
TAX = json.loads((ROOT / "data" / "tax.json").read_text())


class Page(HTMLParser):
    VOID = {"meta", "link", "img", "input", "br", "rect", "circle", "path"}
    def __init__(self, html):
        super().__init__(); self.stack, self.links, self.ids, self.h1, self.bad = [], [], [], 0, []
        self.feed(html); self.bad += self.stack
    def handle_startendtag(self, t, a): pass
    def handle_starttag(self, t, a):
        a = dict(a)
        if t not in self.VOID: self.stack.append(t)
        if t == "a": self.links.append(a)
        if t == "img" and "alt" not in a: self.bad.append("img without alt")
        if a.get("id"): self.ids.append(a["id"])
        self.h1 += t == "h1"
    def handle_endtag(self, t):
        if t in self.VOID: return
        if not self.stack or self.stack.pop() != t: self.bad.append("</" + t)


def real(n=1, **x):
    p = json.loads((ROOT / "data" / "picks.json").read_text())[0]
    p.pop("pick"); p.update(proof={"percent": 96.5, "count": 4200, "kind": "orders"}, id=str(n), slug=f"p{n}", image="https://ae01.alicdn.com/kf/a.jpg", link="https://s.click.aliexpress.com/e/_a"); p.update(x)
    return p


class Site(unittest.TestCase):
    def pages(self, products):
        cfg = json.loads((ROOT / "config.json").read_text())
        return build.Site(cfg, products, TAX).all()

    def test_every_page(self):
        for products in (json.loads((ROOT / "data" / "picks.json").read_text()), [real(i) for i in range(1, 9)]):
            pages = self.pages(products)
            for path, html in pages.items():
                p = Page(html)
                self.assertEqual(p.bad, [], path); self.assertEqual(p.h1, 1, path); self.assertEqual(len(p.ids), len(set(p.ids)), path)
                self.assertIn('lang="sr-Latn"><head>' if path.startswith("/sr/") else 'lang="en"><head>', html)
                self.assertNotRegex(html.split('id="site-data"')[0], r"\bNone\b|\{[a-z_]+\}"); self.assertNotRegex(html, r"[\u0400-\u04ff]")
                for a in p.links:
                    h = a["href"]
                    if h.startswith("/"): self.assertIn(h.split("#")[0], pages, path)
                    if "aliexpress.com/" in h: self.assertEqual(a["rel"], "sponsored nofollow noopener")

    def test_picks_stay_out_of_google_and_have_no_shop_button(self):
        html = self.pages(json.loads((ROOT / "data" / "picks.json").read_text()))["/p/kitchen-scale/"]
        self.assertIn("noindex", html); self.assertNotIn('class="btn"', html)
        html = self.pages([real()])["/p/p1/"]
        self.assertNotIn("noindex", html); self.assertIn('class="btn"', html); self.assertIn("we earn a commission", html)

    def test_hostile_product_data(self):
        p = real(link="https://aliexpress.com.evil.example/x", image="javascript:alert(1)"); p["en"] = dict(p["en"], name='<script>x</script>"', line="</script><img src=x>")
        html = "".join(self.pages([p]).values())
        for bad in ("evil.example", "javascript:", "<script>x", "<img src=x>"): self.assertNotIn(bad, html)

    def test_not_delivered_to_first_country(self):
        html = self.pages([real(prices={"MK": 9.0})])
        self.assertIn("Not delivered", html["/"]); self.assertIn("isn't delivered", html["/p/p1/"])

    def test_both_languages_have_the_same_texts(self):
        self.assertEqual(set(build.T["en"]), set(build.T["sr"]))

    def test_every_search_has_a_category_name(self):
        cfg = json.loads((ROOT / "config.json").read_text())
        self.assertEqual(set(cfg["searches"]), set(cfg["categories"]))
        self.assertTrue(all(len(v) == 2 for v in cfg["categories"].values()))

    def test_hidden_product(self):
        cfg = json.loads((ROOT / "config.json").read_text()); cfg["hide"] = ["p1"]
        self.assertNotIn("/p/p1/", build.Site(cfg, [real(1), real(2)], TAX).all())

    def test_picks_name_their_source_and_pictures_exist(self):
        for p in json.loads((ROOT / "data" / "picks.json").read_text()):
            self.assertTrue(p["proof"]["source"].startswith("https://")); self.assertGreaterEqual(p["proof"]["stars"], 4.6)
            self.assertTrue((ROOT / "site" / p["image"]).exists(), p["image"])
            self.assertEqual(len(p["en"]["facts"]), len(p["sr"]["facts"]))

    @unittest.skipUnless(shutil.which("node"), "node isn't here")
    def test_browser_and_python_agree_on_prices(self):
        src = re.search(r"  const cents.*?window\.siteDoor", (ROOT / "site" / "site.js").read_text(), re.S)[0].replace("window.siteDoor", "")
        cases = [(c, i * 0.37) for c in TAX["countries"] for i in range(0, 900)]
        js = src + f"const T={json.dumps(TAX['countries'])},C={json.dumps(cases)};console.log(JSON.stringify(C.map(([c,p])=>door(p,T[c]))))"
        got = json.loads(subprocess.run(["node", "-e", js], capture_output=True, text=True, check=True).stdout)
        for (c, p), g in zip(cases, got):
            w = door(p, TAX["countries"][c])
            for k in w:
                if w[k] is None: self.assertIsNone(g[k])
                else: self.assertAlmostEqual(g[k], w[k], delta=0.0101, msg=f"{c} {p} {k}")

    def test_write(self):
        with tempfile.TemporaryDirectory() as d:
            build.write(build.make_site(), Path(d) / "dist")
            for f in ("index.html", "sr/index.html", "404.html", "sitemap.xml", "robots.txt", "_headers", "feed.json", "site.css", "img/share.jpg", "img/hero.webp"):
                self.assertTrue((Path(d) / "dist" / f).exists(), f)


if __name__ == "__main__":
    unittest.main()
