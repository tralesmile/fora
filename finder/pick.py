"""Decides which products are worth a place on the shelf."""
import math
import re

# product types that bring safety, legal or trust problems, and big brands that are mostly fakes at these prices
NO = re.compile(r"\b(" + "|".join("""
adult sex sexy erotic vibrat\\w* lingerie knife knives dagger sword taser stun airsoft pistol gun rifle ammo lockpick\\w* spy hidden bug jammer
vape vaping cigarette\\w* tobacco hookah bong grinder cbd thc cannabis alcohol medicine medical pill pills supplement\\w* slimming weight\\s?loss detox whitening cure therapy therapeutic
massag\\w* tens hearing blood glucose thermometer oximeter lens lenses contact laser casino poker bet betting
baby infant newborn toddler toy toys kid kids child children pacifier helmet car\\s?seat seat\\s?belt airbag carseat
heater heating\\s?pad kettle charger power\\s?bank powerbank plug socket extension\\s?cord hoverboard firework\\w* lighter torch\\s?lighter
dyson nike adidas gucci prada chanel dior louis lv rolex lego disney marvel pokemon hello\\s?kitty stanley jbl bose sony philips braun oral-b
replica counterfeit 1:1 mirror\\s?quality""".split()) + r")\b", re.I)
# phone brands are fine as "for iPhone", not as the product's own name
DEVICE = re.compile(r"\b(apple|iphone|ipad|airpods|macbook|samsung|galaxy|xiaomi|redmi|huawei)\b", re.I)
STOP = set("for with and the of to in a new hot sale pcs pc set portable mini high quality home kitchen usb rechargeable electric digital".split())


def words(title):
    return {w for w in re.findall(r"[a-z]{3,}", title.lower()) if w not in STOP}


def same_thing(a, b):
    x, y = words(a), words(b)
    return bool(x and y) and len(x & y) / min(len(x), len(y)) >= 0.6


def reason_not(p, cfg):
    """Why a product can't go on the shelf, or None."""
    low, high = cfg["price"]
    if NO.search(p["title"]) or NO.search(p["shop_category"]):
        return "blocked type or brand"
    if DEVICE.search(re.split(r"\b(?:for|fits|compatible)\b", p["title"], maxsplit=1, flags=re.I)[0]):
        return "blocked type or brand"
    if not low <= p["price"] <= high:
        return "price"
    if p["rating"] < cfg["min_rating"]:
        return "rating"
    if p["orders"] < cfg["min_orders"]:
        return "orders"
    if not p["link"].startswith("https://") or not p["image"].startswith("https://"):
        return "no link or picture"
    return None


def score(p):
    """Buyers decide: ratings and sales. Our commission plays no part."""
    return round((p["rating"] - 90) * 4 + math.log10(max(p["orders"], 1)) * 14 + p["countries"] * 2, 2)


def choose(found, known, cfg, n):
    """found: {category: {id: product with prices by country}}. Best n, a category at a time, no doubles."""
    ids, titles = {k["id"] for k in known}, [k.get("title", "") for k in known]
    lists = {}
    for cat, items in found.items():
        ok = []
        for p in items.values():
            p["countries"] = len(p["prices"])
            if p["id"] in ids or p["countries"] < cfg["min_countries"] or reason_not(p, cfg):
                continue
            ok.append(dict(p, category=cat, score=score(p)))
        lists[cat] = sorted(ok, key=lambda p: -p["score"])
    out = []
    while len(out) < n and any(lists.values()):
        for cat in lists:
            while lists[cat]:
                p = lists[cat].pop(0)
                if p["id"] in ids or any(same_thing(p["title"], t) for t in titles):
                    continue
                out.append(p)
                ids.add(p["id"])
                titles.append(p["title"])
                break
            if len(out) >= n:
                break
    return out
