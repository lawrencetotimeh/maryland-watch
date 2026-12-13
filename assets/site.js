// Maryland Watch: small, no dependencies. Works without JS (mission tabs fall back to all panels shown).
(function () {
  var reduce = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  // Days open: recount from the open date so the number stays current between builds.
  document.querySelectorAll("[data-open-since]").forEach(function (el) {
    var start = new Date(el.getAttribute("data-open-since") + "T00:00:00");
    var days = Math.floor((Date.now() - start.getTime()) / 86400000);
    if (days >= 0) el.textContent = days.toLocaleString("en-US");
  });

  // Count-up on the big dollar figure, once.
  document.querySelectorAll("[data-countup]").forEach(function (el) {
    if (reduce) return;
    var target = parseFloat(el.getAttribute("data-countup"));
    var cents = el.getAttribute("data-cents") === "1";
    var fmt = function (v) {
      return "$" + v.toLocaleString("en-US", {minimumFractionDigits: cents ? 2 : 0, maximumFractionDigits: cents ? 2 : 0});
    };
    var final = el.textContent, t0 = null, dur = 1200;
    function step(ts) {
      if (!t0) t0 = ts;
      var p = Math.min(1, (ts - t0) / dur), e = 1 - Math.pow(1 - p, 3);
      el.textContent = fmt(target * e);
      if (p < 1) requestAnimationFrame(step); else el.textContent = final;
    }
    requestAnimationFrame(step);
  });

  // Mission page tabs: Story, Money, Receipts, Their side. Without JS all four panels show, stacked.
  document.querySelectorAll("[data-mtabs]").forEach(function (root) {
    var list = root.querySelector("[role=tablist]");
    var tabs = Array.prototype.slice.call(list.querySelectorAll("[role=tab]"));
    var panels = tabs.map(function (t) { return document.getElementById(t.getAttribute("aria-controls")); });
    document.documentElement.classList.add("js-tabs");
    list.hidden = false;
    function show(i, focus, fromUser) {
      tabs.forEach(function (t, j) { t.setAttribute("aria-selected", j === i ? "true" : "false"); t.tabIndex = j === i ? 0 : -1; });
      panels.forEach(function (p, j) { p.hidden = j !== i; });
      if (focus) tabs[i].focus();
      if (fromUser) {
        if (history.replaceState) history.replaceState(null, "", "#" + panels[i].id);
        var top = list.getBoundingClientRect().top;
        if (top < 0 || top > window.innerHeight * 0.6) window.scrollTo(0, window.scrollY + panels[i].getBoundingClientRect().top - list.offsetHeight - 8);
      }
    }
    function fromHash() {
      var id = location.hash.slice(1);
      for (var i = 0; i < panels.length; i++) if (panels[i].id === id) return i;
      var el = id && document.getElementById(id);
      for (var k = 0; el && k < panels.length; k++) if (panels[k].contains(el)) return k;
      return -1;
    }
    tabs.forEach(function (t, i) {
      t.addEventListener("click", function () { show(i, false, true); });
      t.addEventListener("keydown", function (e) {
        var n = null;
        if (e.key === "ArrowRight") n = (i + 1) % tabs.length;
        else if (e.key === "ArrowLeft") n = (i - 1 + tabs.length) % tabs.length;
        else if (e.key === "Home") n = 0;
        else if (e.key === "End") n = tabs.length - 1;
        if (n === null) return;
        e.preventDefault(); show(n, true, true);
      });
    });
    document.querySelectorAll("[data-tab-link]").forEach(function (a) {
      a.addEventListener("click", function (e) {
        var i = tabs.findIndex(function (t) { return t.getAttribute("aria-controls") === a.getAttribute("data-tab-link"); });
        if (i < 0) return;
        e.preventDefault(); show(i, false, true); tabs[i].focus();
      });
    });
    window.addEventListener("hashchange", function () { var i = fromHash(); if (i >= 0) show(i, false, false); });
    var start = fromHash();
    show(start >= 0 ? start : 0, false, false);
    if (start >= 0) setTimeout(function () { window.scrollTo(0, window.scrollY + panels[start].getBoundingClientRect().top - list.offsetHeight - 8); }, 0);
  });

  // Story sections ship open so no-JS readers and print see everything; with JS they start closed.
  document.querySelectorAll("details[data-start-closed]").forEach(function (d) { d.open = false; });

  // Pinned "Take this mission" bar: keep page content clear of it.
  if (document.querySelector(".take-bar")) document.body.classList.add("has-take-bar");

  // Print: open every accordion, then put them back.
  var reopened = [];
  window.addEventListener("beforeprint", function () {
    reopened = Array.prototype.slice.call(document.querySelectorAll("details:not([open])"));
    reopened.forEach(function (d) { d.open = true; });
  });
  window.addEventListener("afterprint", function () { reopened.forEach(function (d) { d.open = false; }); reopened = []; });

  // Print.
  document.querySelectorAll("[data-print]").forEach(function (b) {
    b.hidden = false;
    b.addEventListener("click", function () { window.print(); });
  });
})();
