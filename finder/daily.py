"""The daily job: fresh prices, sold-out products off the site, new finds online. Nobody has to approve anything.

  python -m finder.daily
"""
import datetime
import json
import re
import sys
import unicodedata
from pathlib import Path

from .aliexpress import AliExpress, ShopError
from .pick import choose
from .words import NotForUs, NoText, write

ROOT = Path(__file__).parent.parent
MISSES = 3          # days a product may be missing before it leaves the shelf


def load(name, default=None):
    f = ROOT / "data" / name
    return json.loads(f.read_text(encoding="utf-8")) if f.exists() else default


def save(name, data):
    f = ROOT / "data" / name
    t = f.with_suffix(".tmp")
    t.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    t.replace(f)


def slug(name, taken):
    s = unicodedata.normalize("NFD", name.lower().replace("đ", "dj"))
    s = re.sub(r"[^a-z0-9]+", "-", "".join(c for c in s if not unicodedata.combining(c))).strip("-")[:60].strip("-") or "gadget"
    out, n = s, 2
    while out in taken:
        out, n = f"{s}-{n}", n + 1
    return out


def refresh(products, shop, cfg, today, log, gone):
    """New prices per country. If the shop answers badly for a country, that country keeps yesterday's prices."""
    live = [p for p in products if p["status"] == "live"]
    if not live:
        return
    seen, answered = {}, []
    for c in cfg["countries"]:
        try:
            got = {d["id"]: d for d in shop.details([p["id"] for p in live], c)}
        except ShopError as e:
            log.append(f"prices for {c}: {e}")
            continue
        if len(got) < len(live) * 0.5 and len(live) > 5:             # more likely their problem than half a shelf sold out
            log.append(f"prices for {c}: only {len(got)} of {len(live)} answered, kept yesterday's")
            continue
        answered.append(c)
        for i, d in got.items():
            seen.setdefault(i, {})[c] = d
    if not answered:
        return
    for p in live:
        now = seen.get(p["id"], {})
        kept = {c: v for c, v in p["prices"].items() if c not in answered}
        fresh = {c: d["price"] for c, d in now.items()}
        if not fresh and not kept:
            p["missing"] = p.get("missing", 0) + 1
            if p["missing"] >= MISSES:
                p["status"] = "gone"
                gone.append(p["en"]["name"])
            continue
        p["missing"] = 0
        p["prices"] = {**kept, **fresh}
        for d in now.values():
            p["link"] = d["link"] or p["link"]
        main = cfg["countries"][0]
        price = p["prices"].get(main) or next(iter(p["prices"].values()))
        p["history"] = [h for h in p.get("history", []) if h["date"] != today][-364:] + [{"date": today, "price": price}]


def search(shop, cfg, log):
    found, errors, calls = {}, 0, 0
    for cat, phrases in cfg["searches"].items():
        box = found.setdefault(cat, {})
        for words in phrases:
            for c in cfg["countries"]:
                calls += 1
                try:
                    hits = shop.search(words, c, *cfg["price"])
                except ShopError as e:
                    errors += 1
                    log.append(f"search '{words}' for {c}: {e}")
                    if errors >= 5 and errors == calls:              # keys or service broken: stop early
                        raise
                    continue
                for h in hits:
                    p = box.setdefault(h["id"], dict(h, prices={}))
                    p["prices"][c] = h["price"]
    return found


def run(shop, ask=None, today=None):
    cfg = json.loads((ROOT / "config.json").read_text(encoding="utf-8"))
    today = today or datetime.date.today().isoformat()
    products, log, gone, failed = load("products.json", []), [], [], False
    if not shop.ready:
        print("The AliExpress keys aren't set yet, so there is nothing to look up. The site shows the researched picks.")
        save("last_run.json", {"date": today, "live": 0, "new": [], "gone": [], "failed": False, "waiting_for_keys": True, "log": []})
        return 0
    refresh(products, shop, cfg, today, log, gone)
    live = sum(p["status"] == "live" for p in products)
    room = min(cfg["publish_per_day"] if products else cfg["publish_first_day"], cfg["max_live"] - live)
    new = []
    if room > 0:
        try:
            picked = choose(search(shop, cfg, log), products, cfg, room * 2)       # twice as many, because the AI refuses some
        except ShopError as e:
            picked, failed = [], True
            log.append(f"no new products today: {e}")
        errors = 0
        for p in picked:
            if len(new) >= room or errors >= 3:
                break
            base = {"id": p["id"], "category": p["category"], "title": p["title"], "added": today}
            try:
                text = write(p, cfg["gemini_models"], **({"ask": ask} if ask else {}))
            except NotForUs:
                products.append({**base, "slug": "refused-" + p["id"], "status": "refused"})    # remembered, so it isn't asked again
                continue
            except NoText as e:
                errors += 1
                log.append(f"no text for '{p['title'][:50]}': {e}")
                continue
            item = {**base, "slug": slug(text["en"]["name"], {x["slug"] for x in products}), "image": p["image"], "link": p["link"], "store": "AliExpress", "status": "live", "prices": p["prices"],
                    "history": [], "proof": {"percent": p["rating"], "count": p["orders"], "kind": "orders"}, "commission": p["commission"], **text}
            products.append(item)
            new.append(item)
        failed = failed or (errors >= 3 and not new)
    save("products.json", products)
    live = sum(p["status"] == "live" for p in products)
    save("last_run.json", {"date": today, "live": live, "new": [{"name": p["en"]["name"], "slug": p["slug"], "price": min(p["prices"].values())} for p in new], "gone": gone, "failed": failed, "log": log[-40:]})
    print(f"live {live}, new {len(new)}, gone {len(gone)}")
    for x in log:
        print("-", x)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(run(AliExpress()))
