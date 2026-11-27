/* Statesman site — progressive enhancement only; every page works without JS. */
(function () {
  "use strict";
  var doc = document, root = doc.documentElement;
  root.classList.add("js");
  var reduce = window.matchMedia && matchMedia("(prefers-reduced-motion: reduce)").matches;
  function all(sel, ctx) { return Array.prototype.slice.call((ctx || doc).querySelectorAll(sel)); }

  /* Mobile menu: a sheet that opens under the sticky bar */
  var toggle = doc.querySelector("[data-nav-toggle]"), nav = doc.querySelector("[data-nav]");
  var header = doc.querySelector("[data-header]"), navLabel = doc.querySelector("[data-nav-label]");
  function setMenu(open) {
    if (open) root.style.setProperty("--nav-top", Math.max(0, header.getBoundingClientRect().bottom) + "px");
    doc.body.classList.toggle("nav-open", open);
    toggle.setAttribute("aria-expanded", String(open));
    if (navLabel) navLabel.textContent = open ? "Close" : "Menu";
    if (open) { var first = nav.querySelector("a"); if (first) first.focus({ preventScroll: true }); }
  }
  if (toggle && nav && header) {
    toggle.addEventListener("click", function () { setMenu(!doc.body.classList.contains("nav-open")); });
    nav.addEventListener("click", function (e) { if (e.target.closest("a")) setMenu(false); });
    doc.addEventListener("keydown", function (e) {
      if (e.key === "Escape" && doc.body.classList.contains("nav-open")) { setMenu(false); toggle.focus(); }
    });
    window.addEventListener("resize", function () { if (innerWidth >= 1080 && doc.body.classList.contains("nav-open")) setMenu(false); });
  }

  /* Counters */
  function countUp(el) {
    var target = parseInt(el.getAttribute("data-count"), 10);
    if (!target || reduce) return;
    var start = null, dur = 1200;
    function step(t) {
      if (!start) start = t;
      var k = Math.min(1, (t - start) / dur), e = 1 - Math.pow(1 - k, 3);
      el.textContent = Math.round(target * e).toLocaleString();
      if (k < 1) requestAnimationFrame(step);
    }
    el.textContent = "0";
    requestAnimationFrame(step);
  }

  /* Reveal on scroll + counters when visible */
  var revealSel = ".sec-head, .frame, .cv li, .clips li, .copy-box, .county-ledger, .file > *";
  all("[data-ago]").forEach(function (el) {
    var d = new Date(el.getAttribute("datetime") + "T00:00:00"), n = Math.floor((Date.now() - d) / 864e5);
    if (n >= 0) el.textContent += n === 0 ? " · today" : " · " + n + (n === 1 ? " day ago" : " days ago");
  });
  if ("IntersectionObserver" in window) {
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (en) {
        if (!en.isIntersecting) return;
        var el = en.target;
        if (el.hasAttribute("data-count")) countUp(el);
        else if (el.hasAttribute("data-route")) el.classList.add("drawn");
        else el.classList.add("in");
        io.unobserve(el);
      });
    }, { rootMargin: "0px 0px -8% 0px", threshold: 0.05 });
    if (!reduce) all(revealSel).forEach(function (el) { el.classList.add("reveal"); io.observe(el); });
    all("[data-count], [data-route], .strip").forEach(function (el) { io.observe(el); });
  } else {
    all("[data-route]").forEach(function (el) { el.classList.add("drawn"); });
    all(".strip").forEach(function (el) { el.classList.add("in"); });
  }

  /* Copy buttons */
  function copyText(text, btn) {
    function done() {
      btn.classList.add("copied");
      var old = btn.getAttribute("data-label") || btn.innerHTML;
      btn.setAttribute("data-label", old);
      if (btn.classList.contains("btn")) btn.textContent = "Copied";
      setTimeout(function () { btn.classList.remove("copied"); btn.innerHTML = old; }, 1800);
    }
    if (navigator.clipboard && window.isSecureContext) navigator.clipboard.writeText(text).then(done, function () {});
    else {
      var ta = doc.createElement("textarea");
      ta.value = text; ta.style.position = "fixed"; ta.style.opacity = "0";
      doc.body.appendChild(ta); ta.select();
      try { doc.execCommand("copy"); done(); } catch (e) {}
      ta.remove();
    }
  }
  all("[data-copy]").forEach(function (b) {
    b.addEventListener("click", function () {
      if (navigator.share && matchMedia("(pointer: coarse)").matches) {
        navigator.share({ title: doc.title, url: b.getAttribute("data-copy") }).catch(function () {});
      } else copyText(b.getAttribute("data-copy"), b);
    });
  });
  all("[data-copy-from]").forEach(function (b) {
    b.addEventListener("click", function () {
      var src = b.parentNode.querySelector("[data-copy-src]");
      var text = all("p", src).length ? all("p", src).map(function (p) { return p.textContent.trim(); }).join("\n\n") : src.textContent.trim();
      copyText(text, b);
    });
  });

  /* Work hub: filters + search, state kept in the URL so filtered views can be shared */
  var work = doc.querySelector("[data-work]");
  var idxEl = doc.getElementById("work-index");
  if (work && idxEl) {
    var index = JSON.parse(idxEl.textContent), bySlug = {};
    index.forEach(function (r) {
      r.blob = (r.t + " " + r.e + " " + r.k + " " + r.c.join(" ") + " " + r.x.join(" ") + " " + r.h.join(" ")).toLowerCase();
      bySlug[r.s] = r;
    });
    var form = work.querySelector("[data-filters]");
    var cards = all(".year-group .row");
    var groups = all("[data-year-group]");
    var label = work.querySelector("[data-count-label]");
    var empty = doc.querySelector("[data-empty]");
    var resets = all("[data-reset]");
    var fields = ["q", "kind", "theme", "county", "country", "year"];

    function state() {
      var s = {};
      fields.forEach(function (f) { s[f] = (form.elements[f].value || "").trim(); });
      return s;
    }
    function apply(push) {
      var s = state(), q = s.q.toLowerCase().split(/\s+/).filter(Boolean), shown = 0;
      cards.forEach(function (c) {
        var r = bySlug[c.getAttribute("data-slug")], ok = !!r;
        if (ok && s.kind) ok = r.k === s.kind;
        if (ok && s.theme) ok = r.h.indexOf(s.theme) > -1;
        if (ok && s.county) ok = r.c.indexOf(s.county) > -1;
        if (ok && s.country) ok = r.x.indexOf(s.country) > -1;
        if (ok && s.year) ok = r.y === s.year;
        if (ok && q.length) ok = q.every(function (w) { return r.blob.indexOf(w) > -1; });
        c.hidden = !ok;
        if (ok) shown++;
      });
      groups.forEach(function (g) { g.hidden = !g.querySelector(".row:not([hidden])"); });
      var any = fields.some(function (f) { return s[f]; });
      label.textContent = shown + (shown === 1 ? " entry" : " entries") + (any ? " match" : "");
      empty.hidden = shown > 0;
      resets.forEach(function (b) { b.hidden = !any; });
      fields.slice(1).forEach(function (f) { form.elements[f].classList.toggle("on", !!s[f]); });
      if (push) {
        var p = new URLSearchParams();
        fields.forEach(function (f) { if (s[f]) p.set(f, s[f]); });
        var qs = p.toString();
        history.replaceState(null, "", location.pathname + (qs ? "?" + qs : ""));
      }
    }
    var params = new URLSearchParams(location.search);
    fields.forEach(function (f) {
      var v = params.get(f);
      if (!v) return;
      var el = form.elements[f];
      if (el.tagName === "SELECT" && !all("option", el).some(function (o) { return (o.value || o.text) === v; })) {
        var o = doc.createElement("option"); o.value = v; o.text = v; el.appendChild(o);
      }
      el.value = v;
    });
    form.addEventListener("submit", function (e) { e.preventDefault(); apply(true); });
    var timer;
    form.addEventListener("input", function () { clearTimeout(timer); timer = setTimeout(function () { apply(true); }, 120); });
    form.addEventListener("change", function () { apply(true); });
    resets.forEach(function (b) { b.addEventListener("click", function () { form.reset(); apply(true); }); });
    apply(false);
  }

  /* Gallery lightbox */
  var box = doc.querySelector("[data-lightbox-box]");
  if (box) {
    var links = all("[data-lightbox]"), cur = 0, lastFocus = null;
    var bimg = box.querySelector("[data-lb-img]"), bcap = box.querySelector("[data-lb-cap]"), blink = box.querySelector("[data-lb-link]");
    function show(i) {
      cur = (i + links.length) % links.length;
      var a = links[cur], im = a.querySelector("img");
      var srcset = im ? im.getAttribute("srcset") : "";
      bimg.removeAttribute("srcset");
      bimg.src = a.getAttribute("href");
      if (srcset) { bimg.setAttribute("srcset", srcset); bimg.setAttribute("sizes", "90vw"); }
      bimg.alt = a.getAttribute("data-caption");
      bcap.textContent = a.getAttribute("data-caption") + " · " + a.getAttribute("data-date");
      blink.href = a.getAttribute("data-story");
    }
    function open(i) { lastFocus = doc.activeElement; show(i); box.hidden = false; doc.body.style.overflow = "hidden"; box.querySelector("[data-lb-close]").focus(); }
    function close() { box.hidden = true; doc.body.style.overflow = ""; if (lastFocus) lastFocus.focus(); }
    links.forEach(function (a, i) { a.addEventListener("click", function (e) { e.preventDefault(); open(i); }); });
    box.querySelector("[data-lb-close]").addEventListener("click", close);
    box.querySelector("[data-lb-prev]").addEventListener("click", function () { show(cur - 1); });
    box.querySelector("[data-lb-next]").addEventListener("click", function () { show(cur + 1); });
    box.addEventListener("click", function (e) { if (e.target === box) close(); });
    doc.addEventListener("keydown", function (e) {
      if (box.hidden) return;
      if (e.key === "Escape") close();
      if (e.key === "ArrowLeft") show(cur - 1);
      if (e.key === "ArrowRight") show(cur + 1);
    });
    var tx = null;
    box.addEventListener("touchstart", function (e) { tx = e.touches[0].clientX; }, { passive: true });
    box.addEventListener("touchend", function (e) {
      if (tx === null) return;
      var dx = e.changedTouches[0].clientX - tx; tx = null;
      if (Math.abs(dx) > 50) show(cur + (dx < 0 ? 1 : -1));
    });
  }

  /* Engage form -> WhatsApp / email, nothing stored */
  var eng = doc.querySelector("[data-engage]");
  if (eng) {
    var via = "whatsapp";
    all("[data-via]", eng).forEach(function (b) { b.addEventListener("click", function () { via = b.getAttribute("data-via"); }); });
    eng.addEventListener("submit", function (e) {
      e.preventDefault();
      var f = eng.elements, type = (eng.querySelector("input[name=type]:checked") || {}).value || "Request";
      var lines = [type + " — for Commissioner Dr. Dennis Wamalwa", "",
        "Name: " + f.name.value.trim()];
      if (f.org.value.trim()) lines.push("Organisation: " + f.org.value.trim());
      if (f.date.value) lines.push("Date: " + f.date.value);
      if (f.where.value.trim()) lines.push("County / venue: " + f.where.value.trim());
      lines.push("", f.msg.value.trim());
      var text = lines.join("\n");
      if (via === "email" && eng.getAttribute("data-email")) {
        location.href = "mailto:" + eng.getAttribute("data-email") + "?subject=" + encodeURIComponent(type) + "&body=" + encodeURIComponent(text);
      } else {
        window.open("https://wa.me/" + eng.getAttribute("data-whatsapp") + "?text=" + encodeURIComponent(text), "_blank", "noopener");
      }
    });
  }
})();
