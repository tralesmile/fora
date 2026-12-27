import datetime, json, re, tempfile, unittest
from html.parser import HTMLParser
from pathlib import Path
import build
from finder import tell

ROOT = Path(__file__).parent.parent
FINDS = json.loads((ROOT / "data" / "finds.json").read_text(encoding="utf-8"))
CFG = json.loads((ROOT / "config.json").read_text(encoding="utf-8"))
DAY = datetime.date(2027, 1, 10)


class Page(HTMLParser):
    VOID = {"meta", "link", "img", "input", "br", "path"}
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


def site(finds=FINDS, day=DAY, **cfg): return build.Site(dict(CFG, **cfg), finds, day)


class Site(unittest.TestCase):
    def test_every_page(self):
        for s in (site(amazon_tag=""), site(amazon_tag="ludofinds-20")):
            pages = s.all()
            for path, html in {**pages, "/404": s.missing()}.items():
                p = Page(html)
                self.assertEqual(p.bad, [], path); self.assertEqual(p.h1, 1, path); self.assertEqual(len(p.ids), len(set(p.ids)), path)
                self.assertNotRegex(html, r"\bNone\b"); self.assertNotIn("style=", html)
                for a in p.links:
                    if a["href"].startswith("/"): self.assertIn(a["href"].split("#")[0], pages, path)
                    if "amazon.com/" in a["href"]: self.assertEqual(a["rel"], "sponsored nofollow noopener")

    def test_amazon_rules(self):
        on, off = "".join(site(amazon_tag="ludofinds-20").all().values()), "".join(site(amazon_tag="").all().values())
        self.assertIn("?tag=ludofinds-20", on); self.assertIn(build.AMAZON, on); self.assertNotIn(build.AMAZON, off); self.assertNotIn("?tag=", off)
        for html in (on, off): self.assertNotRegex(html, r"\$\d|media-amazon|ssl-images")          # no copied prices or Amazon photos
        for html in site(amazon_tag="ludofinds-20").all().values(): self.assertIn(build.AMAZON, html)
        for bad in ("x", "x-20&a=b", '"-20', "abc-21"): self.assertEqual(build.tag({"amazon_tag": bad}), "")

    def test_finds_are_complete(self):
        self.assertEqual(len({f["slug"] for f in FINDS}), len(FINDS)); self.assertEqual(len({f["asin"] for f in FINDS}), len(FINDS))
        for f in FINDS:
            n = f["slug"]
            self.assertRegex(n, r"^[a-z0-9-]+$"); self.assertRegex(f["asin"], r"^[A-Z0-9]{10}$", n); self.assertIn(f["kind"], build.KINDS); self.assertIn(f["color"], build.COLORS); self.assertIn(f["price"], build.PRICE)
            self.assertTrue(f["who"] and set(f["who"]) <= set(build.WHO), n); self.assertTrue(f["sources"] and all(u.startswith("https://") for u in f["sources"]), n)
            for k in ("name", "line", "what", "why", "catch", "good", "skip"): self.assertGreater(len(f[k]), 5, n + k)
            self.assertTrue(f["facts"][0].startswith("Exact product: "), n); datetime.date.fromisoformat(f["added"])
            self.assertTrue((ROOT / "site" / "img" / f"{n}.webp").exists(), n); self.assertTrue((ROOT / "site" / "img" / "og" / f"{n}.jpg").exists(), n)

    def test_hostile_find(self):
        f = dict(FINDS[0], asin='B0"><script>', name='<script>x</script>"', line="</script><img src=x>")
        html = "".join(site([f]).all().values())
        for bad in ("<script>x", "<img src=x>", "amazon.com/dp"): self.assertNotIn(bad, html)

    def test_find_of_the_day(self):
        n = len(FINDS); days = [DAY + datetime.timedelta(i) for i in range(n)]
        self.assertEqual(len({site(day=d).star["slug"] for d in days}), n)                       # everyone gets a turn
        late = dict(FINDS[0], slug="later", added="2027-02-01")
        self.assertNotIn("/f/later/", site(FINDS + [late]).all())                                # waits for its day
        self.assertEqual(site(FINDS + [late], datetime.date(2027, 2, 1)).star["slug"], "later")  # and opens as find of the day

    def test_hidden(self):
        self.assertNotIn(f"/f/{FINDS[0]['slug']}/", site(hide=[FINDS[0]["slug"]]).all())

    def test_notification(self):
        t, x, u = tell.daily(site(amazon_tag=""), FINDS, DAY)
        self.assertIn(site().star["name"], t); self.assertIn("No Amazon ID", x); self.assertIn("Ask for more", x); self.assertTrue(u.startswith("https://"))
        self.assertNotIn("No Amazon ID", tell.daily(site(amazon_tag="ludo-20"), FINDS, DAY)[1])

    def test_write(self):
        with tempfile.TemporaryDirectory() as d:
            build.write(site(), Path(d) / "dist")
            for f in ("index.html", "404.html", "about/index.html", "sitemap.xml", "robots.txt", "_headers", "feed.json", "site.css", "img/share.jpg", "fonts/archivo.woff2"): self.assertTrue((Path(d) / "dist" / f).exists(), f)
            feed = json.loads((Path(d) / "dist" / "feed.json").read_text()); self.assertEqual(sum(x["today"] for x in feed), 1)
            css = (Path(d) / "dist" / "site.css").read_text(); self.assertEqual(set(re.findall(r"\.(\w+)\{--c", css)), build.COLORS)


if __name__ == "__main__":
    unittest.main()
