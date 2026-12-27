import io, json, os, re, tempfile, unittest, urllib.parse
from pathlib import Path
from finder import daily, pick, tell, words
from finder.aliexpress import AliExpress, ShopError, sign, tidy
from finder.price import door

ROOT = Path(__file__).parent.parent
TAX = json.loads((ROOT / "data" / "tax.json").read_text())["countries"]
CFG = json.loads((ROOT / "config.json").read_text())
GOOD = {l: dict(name=n, line=a, why=a + " " + a, good=a, skip=a, hook=a, facts=[n, a]) for l, n, a in
        (("en", "Bag clip", "It keeps an open bag shut."), ("sr", "Štipaljka za kese", "Drži otvorenu kesu čvrsto zatvorenom."))}
YES = json.dumps({"ok": True, **GOOD})


def raw(i, title="Bag sealer clip", price="6.90", **x):
    return dict({"product_id": i, "product_title": title, "target_sale_price": price, "target_sale_price_currency": "EUR", "evaluate_rate": "96.5%", "lastest_volume": 4200,
                 "commission_rate": "7.0%", "product_main_image_url": "https://ae01.alicdn.com/kf/a.jpg", "promotion_link": f"https://s.click.aliexpress.com/e/_{i}", "first_level_category_name": "Home"}, **x)


def answer(method, items):
    return {method.replace(".", "_") + "_response": {"resp_result": {"resp_code": 200, "resp_msg": "ok", "result": {"products": {"product": items}}}}}


class Price(unittest.TestCase):
    def test_known_sums(self):
        self.assertEqual(door(20, TAX["RS"])["total"], 26.22)            # 20 + 20% + 260 RSD
        self.assertEqual(door(50, TAX["RS"])["duty"], 0)
        self.assertEqual(door(100, TAX["RS"]), {"vat": 22.0, "duty": 10.0, "fee": 2.22, "total": 134.22})
        self.assertEqual(door(20, TAX["MK"])["total"], 23.6)
        self.assertIsNone(door(91, TAX["MK"])["total"])
        self.assertEqual(door(153, TAX["BA"])["total"], 153)
        self.assertIsNone(door(154, TAX["BA"])["total"])
        self.assertEqual(door(20, TAX["ME"])["total"], 24.2)


class Shop(unittest.TestCase):
    def shop(self, replies):
        self.sent = []
        def opener(req, timeout=0):
            self.sent.append(dict(urllib.parse.parse_qsl(req.data.decode())))
            r = replies.pop(0)
            if isinstance(r, Exception): raise r
            return io.BytesIO(json.dumps(r).encode())
        return AliExpress("k", "secret-value", "t", opener, lambda s: None)

    def test_signature(self):
        import hashlib, hmac
        self.assertEqual(sign({"b": "2", "a": "1"}, "s"), hmac.new(b"s", b"a1b2", hashlib.sha256).hexdigest().upper())

    def test_search(self):
        s = self.shop([answer("aliexpress.affiliate.product.query", [raw(1), raw(2, price="0"), raw(3, target_sale_price_currency="USD")])])
        self.assertEqual([p["id"] for p in s.search("x", "RS", 3, 60)], ["1"])
        q = self.sent[0]; got = q.pop("sign")
        self.assertEqual(got, sign(q, "secret-value"))
        self.assertEqual((q["min_sale_price"], q["max_sale_price"], q["ship_to_country"]), ("300", "6000", "RS"))
        self.assertNotIn("secret-value", str(self.sent))

    def test_errors(self):
        with self.assertRaises(ShopError): self.shop([{"error_response": {"code": "IncompleteSignature", "msg": "bad"}}]).search("x", "RS", 3, 60)
        self.assertEqual(len(self.shop([OSError("net"), answer("m", [raw(1)])]).search("x", "RS", 3, 60)), 1)
        self.assertEqual(self.shop([{"m_response": {"resp_result": {"resp_code": 405}}}]).search("x", "RS", 3, 60), [])


class Pick(unittest.TestCase):
    def p(self, i, title, **x):
        return dict(tidy(raw(i, title)), prices={"RS": 7, "MK": 7}, **x)

    def test_blocked(self):
        for t in ("Electric massage gun", "Baby bottle holder", "Folding knife", "iPhone 17 case", "Power bank 20000", "LEGO bricks storage", "Weight loss belt"):
            self.assertIsNotNone(pick.reason_not(self.p(1, t), CFG), t)
        for t in ("Magnetic car holder for iPhone Samsung", "Lint remover", "Drawer organizer", "Digital kitchen scale"):
            self.assertIsNone(pick.reason_not(self.p(1, t), CFG), t)

    def test_choose_mixes_and_drops_doubles(self):
        found = {"kitchen": {"1": self.p(1, "Vacuum bag sealer clip"), "2": self.p(2, "Bag sealer clip vacuum heat"), "3": self.p(3, "Silicone spatula holder")}, "home": {"4": self.p(4, "Window squeegee cleaner")}}
        out = pick.choose(found, [], CFG, 3)
        self.assertEqual({p["category"] for p in out[:2]}, {"kitchen", "home"})
        self.assertFalse({"1", "2"} <= {p["id"] for p in out})
        self.assertNotIn("4", [p["id"] for p in pick.choose(found, [{"id": "4", "title": ""}], CFG, 9)])


class Words(unittest.TestCase):
    def test_rules(self):
        self.assertEqual(words.problems(GOOD, "Bag clip"), [])
        for lang, key, text in (("sr", "line", "Ово је ћирилица"), ("en", "why", "It weighs 300 grams."), ("en", "line", "The best clip."), ("en", "line", "We tested it."), ("sr", "line", "Najbolja štipaljka."), ("en", "line", "<b>x</b>"), ("en", "name", "x" * 60), ("sr", "hook", "")):
            d = json.loads(json.dumps(GOOD)); d[lang][key] = text
            self.assertTrue(words.problems(d, "Bag clip"), text)

    def test_second_try(self):
        bad = json.loads(YES); bad["en"]["line"] = "The best."
        replies = [json.dumps(bad), "```json\n" + YES + "\n```"]
        self.assertEqual(words.write({"title": "Bag", "category": "home"}, [], lambda p, m: replies.pop(0)), GOOD)
        for wrong in ("{}", "[]", json.dumps(GOOD), "hello"):
            with self.assertRaises(words.NoText): words.write({"title": "Bag", "category": "home"}, [], lambda p, m: wrong)
        with self.assertRaises(words.NotForUs): words.write({"title": "Bag", "category": "home"}, [], lambda p, m: '{"ok": false}')


class FakeShop:
    ready = True
    def __init__(self): self.gone, self.down = set(), False
    def item(self, n, price="8.00"): return tidy(raw(n + 1, ["Bag sealer", "Window squeegee", "Lint roller", "Trunk organizer", "Cable clips", "Spice rack", "Hook rail", "Laptop riser"][n % 8] + f" model{chr(97 + n)}", price))
    def search(self, w, c, lo, hi):
        if self.down: raise ShopError("down")
        n = sum(map(ord, w)) % 8
        return [self.item(n)]
    def details(self, ids, c):
        if self.down: raise ShopError("down")
        return [dict(self.item(int(i) - 1, "7.00")) for i in ids if i not in self.gone]


class Daily(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory(); root = Path(self.dir.name); (root / "data").mkdir()
        (root / "config.json").write_text(json.dumps(CFG)); (root / "data" / "products.json").write_text("[]")
        self.old, daily.ROOT = daily.ROOT, root
    def tearDown(self): daily.ROOT = self.old; self.dir.cleanup()
    def items(self): return daily.load("products.json")

    def one(self, i): return next(x for x in self.items() if x["id"] == i)

    def test_whole_life_of_a_product(self):
        shop, ask = FakeShop(), lambda p, m: YES
        self.assertEqual(daily.run(shop, ask, "2026-12-28"), 0)
        items = self.items(); first = items[0]["id"]
        self.assertTrue(items and all(p["status"] == "live" for p in items))                   # online without anyone approving
        self.assertEqual(len({p["slug"] for p in items}), len(items))
        run = daily.load("last_run.json"); self.assertEqual(len(run["new"]), len(items))
        title, text, urgent = tell.daily(run, CFG); self.assertIn(f"{len(items)} new", title); self.assertFalse(urgent)
        daily.run(shop, ask, "2026-12-29")
        self.assertEqual((self.one(first)["prices"]["RS"], self.one(first)["history"][-1]), (7.0, {"date": "2026-12-29", "price": 7.0}))
        shop.down = True                                             # shop is down: nothing is lost, the owner is told
        self.assertEqual(daily.run(shop, ask, "2026-12-30"), 1)
        self.assertEqual(self.one(first)["status"], "live"); self.assertTrue(tell.daily(daily.load("last_run.json"), CFG)[2])
        shop.down = False; shop.gone = {first}
        for d in ("2026-12-31", "2027-01-01", "2027-01-02"): daily.run(shop, ask, d)
        self.assertEqual(self.one(first)["status"], "gone"); self.assertIn("sold out", tell.daily(daily.load("last_run.json"), CFG)[0])

    def test_ai_refuses(self):
        asked = []
        def ask(p, m): asked.append(p); return '{"ok": false}'
        daily.run(FakeShop(), ask, "2026-12-28"); n = len(asked)
        self.assertTrue(n and all(p["status"] == "refused" for p in self.items()))
        daily.run(FakeShop(), ask, "2026-12-29"); self.assertEqual(len(asked), n)              # never asked about the same product twice

    def test_ai_down(self):
        self.assertEqual(daily.run(FakeShop(), lambda p, m: "?", "2026-12-28"), 1); self.assertEqual(self.items(), [])

    def test_no_keys(self):
        s = FakeShop(); s.ready = False
        self.assertEqual(daily.run(s), 0)


class Tell(unittest.TestCase):
    RUN = {"live": 9, "new": [], "gone": [], "failed": False, "log": []}
    def test_quiet_days(self):
        import datetime
        self.assertIsNone(tell.daily(self.RUN, CFG, datetime.date(2026, 12, 29)))
        self.assertIn("9 products", tell.daily(self.RUN, CFG, datetime.date(2026, 12, 28))[1])

    def test_send(self):
        sent = []
        class R:
            def __enter__(self): return self
            def __exit__(self, *a): pass
        os.environ["NTFY_TOPIC"] = "topic-for-test"
        try:
            self.assertTrue(tell.send("Č", "x", "https://a.example", opener=lambda r, timeout: sent.append(json.loads(r.data)) or R()))
            def broken(r, timeout): raise OSError("down")
            self.assertFalse(tell.send("a", "b", "c", opener=broken))
        finally: del os.environ["NTFY_TOPIC"]
        self.assertEqual((sent[0]["topic"], sent[0]["title"]), ("topic-for-test", "Č")); self.assertFalse(tell.send("a", "b", "c"))


if __name__ == "__main__":
    unittest.main()
