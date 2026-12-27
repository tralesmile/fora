"""AliExpress affiliate API (official). Keys come from the environment, never from files."""
import hashlib
import hmac
import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request

URL = "https://api-sg.aliexpress.com/sync"


class ShopError(Exception):
    pass


def sign(params, secret):
    text = "".join(k + str(params[k]) for k in sorted(params))
    return hmac.new(secret.encode(), text.encode(), hashlib.sha256).hexdigest().upper()


def number(x):
    try:
        return float(str(x).replace("%", "").replace(",", "").strip())
    except ValueError:
        return 0.0


def tidy(p):
    """The few fields we use, with one name each."""
    return {"id": str(p.get("product_id") or ""), "title": str(p.get("product_title") or "")[:300], "price": number(p.get("target_sale_price")),
            "currency": p.get("target_sale_price_currency") or "", "rating": number(p.get("evaluate_rate")), "orders": int(number(p.get("lastest_volume"))),
            "commission": number(p.get("commission_rate")), "image": p.get("product_main_image_url") or "", "link": p.get("promotion_link") or "",
            "shop_category": str(p.get("first_level_category_name") or "")}


class AliExpress:
    def __init__(self, key=None, secret=None, tracking=None, opener=urllib.request.urlopen, sleep=time.sleep):
        self.key, self.secret = key or os.environ.get("ALI_APP_KEY", ""), secret or os.environ.get("ALI_APP_SECRET", "")
        self.tracking = tracking or os.environ.get("ALI_TRACKING_ID", "")
        self.open, self.sleep = opener, sleep

    @property
    def ready(self):
        return bool(self.key and self.secret and self.tracking)

    def call(self, method, **args):
        last = ""
        for attempt in range(3):
            q = {k: v for k, v in args.items() if v not in (None, "")}
            q.update(app_key=self.key, method=method, sign_method="sha256", timestamp=str(int(time.time() * 1000)), tracking_id=self.tracking)
            q["sign"] = sign(q, self.secret)
            req = urllib.request.Request(URL, urllib.parse.urlencode(q).encode(), {"Content-Type": "application/x-www-form-urlencoded;charset=utf-8"})
            try:
                with self.open(req, timeout=30) as r:
                    data = json.loads(r.read().decode("utf-8"))
            except (urllib.error.URLError, TimeoutError, ValueError, OSError) as e:
                last = type(e).__name__                            # the message could repeat the request, so only the kind
                self.sleep(3 * (attempt + 1))
                continue
            err = data.get("error_response") or ({"code": data["code"], "msg": data.get("message")} if data.get("code") not in (None, "0", 0) else None)
            if err:
                last = f"{err.get('code')}: {str(err.get('msg'))[:120]}"
                if "limit" in last.lower():
                    self.sleep(10 * (attempt + 1))
                    continue
                raise ShopError(last)
            result = next((v for k, v in data.items() if k.endswith("_response")), {}).get("resp_result") or {}
            code = str(result.get("resp_code", ""))
            if code == "405":                                       # nothing found
                return []
            if code != "200":
                raise ShopError(f"{code}: {str(result.get('resp_msg'))[:120]}")
            found = ((result.get("result") or {}).get("products") or {}).get("product") or []
            return [t for t in map(tidy, found) if t["id"] and t["price"] > 0 and t["currency"] == "EUR"]
        raise ShopError(last or "no answer")

    def search(self, words, country, low, high):
        # min/max prices are given in cents
        return self.call("aliexpress.affiliate.product.query", keywords=words, ship_to_country=country, target_currency="EUR", target_language="EN", sort="LAST_VOLUME_DESC",
                         min_sale_price=str(int(low * 100)), max_sale_price=str(int(high * 100)), page_no="1", page_size="50")

    def details(self, ids, country):
        out = []
        for i in range(0, len(ids), 20):
            out += self.call("aliexpress.affiliate.productdetail.get", product_ids=",".join(ids[i:i + 20]), country=country, target_currency="EUR", target_language="EN")
        return out
