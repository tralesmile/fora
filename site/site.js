/* delivery country, prices at the door, filters. Works without it too (prices for Serbia are in the page). */
(() => {
  const $ = (s, r = document) => r.querySelector(s), $$ = (s, r = document) => [...r.querySelectorAll(s)];
  const store = { get(k) { try { return localStorage.getItem(k); } catch { return null; } }, set(k, v) { try { localStorage.setItem(k, v); } catch { } } };
  let TAX, T, sr, country;
  const money = n => sr ? n.toFixed(2).replace(".", ",") + " €" : "€" + n.toFixed(2);
  const cents = n => Math.round((n + 1e-9) * 100) / 100;

  /* same sum as finder/price.py; tests/test_site.py compares the two */
  function door(price, r) {
    const p = cents(price);
    if (p <= r.vat_free_to) return { vat: 0, duty: 0, fee: 0, total: p };
    let duty = 0;
    if (p > r.duty_free_to) {
      if (r.duty === null || p > r.duty_to) return { vat: null, duty: null, fee: r.fee, total: null };
      duty = p * r.duty;
    }
    const vat = (p + duty) * r.vat;
    return { vat: cents(vat), duty: cents(duty), fee: r.fee, total: cents(p + duty + vat + r.fee) };
  }
  window.siteDoor = door;

  const flip = (el, text) => { if (el.textContent !== text) el.textContent = text; };

  function bill(box, price) {
    const r = TAX.countries[country], d = door(price, r), max = Math.max(price, 0.01);
    const row = (cls, value) => { const e = $("." + cls, box); e.hidden = !value; $("dd", e).textContent = money(value || 0); $("i", e).style.setProperty("--w", Math.min(100, (value || 0) / max * 100) + "%"); };
    row("p", price); row("v", d.vat); row("d", d.duty); row("f", d.fee);
    flip($(".big", box), d.total === null ? money(price) + " " + T.plus : money(d.total));
    $(".rule", box).textContent = r[sr ? "note_sr" : "note_en"];
  }

  function paint() {
    const r = TAX.countries[country];
    $$("select.country").forEach(s => s.value = country);
    $$("[data-prices]").forEach(e => {
      const price = JSON.parse(e.dataset.prices)[country], out = $(".at", e), shop = $(".shop", e);
      if (price === undefined) { flip(out, T.no); if (shop) shop.textContent = r[sr ? "sr" : "en"]; return; }
      const d = door(price, r);
      flip(out, d.total === null ? money(price) + " +" : money(d.total));
      if (shop) shop.textContent = d.total === null ? T.plus : T.card.replace("{p}", money(price));
    });
    const one = $(".info .bill");
    if (one) { const price = JSON.parse(one.dataset.one)[country]; $(".has", one).hidden = price === undefined; $(".hasnt", one).hidden = price !== undefined; if (price !== undefined) bill(one, price); }
    calc();
  }
  function calc() {
    const i = $("#calc-price"); if (!i) return;
    const v = Math.min(3000, Math.max(0, parseFloat(String(i.value).replace(",", ".")) || 0));
    bill($(".calc .bill"), v);
  }

  let cat = "", q = "";
  const plain = s => s.toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, "").replace(/đ/g, "dj");
  function filter() {
    let n = 0;
    $$(".card[data-text]").forEach(c => { const on = (!cat || c.dataset.cat === cat) && (!q || plain(c.dataset.text).includes(plain(q))); c.hidden = !on; n += on; });
    const none = $(".none"); if (none) none.hidden = n > 0;
    $$(".chips button").forEach(b => b.setAttribute("aria-pressed", String(b.dataset.cat === cat)));
  }

  function start() {
    const data = $("#site-data"); if (!data) return;
    ({ tax: TAX, t: T } = JSON.parse(data.textContent)); sr = document.documentElement.lang === "sr-Latn"; cat = q = "";
    if (!country) {
      const zone = Intl.DateTimeFormat().resolvedOptions().timeZone, saved = store.get("country");
      country = TAX.countries[saved] ? saved : Object.keys(TAX.countries).find(c => TAX.countries[c].tz === zone) || TAX.default;
    }
    paint();
  }
  document.addEventListener("change", e => { if (e.target.matches("select.country")) { country = e.target.value; store.set("country", country); paint(); } });
  document.addEventListener("input", e => { if (e.target.id === "calc-price") calc(); if (e.target.id === "find") { q = e.target.value.trim(); filter(); } });
  document.addEventListener("click", e => { const b = e.target.closest(".chips button"); if (b) { cat = b.dataset.cat; filter(); } });
  window.siteStart = start; start();
})();
