/* filter sentence, surprise button, share. The site works without it: every find is on the home page. */
(() => {
  const $ = (s, r = document) => r.querySelector(s), $$ = (s, r = document) => [...r.querySelectorAll(s)];
  const go = path => window.siteOpen ? window.siteOpen(path) : location.assign(path);

  function filter() {
    const f = $(".ask"); if (!f) return;
    const [kind, who, price] = ["kind", "who", "price"].map(n => f.elements[n].value);
    let n = 0;
    $$("#finds .tile").forEach(t => {
      const on = (!kind || t.dataset.kind === kind) && (!who || t.dataset.who.split(" ").includes(who)) && (!price || t.dataset.price === price);
      t.hidden = !on; n += on;
    });
    $("output", f).textContent = n === 1 ? "1 find" : n + " finds";
    $(".none").hidden = n > 0;
  }

  /* a new one each time; nothing comes back until about half of the finds have been seen */
  let seen = [];
  try { seen = JSON.parse(sessionStorage.getItem("seen")) || []; } catch { }
  function surprise() {
    const all = JSON.parse($("#finds-data").textContent), here = location.pathname;
    seen = seen.filter(s => all.includes(s)).slice(-Math.floor(all.length / 2));
    const pool = all.filter(s => !seen.includes(s) && here !== `/f/${s}/`), pick = pool[Math.floor(Math.random() * pool.length)] || all[0];
    seen.push(pick); try { sessionStorage.setItem("seen", JSON.stringify(seen)); } catch { }
    go(`/f/${pick}/`);
  }

  async function share(b) {
    const url = location.href, title = b.dataset.share;
    if (navigator.share) { try { await navigator.share({ title, url }); return; } catch (e) { if (e.name === "AbortError") return; } }
    try { await navigator.clipboard.writeText(url); b.textContent = "Link copied"; } catch { b.textContent = "Copy the address above"; }
  }

  document.addEventListener("change", e => { if (e.target.closest(".ask")) filter(); });
  document.addEventListener("submit", e => { if (e.target.matches(".ask")) e.preventDefault(); });
  document.addEventListener("click", e => {
    if (e.target.closest("[data-random]")) { if (e.metaKey || e.ctrlKey) return; e.preventDefault(); surprise(); }
    else if (e.target.closest("[data-reset]")) { $(".ask").reset(); filter(); }
    else { const b = e.target.closest("[data-share]"); if (b) share(b); }
  });
  addEventListener("pageshow", filter);   /* the browser may restore the menus after Back */
})();
