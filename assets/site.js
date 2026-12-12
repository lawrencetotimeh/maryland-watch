// Maryland Watch: small, no dependencies. Works without JS (letters fall back to all versions shown).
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

  // Letter tabs A to E.
  document.querySelectorAll("[data-letters]").forEach(function (box) {
    var tabs = box.querySelectorAll("[role=tab]");
    var panels = box.querySelectorAll("[role=tabpanel]");
    box.querySelector(".tabs").hidden = false;
    function show(i) {
      tabs.forEach(function (t, j) { t.setAttribute("aria-selected", j === i); t.tabIndex = j === i ? 0 : -1; });
      panels.forEach(function (p, j) { p.hidden = j !== i; });
    }
    tabs.forEach(function (t, i) {
      t.addEventListener("click", function () { show(i); });
      t.addEventListener("keydown", function (e) {
        var n = e.key === "ArrowRight" ? i + 1 : e.key === "ArrowLeft" ? i - 1 : null;
        if (n === null) return;
        n = (n + tabs.length) % tabs.length; show(n); tabs[n].focus();
      });
    });
    show(0);
  });

  // Copy letter.
  document.querySelectorAll("[data-copy]").forEach(function (btn) {
    btn.addEventListener("click", function () {
      var src = document.getElementById(btn.getAttribute("data-copy"));
      var text = src.textContent;
      var done = function () {
        var note = btn.parentNode.querySelector(".copied");
        if (note) { note.textContent = "Copied"; setTimeout(function () { note.textContent = ""; }, 2000); }
      };
      if (navigator.clipboard) navigator.clipboard.writeText(text).then(done, function () {});
      else { var r = document.createRange(); r.selectNodeContents(src); var s = getSelection(); s.removeAllRanges(); s.addRange(r); document.execCommand("copy"); done(); }
    });
  });

  // Print.
  document.querySelectorAll("[data-print]").forEach(function (b) {
    b.hidden = false;
    b.addEventListener("click", function () { window.print(); });
  });
})();
