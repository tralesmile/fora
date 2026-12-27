"""Builds the website into dist/.

  python build.py                the real site from data/products.json (our researched picks while it is empty)
  python build.py --preview X    the site in folder X, for looking at it without a server
"""
import argparse
import json
import re
import shutil
import sys
from html import escape
from pathlib import Path
from urllib.parse import urlparse

from finder.price import door

ROOT = Path(__file__).parent
LANGS = ("en", "sr")
HTML_LANG = {"en": "en", "sr": "sr-Latn"}
PATHS = {"home": {"en": "/", "sr": "/sr/"}, "customs": {"en": "/customs-calculator/", "sr": "/sr/kalkulator-carine/"},
         "about": {"en": "/about/", "sr": "/sr/o-nama/"}, "privacy": {"en": "/privacy/", "sr": "/sr/privatnost/"}}
CATS = {"kitchen": ("Kitchen", "Kuhinja"), "storage": ("Storage", "Odlaganje"), "cleaning": ("Cleaning", "Čišćenje"), "light": ("Lighting", "Rasveta")}

T = {
    "en": dict(
        title="Useful things for a good home", lead="Small home gadgets chosen by buyer ratings and sales. Every price includes VAT and customs for your country.",
        desc="Small home gadgets chosen by buyer ratings and sales, with the full price including VAT and customs for Serbia, North Macedonia, Bosnia and Montenegro.",
        nav_all="Products", nav_calc="Customs", nav_about="How it works", skip="Skip to content", sample="Opening soon. These 12 products are chosen from real ratings and sales. Pictures are illustrations, and prices are approximate until the shop links arrive.",
        deliver="Prices for", latest="All products", all="All", search="Search products", none="Nothing here matches that. Try a shorter word or choose All.",
        shop="Shop price", card="{p} in the shop", total="With VAT and customs", vat="VAT", duty="Customs duty", fee="Post handling", calc_h="What will your order really cost?",
        calc_p="Type a price from Temu, AliExpress or any other shop abroad. If the shop already charged VAT at checkout, you don't pay it again.", price="Price in euros",
        more="Rules for each country", estimate="Estimate without delivery cost. Rules checked on 27 December 2026.", plus="+ customs", no="Not delivered",
        how="How products get here", steps=[("Buyers decide", "Software goes through hundreds of listings every day. A product needs at least 94% positive ratings and 500 orders."),
            ("Risky things stay out", "It filters out copied brands, medical products, things for children and anything that plugs into the mains."), ("Prices are checked daily", "When a product sells out, it leaves the site."),
            ("The weak points too", "We haven't tested the products ourselves, so each page also says who shouldn't buy it.")],
        go="See it on {store}", ad="Ad link: if you buy, we earn a commission. You pay the same price.", ad_foot="Links to shops are ad links. If you buy through them we earn a commission, and you pay the same price.",
        soon="The shop link is coming soon.", good="Good if", skip_if="Skip it if", buyers="What buyers say", similar="More like this", back="All products", unavailable="This one isn't delivered to the chosen country at the moment.",
        lowest="Lowest price we've seen: {p} on {d}.", rules_h="VAT and customs on orders from abroad", country="Country", rule="What you pay", src="Source", privacy="Privacy",
        stars="{r} out of 5", percent="{r}% positive ratings", sold="{n} sold", orders="{n} orders", ratings="{n} ratings", seen="Source: {s}, 27 December 2026", drawn="Illustration, not a photo of the product.",
        about_t="How {name} works", missing="That page isn't here", missing_p="The product may have sold out.", to_home="See all products"),
    "sr": dict(
        title="Korisne stvari za dobar dom", lead="Male stvari za kuću, izabrane po ocenama i prodaji. U svaku cenu su uračunati PDV i carina za vašu zemlju.",
        desc="Male stvari za kuću izabrane po ocenama kupaca i prodaji, sa punom cenom uz PDV i carinu za Srbiju, Severnu Makedoniju, Bosnu i Crnu Goru.",
        nav_all="Proizvodi", nav_calc="Carina", nav_about="Kako radi", skip="Pređi na sadržaj", sample="Uskoro otvaramo. Ovih 12 proizvoda izabrano je po stvarnim ocenama i prodaji. Slike su ilustracije, a cene okvirne dok ne stignu linkovi prodavnice.",
        deliver="Cene za", latest="Svi proizvodi", all="Sve", search="Pretraži proizvode", none="Ništa ne odgovara pretrazi. Probajte kraću reč ili izaberite Sve.",
        shop="Cena u prodavnici", card="{p} u prodavnici", total="Sa PDV-om i carinom", vat="PDV", duty="Carina", fee="Obrada u pošti", calc_h="Koliko će vas porudžbina stvarno koštati?",
        calc_p="Upišite cenu sa sajta Temu, AliExpress ili iz bilo koje strane prodavnice. Ako je prodavnica već naplatila PDV pri kupovini, ne plaćate ga ponovo.", price="Cena u evrima",
        more="Pravila za svaku zemlju", estimate="Procena bez cene dostave. Pravila proverena 27. decembra 2026.", plus="+ carina", no="Ne dostavlja se",
        how="Kako proizvodi stižu ovde", steps=[("Odlučuju kupci", "Program svakog dana prolazi kroz stotine ponuda. Proizvod mora da ima bar 94% pozitivnih ocena i 500 porudžbina."),
            ("Rizično ne prolazi", "Program izbacuje kopije brendova, medicinske proizvode, stvari za decu i sve što ide u utičnicu."), ("Cene se proveravaju svaki dan", "Kada se proizvod rasproda, skida se sa sajta."),
            ("I ono što ne valja", "Proizvode nismo sami isprobali, pa na svakoj strani piše i ko ne treba da ih kupi.")],
        go="Pogledajte na sajtu {store}", ad="Reklamni link: ako kupite, dobijamo proviziju. Vi plaćate istu cenu.", ad_foot="Linkovi ka prodavnicama su reklamni. Ako kupite preko njih, dobijamo proviziju, a vi plaćate istu cenu.",
        soon="Link ka prodavnici stiže uskoro.", good="Dobro je ako", skip_if="Preskočite ako", buyers="Šta kažu kupci", similar="Slični proizvodi", back="Svi proizvodi", unavailable="Ovaj proizvod se trenutno ne dostavlja u izabranu zemlju.",
        lowest="Najniža cena koju smo videli: {p}, {d}", rules_h="PDV i carina na porudžbine iz inostranstva", country="Zemlja", rule="Šta plaćate", src="Izvor", privacy="Privatnost",
        stars="Ocena {r} od 5", percent="{r}% pozitivnih ocena", sold="prodato: {n}", orders="porudžbina: {n}", ratings="broj ocena: {n}", seen="Izvor: {s}, 27. decembar 2026.", drawn="Ilustracija, a ne fotografija proizvoda.",
        about_t="Kako radi {name}", missing="Ova strana ne postoji", missing_p="Proizvod je možda rasprodat.", to_home="Pogledajte sve proizvode"),
}
MARK = '<svg viewBox="0 0 27 27" aria-hidden="true"><rect width="27" height="27" rx="3" fill="#1d3f94"/><path d="M6 21V11.6L13.5 6 21 11.6V21h-5v-6h-5v6z" fill="#fff"/></svg>'


def load(name):
    return json.loads((ROOT / "data" / name).read_text(encoding="utf-8"))


def money(n, lang):
    return f"{n:.2f}".replace(".", ",") + " €" if lang == "sr" else f"€{n:.2f}"


def safe_link(url):
    """Only https links to the shop's own addresses ever reach a button."""
    u = urlparse(url or "")
    host = (u.hostname or "").lower()
    return url if u.scheme == "https" and (host == "aliexpress.com" or host.endswith(".aliexpress.com")) else ""


def safe_image(url):
    u = urlparse(url or "")
    host = (u.hostname or "").lower()
    return url if u.scheme == "https" and any(host.endswith(d) for d in (".alicdn.com", ".aliexpress-media.com")) else ""


class Site:
    def __init__(self, cfg, products, tax):
        self.cfg, self.tax = cfg, tax
        live = [p for p in products if p.get("status") == "live" and p.get("slug") not in cfg["hide"] and all(p.get(x) for x in ("en", "sr", "prices"))]
        self.sample = bool(live) and all(p.get("pick") for p in live)
        self.products = sorted(live, key=lambda p: p["added"], reverse=True)
        self.base = cfg["url"].rstrip("/")

    # ── pieces ──
    def picture(self, p, lang, eager=False):
        name = escape(p[lang]["name"])
        own = re.fullmatch(r"img/[a-z0-9-]+\.webp", p["image"])
        src = "/" + p["image"] if own else safe_image(p["image"])
        return f'<img src="{escape(src)}" alt="{name}" width="900" height="900"{"" if own else " referrerpolicy=no-referrer"} {"fetchpriority=high" if eager else "loading=lazy"}>' if src else ""

    def proof(self, p, lang, source=False):
        """The ratings and sales that got the product here."""
        q, t = p["proof"], T[lang]
        dec = lambda x: f"{x:g}".replace(".", ",") if lang == "sr" else f"{x:g}"       # noqa: E731
        n = f"{q['count']:,}".replace(",", "." if lang == "sr" else ",")
        first = t["stars"].format(r=dec(q["stars"])) if "stars" in q else t["percent"].format(r=dec(q["percent"]))
        text = f'{first}, {t[q["kind"]].format(n=n)}'
        if source and q.get("source"):
            host = urlparse(q["source"]).hostname
            text += f'<br><a href="{escape(q["source"])}" target="_blank" rel="nofollow noopener">{t["seen"].format(s=host)}</a>'
        return text

    def at_door(self, p, lang):
        """(text at the door, small shop price) for the country shown before the script runs."""
        c = self.tax["default"]
        if c not in p["prices"]:
            return T[lang]["no"], self.tax["countries"][c][lang]
        price = p["prices"][c]
        d = door(price, self.tax["countries"][c])
        return (money(d["total"], lang) if d["total"] is not None else money(price, lang) + " +"), T[lang]["card"].format(p=money(price, lang)) if d["total"] is not None else T[lang]["plus"]

    def prices_attr(self, p):
        return escape(json.dumps(p["prices"], separators=(",", ":")))

    def product_path(self, p, lang):
        return f"{'/sr' if lang == 'sr' else ''}/p/{p['slug']}/"

    def countries(self, lang, id_):
        return f'<select class="country" id="{id_}">' + "".join(f'<option value="{k}"{" selected" if k == self.tax["default"] else ""}>{c[lang]}</option>' for k, c in self.tax["countries"].items()) + "</select>"

    def card(self, p, lang, h="h3"):
        now, shop = self.at_door(p, lang)
        t = p[lang]
        return (f'<article class="card" data-cat="{p["category"]}" data-text="{escape(t["name"] + " " + t["line"])}" data-prices="{self.prices_attr(p)}">'
                f'<div class="pic">{self.picture(p, lang)}</div><div><{h}><a href="{self.product_path(p, lang)}">{escape(t["name"])}</a></{h}><p>{escape(t["line"])}</p></div>'
                f'<div class="cost"><b class="at">{now}</b><span class="shop">{shop}</span><span>{self.proof(p, lang)}</span></div></article>')

    def bill(self, lang, price):
        t, r = T[lang], self.tax["countries"][self.tax["default"]]
        d = door(price, r)
        rows = [("p", t["shop"], price), ("v", t["vat"], d["vat"]), ("d", t["duty"], d["duty"]), ("f", t["fee"], d["fee"])]
        return ('<dl>' + "".join(f'<div class="{c}"{"" if v else " hidden"}><dt>{n}</dt><dd>{money(v or 0, lang)}</dd><i style="--w:{min(100, (v or 0) / max(price, .01) * 100):.1f}%"></i></div>' for c, n, v in rows)
                + f'</dl><div class="sum"><span>{t["total"]}</span><span class="big" aria-live="polite">{money(d["total"], lang) if d["total"] is not None else money(price, lang) + " " + t["plus"]}</span></div>'
                f'<small><span class="rule">{r["note_" + lang]}</span> {t["estimate"]}</small>')

    def calculator(self, lang, h="h2", link=True):
        t = T[lang]
        more = f'<p><a href="{PATHS["customs"][lang]}">{t["more"]}</a></p>' if link else ""
        return (f'<section class="calc sec"><div class="wrap"><div class="left"><{h}>{t["calc_h"]}</{h}><p>{t["calc_p"]}</p><div class="ask"><label>{t["price"]}'
                f'<input type="number" id="calc-price" inputmode="decimal" min="0" max="3000" step="0.01" value="20"></label><label>{t["deliver"]}{self.countries(lang, "country-calc")}</label></div>{more}</div>'
                f'<div class="bill">{self.bill(lang, 20)}</div></div></section>')

    # ── page frame ──
    def page(self, lang, paths, title, desc, body, index=True):
        t, name = T[lang], self.cfg["name"]
        other = "sr" if lang == "en" else "en"
        links = "".join(f'<link rel="alternate" hreflang="{HTML_LANG[x]}" href="{self.base}{paths[x]}">' for x in LANGS) + f'<link rel="alternate" hreflang="x-default" href="{self.base}{paths["en"]}">'
        data = json.dumps({"tax": self.tax, "t": {k: t[k] for k in ("card", "plus", "no")}}, ensure_ascii=False).replace("<", "\\u003c")
        robots = "" if index and not self.sample else '<meta name="robots" content="noindex">'
        token = re.sub(r"[^a-zA-Z0-9]", "", self.cfg.get("analytics_token") or "")
        beacon = f'<script defer src="https://static.cloudflareinsights.com/beacon.min.js" data-cf-beacon=\'{{"token":"{token}"}}\'></script>' if token else ""
        lang_links = "".join(f'<a href="{paths[x]}" hreflang="{HTML_LANG[x]}" lang="{HTML_LANG[x]}"{" aria-current=true" if x == lang else ""}>{"English" if x == "en" else "Srpski"}</a>' for x in LANGS)
        nav = f'<a href="{PATHS["home"][lang]}#all">{t["nav_all"]}</a><a href="{PATHS["customs"][lang]}">{t["nav_calc"]}</a><a href="{PATHS["about"][lang]}">{t["nav_about"]}</a>'
        full = title if title.endswith(name) else f"{title} | {name}"
        return f"""<!DOCTYPE html>
<html lang="{HTML_LANG[lang]}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{escape(full)}</title>
<meta name="description" content="{escape(desc)}">{robots}<link rel="canonical" href="{self.base}{paths[lang]}">{links}
<meta property="og:title" content="{escape(title)}"><meta property="og:description" content="{escape(desc)}"><meta property="og:type" content="website"><meta property="og:url" content="{self.base}{paths[lang]}"><meta property="og:image" content="{self.base}/img/share.jpg"><meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="/icon.svg" type="image/svg+xml"><link rel="preload" href="/fonts/schibsted-grotesk-latin-wght-normal.woff2" as="font" type="font/woff2" crossorigin><link rel="stylesheet" href="/site.css"></head><body>
<a class="skiplink" href="#main">{t["skip"]}</a>{f'<div class="sample"><div class="wrap">{t["sample"]}</div></div>' if self.sample else ""}
<header class="top"><div class="wrap"><a class="logo" href="{PATHS["home"][lang]}">{MARK}{escape(name)}</a><nav>{nav}</nav><div class="lang">{lang_links}</div></div></header>
<main id="main">{body}</main>
<footer><div class="wrap"><div><span class="logo">{MARK}{escape(name)}</span><p>{t["ad_foot"]}</p></div><nav>{nav}<a href="{PATHS["privacy"][lang]}">{t["privacy"]}</a></nav></div></footer>
<script type="application/json" id="site-data">{data}</script><script src="/site.js" defer></script>{beacon}</body></html>"""

    # ── pages ──
    def home(self, lang):
        t = T[lang]
        cats = [c for c in CATS if any(p["category"] == c for p in self.products)]
        chips = f'<button type="button" data-cat="" aria-pressed="true">{t["all"]}</button>' + "".join(f'<button type="button" data-cat="{c}" aria-pressed="false">{CATS[c][LANGS.index(lang)]}</button>' for c in cats)
        steps = "".join(f"<div><dt>{a}</dt><dd>{b}</dd></div>" for a, b in T[lang]["steps"])
        body = (f'<section class="hero"><img src="/img/hero.webp" alt="" width="2000" height="1000" fetchpriority="high"><div class="wrap"><h1>{t["title"]}</h1><p>{t["lead"]}</p><div class="where"><label for="country-top">{t["deliver"]}</label>{self.countries(lang, "country-top")}</div></div></section>'
                f'<section class="sec wrap" id="all"><h2>{t["latest"]}</h2><div class="bar"><div class="chips">{chips}</div><input type="search" id="find" aria-label="{t["search"]}" placeholder="{t["search"]}"></div>'
                f'<div class="grid">{"".join(self.card(p, lang) for p in self.products)}</div><p class="none" role="status" hidden>{t["none"]}</p></section>'
                f'{self.calculator(lang)}<section class="sec wrap how"><h2>{t["how"]}</h2><dl>{steps}</dl></section>')
        return self.page(lang, PATHS["home"], t["title"], t["desc"], body)

    def product(self, p, lang):
        t, x = T[lang], p[lang]
        c = self.tax["default"]
        price = p["prices"].get(c, next(iter(p["prices"].values())))
        link = safe_link(p.get("link"))
        button = f'<a class="btn" href="{escape(link)}" target="_blank" rel="sponsored nofollow noopener">{t["go"].format(store=escape(p["store"]))}</a><p class="note">{t["ad"]}</p>' if link else f'<p class="note">{t["soon"]}</p>'
        low = min(p.get("history") or [], key=lambda h: h["price"], default=None)
        lowest = ""
        if low and len(p["history"]) >= 7:
            y, m, d = low["date"].split("-")
            lowest = f'<p class="note">{t["lowest"].format(p=money(low["price"], lang), d=f"{int(d)}.{int(m)}.{y}." if lang == "sr" else low["date"])}</p>'
        buyers = f'<div><h2>{t["buyers"]}</h2><p>{escape(x["buyers"])}</p></div>' if x.get("buyers") else ""
        drawn = f'<p class="note">{t["drawn"]}</p>' if p.get("pick") else ""
        same = [q for q in self.products if q is not p and q["category"] == p["category"]]
        more = (same + [q for q in self.products if q is not p and q not in same])[:4]
        body = (f'<div class="wrap"><p class="crumb"><a href="{PATHS["home"][lang]}#all">{t["back"]}</a></p><div class="prod"><div class="pic">{self.picture(p, lang, True)}</div><div class="info"><h1>{escape(x["name"])}</h1><p class="lead">{escape(x["line"])}</p><p class="proof">{self.proof(p, lang, True)}</p><p>{escape(x["why"])}</p>{button}<ul class="facts">{"".join(f"<li>{escape(z)}</li>" for z in x["facts"])}</ul>'
                f'<div class="bill" data-one="{self.prices_attr(p)}"><div class="to"><label for="country-one">{t["deliver"]}</label>{self.countries(lang, "country-one")}</div><div class="has"{"" if c in p["prices"] else " hidden"}>{self.bill(lang, price)}</div><p class="hasnt"{" hidden" if c in p["prices"] else ""}>{t["unavailable"]}</p></div>'
                f'{lowest}<div class="fit"><div><h2>{t["good"]}</h2><p>{escape(x["good"])}</p></div><div><h2>{t["skip_if"]}</h2><p>{escape(x["skip"])}</p></div>{buyers}</div>{drawn}</div></div>'
                f'<section class="sec" style="padding-top:0"><h2 style="margin-bottom:24px">{t["similar"]}</h2><div class="grid">{"".join(self.card(q, lang) for q in more)}</div></section></div>')
        return self.page(lang, {z: self.product_path(p, z) for z in LANGS}, x["name"], x["line"], body)

    def customs(self, lang):
        t = T[lang]
        rows = "".join(f'<tr><td><b>{r[lang]}</b></td><td>{r["note_" + lang]}</td><td><a href="{escape(r["source"])}" rel="noopener" target="_blank">{escape(urlparse(r["source"]).hostname.removeprefix("www."))}</a></td></tr>' for r in self.tax["countries"].values())
        body = (self.calculator(lang, "h1", False) + f'<section class="wrap rules"><h2>{t["rules_h"]}</h2><table><thead><tr><th>{t["country"]}</th><th>{t["rule"]}</th><th>{t["src"]}</th></tr></thead><tbody>{rows}</tbody></table><p class="note">{t["estimate"]}</p></section>')
        desc = {"en": "Type a shop price and see VAT, customs duty and the total for Serbia, North Macedonia, Bosnia and Herzegovina or Montenegro.",
                "sr": "Upišite cenu i vidite PDV, carinu i ukupan iznos za Srbiju, Severnu Makedoniju, Bosnu i Hercegovinu ili Crnu Goru."}[lang]
        title = {"en": "Customs calculator for Temu and AliExpress orders", "sr": "Kalkulator carine za Temu i AliExpress"}[lang]
        return self.page(lang, PATHS["customs"], title, desc, body)

    def text(self, lang, key, title, parts):
        body = f'<div class="wrap"><div class="text"><h1>{title}</h1>' + "".join(f"<h2>{h}</h2><p>{b}</p>" if h else f"<p>{b}</p>" for h, b in parts) + "</div></div>"
        return self.page(lang, PATHS[key], title, parts[0][1][:150], body)

    def about(self, lang):
        name, mail = escape(self.cfg["name"]), escape(self.cfg.get("contact") or "")
        en = [("", f"{name} is a small independent site that collects useful things for the home and shows what they cost once they arrive.")] + T["en"]["steps"] + [
            ("How we earn money", "Links to shops are ad links. When you buy through one, the shop pays us a commission. The price for you stays the same. Shops don't pay us to put a product here."),
            ("Who sells the product", "The shop does. Your order, delivery, returns and warranty are between you and the shop."),
            ("How the full price is worked out", "We take the shop price and add VAT, customs duty and post handling by the rules of your country. It is an estimate, and delivery cost isn't included.")]
        sr = [("", f"{name} je mali nezavisni sajt koji skuplja korisne stvari i pokazuje koliko koštaju kada stignu.")] + T["sr"]["steps"] + [
            ("Kako zarađujemo", "Linkovi ka prodavnicama su reklamni. Kada kupite preko njih, prodavnica nam plaća proviziju. Cena je za vas ista. Prodavnice nam ne plaćaju da stavimo proizvod ovde."),
            ("Ko prodaje proizvod", "Prodavnica. Porudžbina, dostava, povraćaj i garancija su između vas i prodavnice."),
            ("Kako računamo punu cenu", "Na cenu iz prodavnice dodajemo PDV, carinu i obradu u pošti po pravilima vaše zemlje. To je procena, a cena dostave nije uključena.")]
        if mail:
            en.append(("Contact", f'<a href="mailto:{mail}">{mail}</a>'))
            sr.append(("Kontakt", f'<a href="mailto:{mail}">{mail}</a>'))
        return self.text(lang, "about", T[lang]["about_t"].format(name=escape(self.cfg["name"])), en if lang == "en" else sr)

    def privacy(self, lang):
        en = [("", "We don't ask for your name, email or payment details, and the site sets no cookies."), ("What stays on your device", "The delivery country you choose is saved in your browser so you don't have to choose it again."),
              ("Visits", "We may count visits with Cloudflare Web Analytics, which works without cookies and doesn't follow you across sites. Cloudflare hosts this site and handles technical data such as your IP address to deliver it."),
              ("Product photos", "Photos load from the shop's servers, so the shop's image service sees your IP address."), ("When you open a shop", "The shop may set its own cookies, so it knows you came from us. Its privacy rules apply there.")]
        sr = [("", "Ne tražimo ime, email ni podatke o plaćanju, a sajt ne postavlja kolačiće."), ("Šta ostaje na vašem uređaju", "Zemlja dostave koju izaberete čuva se u vašem pregledaču da je ne birate ponovo."),
              ("Posete", "Posete možemo da brojimo pomoću usluge Cloudflare Web Analytics, koja radi bez kolačića i ne prati vas po drugim sajtovima. Cloudflare hostuje ovaj sajt i zato obrađuje tehničke podatke, kao što je IP adresa."),
              ("Fotografije proizvoda", "Fotografije se učitavaju sa servera prodavnice, pa njen servis za slike vidi vašu IP adresu."), ("Kada otvorite prodavnicu", "Prodavnica može da postavi svoje kolačiće da bi znala da dolazite od nas. Tamo važe njena pravila privatnosti.")]
        return self.text(lang, "privacy", T[lang]["privacy"], en if lang == "en" else sr)

    def all(self):
        out = {}
        for lang in LANGS:
            for key, make in (("home", self.home), ("customs", self.customs), ("about", self.about), ("privacy", self.privacy)):
                out[PATHS[key][lang]] = make(lang)
            for p in self.products:
                out[self.product_path(p, lang)] = self.product(p, lang)
        return out


ICON = MARK.replace("<svg ", '<svg xmlns="http://www.w3.org/2000/svg" ')
HEADERS = """/*
  X-Content-Type-Options: nosniff
  Referrer-Policy: strict-origin-when-cross-origin
  X-Frame-Options: DENY
  Content-Security-Policy: default-src 'none'; script-src 'self' https://static.cloudflareinsights.com; style-src 'self' 'unsafe-inline'; font-src 'self'; img-src 'self' data: https://*.alicdn.com https://*.aliexpress-media.com; connect-src 'self' https://cloudflareinsights.com; base-uri 'none'; form-action 'none'; frame-ancestors 'none'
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
    t = T["en"]
    nf = f'<div class="wrap"><div class="text"><h1>{t["missing"]}</h1><p>{t["missing_p"]}</p><p><a class="btn" style="color:#fff" href="/">{t["to_home"]}</a></p><p lang="sr-Latn">{T["sr"]["missing"]}. <a href="/sr/">{T["sr"]["to_home"]}</a></p></div></div>'
    (dist / "404.html").write_text(site.page("en", PATHS["home"], t["missing"], t["missing_p"], nf, index=False), encoding="utf-8")
    for name in ("site.css", "site.js"):
        shutil.copy(ROOT / "site" / name, dist / name)
    shutil.copytree(ROOT / "site" / "img", dist / "img")
    shutil.copytree(ROOT / "site" / "fonts", dist / "fonts")
    (dist / "icon.svg").write_text(ICON)
    (dist / "_headers").write_text(HEADERS)
    (dist / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {site.base}/sitemap.xml\n")
    (dist / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">' + "".join(f"<url><loc>{escape(site.base + p)}</loc></url>" for p in pages) + "</urlset>\n")
    # what Clip Studio reads to make product videos
    feed = [{"id": p["id"], "url": {x: site.base + site.product_path(p, x) for x in LANGS}, "image": p["image"], "prices": p["prices"], "en": p["en"], "sr": p["sr"], "ad": True} for p in site.products if not p.get("pick")]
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
        pages[path] = {"l": re.search(r'<html lang="([^"]+)"', html)[1], "t": re.search(r"<title>(.*?)</title>", html)[1], "b": body}
    nav = """
(() => { const P = JSON.parse(document.getElementById("pages").textContent), box = document.getElementById("view");
  const show = (path, hash) => { const p = P[path]; if (!p) return; document.documentElement.lang = p.l; const d = document.createElement("textarea"); d.innerHTML = p.t; document.title = d.value; box.innerHTML = p.b; siteStart();
    const e = hash && document.getElementById(hash); if (e) e.scrollIntoView(); else scrollTo(0, 0); };
  document.addEventListener("click", e => { const a = e.target.closest("a[href]"); if (!a) return; const h = a.getAttribute("href"); if (h[0] === "#") { e.preventDefault(); document.getElementById(h.slice(1))?.scrollIntoView(); return; }
    if (h[0] !== "/") return; e.preventDefault(); const [path, hash] = h.split("#"); show(path, hash); }); })();"""
    home, js = pages["/"], (ROOT / "site" / "site.js").read_text(encoding="utf-8")
    about = f"Preview of {site.cfg['name']}, a two-language site with useful things for the home. Choose a country to see each price with VAT and customs, filter and search products, open product pages, use the customs calculator and switch between English and Serbian. White pages, cobalt blue and a warm kitchen scene at the top."
    (folder / "index.html").write_text(f'<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>{home["t"]}</title><meta name="claude:search" content="{escape(about)}"><meta name="viewport" content="width=device-width,initial-scale=1"><link rel="stylesheet" href="site.css"></head><body><div id="view">{home["b"]}</div>'
                                       f'<script type="application/json" id="pages">{json.dumps(pages, ensure_ascii=False).replace("<", chr(92) + "u003c")}</script><script>{js}{nav}</script></body></html>', encoding="utf-8")


def make_site(cfg=None):
    cfg = cfg or json.loads((ROOT / "config.json").read_text(encoding="utf-8"))
    products = load("products.json")
    if not any(p.get("status") in ("live", "gone") for p in products):      # our picks only until the first real product
        products = load("picks.json")
    return Site(cfg, products, load("tax.json"))


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("--preview")
    a = a.parse_args()
    s = make_site()
    if a.preview:
        preview(s, a.preview)
        print("preview:", a.preview)
    else:
        print(len(write(s, ROOT / "dist")), "pages,", len(s.products), "products", "(researched picks)" if s.sample else "")
