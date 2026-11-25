/* Scroll watermark (DESIGN.md §2c). Hand-written, no libraries.
   The cells are written in fill order: the logo pictogram clockwise
   (tools/render.py, watermark_svg), a project's mark bottom row first
   (tools/build.py, mark_watermark_svg). This script fills the first k cells,
   k proportional to how far the page has been read, measured to the top of
   the footer: the mark is full when the footer arrives, then it makes way for
   the footer ring (.wm--off: 160ms fade, none with reduced motion; site.css).
   It never moves by itself; nothing happens without scrolling. */
(function () {
  "use strict";
  var svg = document.querySelector(".wm");
  if (!svg) return;
  var cells = svg.querySelectorAll("rect");
  var foot = document.querySelector(".site-footer");
  var shown = -1, queued = false;

  function update() {
    queued = false;
    var footTop = foot ? foot.getBoundingClientRect().top
                       : document.documentElement.scrollHeight - window.scrollY;
    var end = window.scrollY + footTop - window.innerHeight;   // where the footer starts to show
    var progress = end > 0 ? Math.min(1, Math.max(0, window.scrollY / end)) : 1;
    svg.classList.toggle("wm--off", footTop < window.innerHeight);
    var k = Math.round(progress * cells.length);
    if (k === shown) return;
    var from = Math.min(k, Math.max(shown, 0)), to = Math.max(k, Math.max(shown, 0));
    for (var i = from; i < to; i++) cells[i].classList.toggle("on", i < k);
    shown = k;
  }

  function queue() {
    if (!queued) { queued = true; window.requestAnimationFrame(update); }
  }

  window.addEventListener("scroll", queue, { passive: true });
  window.addEventListener("resize", queue);
  for (var i = 0; i < cells.length; i++) cells[i].classList.remove("on");
  shown = 0;
  update();
})();
