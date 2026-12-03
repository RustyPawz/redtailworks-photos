(function () {
  const SETS = window.SETS || [];
  const $ = (s, el = document) => el.querySelector(s);

  function fmtDate(d) {
    const [y, m] = d.split("-").map(Number);
    return new Date(y, (m || 1) - 1).toLocaleString("en-US", { month: "short", year: "numeric" });
  }

  function onLoad(img) {
    if (img.complete) img.classList.add("loaded");
    else img.addEventListener("load", () => img.classList.add("loaded"), { once: true });
  }

  /* ---------- home: galleries ---------- */
  const setsEl = $("#sets");
  if (setsEl) {
    $("#set-count").textContent = SETS.length + (SETS.length === 1 ? " gallery" : " galleries");
    setsEl.innerHTML = SETS.map(s => `
      <a class="set-card" href="set.html?s=${encodeURIComponent(s.slug)}">
        <div class="frame"><img src="${s.cover}" alt="" loading="lazy"></div>
        <div class="meta"><h3>${s.title}</h3><small>${s.photos.length} photos</small></div>
        <p>${s.place}</p>
      </a>`).join("");
  }

  /* ---------- home: carousel of random photos ---------- */
  const track = $("#carousel");
  if (track) {
    const seen = new Set(), pool = [];
    SETS.forEach(s => s.photos.forEach(p => {
      if (!seen.has(p.src)) { seen.add(p.src); pool.push({ ...p, slug: s.slug, set: s.title }); }
    }));
    (window.FEATURED || []).forEach(p => {
      if (!seen.has(p.src)) { seen.add(p.src); pool.push({ ...p, slug: null, set: "Portfolio" }); }
    });
    for (let i = pool.length - 1; i > 0; i--) {
      const j = Math.floor(Math.random() * (i + 1)); [pool[i], pool[j]] = [pool[j], pool[i]];
    }
    track.innerHTML = pool.slice(0, 14).map((p, n) => `
      <a href="${p.slug ? "set.html?s=" + encodeURIComponent(p.slug) : "#galleries"}" style="aspect-ratio:${p.w}/${p.h}" aria-label="${p.set} gallery">
        <img src="${p.src}" width="${p.w}" height="${p.h}" alt="${p.caption || ""}" ${n > 2 ? 'loading="lazy"' : ""}>
      </a>`).join("");
    track.querySelectorAll("img").forEach(onLoad);

    const items = () => [...track.children];
    function step(dir) {
      const left = track.scrollLeft, pad = parseFloat(getComputedStyle(track).paddingLeft);
      const list = items();
      let target;
      if (dir > 0) {
        target = list.find(el => el.offsetLeft - pad > left + 4);
        if (!target || left + track.clientWidth >= track.scrollWidth - 4) { track.scrollTo({ left: 0 }); return; }
      } else {
        target = [...list].reverse().find(el => el.offsetLeft - pad < left - 4) || list[0];
      }
      track.scrollTo({ left: target.offsetLeft - pad });
    }
    $(".carousel .next").onclick = () => step(1);
    $(".carousel .prev").onclick = () => step(-1);

    const still = matchMedia("(prefers-reduced-motion: reduce)").matches;
    let paused = false;
    const box = $(".carousel");
    ["mouseenter", "focusin", "touchstart"].forEach(ev => box.addEventListener(ev, () => { paused = true; }, { passive: true }));
    ["mouseleave", "focusout"].forEach(ev => box.addEventListener(ev, () => { paused = false; }));
    if (!still) setInterval(() => { if (!paused && !document.hidden) step(1); }, 4500);
  }

  /* ---------- home: booking ---------- */
  const quote = $("#quote");
  if (quote) {
    const select = $("#quote-service");
    document.querySelectorAll("a[data-service]").forEach(a => a.addEventListener("click", () => {
      const want = a.dataset.service;
      const opt = [...select.options].find(o => o.value === want);
      if (opt) select.value = opt.value;
    }));
    quote.addEventListener("submit", e => {
      e.preventDefault();
      const f = Object.fromEntries(new FormData(quote));
      const subject = "Quote request: " + f.service + (f.name ? " (" + f.name + ")" : "");
      const body = [
        "Hi Redtail Works,",
        "",
        "I'd like a quote for: " + f.service,
        "",
        "Name: " + (f.name || ""),
        "Preferred date: " + (f.date || "flexible"),
        "Location: " + (f.location || ""),
        "",
        "Details:",
        f.details || "",
        "",
        "Thanks!"
      ].join("\r\n");
      location.href = "mailto:itsme@redtail.works?subject=" + encodeURIComponent(subject) + "&body=" + encodeURIComponent(body);
    });
  }

  /* ---------- set page ---------- */
  const grid = $("#masonry");
  if (grid) {
    const slug = new URLSearchParams(location.search).get("s");
    const i = Math.max(0, SETS.findIndex(s => s.slug === slug));
    const set = SETS[i];
    if (!set) return;
    document.title = set.title + " · Redtail Works Photography";
    $("#set-date").textContent = [set.date && fmtDate(set.date), set.place].filter(Boolean).join(" · ");
    $("#set-title").textContent = set.title;
    $("#set-blurb").textContent = set.blurb || "";

    grid.innerHTML = set.photos.map((p, n) => `
      <a href="${p.src}" data-n="${n}" style="aspect-ratio:${p.w}/${p.h}">
        <img src="${p.thumb || p.src}" width="${p.w}" height="${p.h}" alt="${p.caption || ""}" loading="lazy">
      </a>`).join("");
    grid.querySelectorAll("img").forEach(onLoad);

    const newer = SETS[i - 1], older = SETS[i + 1];
    $("#set-nav").innerHTML =
      (newer ? `<a href="set.html?s=${newer.slug}"><small>← Newer</small><span>${newer.title}</span></a>` : "") +
      (older ? `<a href="set.html?s=${older.slug}"><small>Older →</small><span>${older.title}</span></a>` : "");

    // lightbox
    const lb = $("#lightbox"), lbImg = $("img", lb), lbCap = $("#lb-cap"), lbNum = $("#lb-num");
    let cur = 0;
    function show(n) {
      cur = (n + set.photos.length) % set.photos.length;
      const p = set.photos[cur];
      lbImg.src = p.src; lbImg.alt = p.caption || "";
      lbCap.textContent = p.caption || set.title;
      lbNum.textContent = (cur + 1) + " / " + set.photos.length;
      // warm the next one
      new Image().src = set.photos[(cur + 1) % set.photos.length].src;
    }
    function open(n) { show(n); lb.classList.add("open"); document.body.style.overflow = "hidden"; }
    function close() { lb.classList.remove("open"); document.body.style.overflow = ""; }
    grid.addEventListener("click", e => {
      const a = e.target.closest("a[data-n]"); if (!a) return;
      e.preventDefault(); open(+a.dataset.n);
    });
    $(".close", lb).onclick = close;
    $(".prev", lb).onclick = () => show(cur - 1);
    $(".next", lb).onclick = () => show(cur + 1);
    lb.addEventListener("click", e => { if (e.target === lb || e.target.tagName === "FIGURE") close(); });
    document.addEventListener("keydown", e => {
      if (!lb.classList.contains("open")) return;
      if (e.key === "Escape") close();
      if (e.key === "ArrowLeft") show(cur - 1);
      if (e.key === "ArrowRight") show(cur + 1);
    });
    let x0 = null;
    lb.addEventListener("touchstart", e => { x0 = e.touches[0].clientX; }, { passive: true });
    lb.addEventListener("touchend", e => {
      if (x0 === null) return;
      const dx = e.changedTouches[0].clientX - x0; x0 = null;
      if (Math.abs(dx) > 50) show(cur + (dx < 0 ? 1 : -1));
    });
  }

  const header = $(".site-header");
  if (header) {
    const onScroll = () => header.classList.toggle("scrolled", scrollY > 8);
    addEventListener("scroll", onScroll, { passive: true }); onScroll();
  }

  const y = $("#year"); if (y) y.textContent = new Date().getFullYear();
})();
