/* Mechanism figure on the brobiotics* page (DESIGN.md §10, D53). Hand-written, no libraries.
   Play marks the way of the two signals over the drawing in ink, one step at a time:
   the inflamed spots, the waves from the gut wall to the sensors, the sensors, the
   response. It starts only with Play, runs once and keeps the last step until the next
   Play. Each step switches instantly; nothing fades or moves. With reduced motion,
   Play shows all marks at once. Without JavaScript the button stays hidden. */
(function () {
  "use strict";
  document.querySelectorAll("[data-mech]").forEach(function (fig) {
    var button = fig.querySelector(".mech__play");
    var live = fig.querySelector(".mech__live");
    var marks = Array.prototype.slice.call(fig.querySelectorAll("[data-step]"));
    var ms = parseInt(fig.dataset.stepMs, 10) || 320;
    var last = marks.reduce(function (n, m) { return Math.max(n, +m.dataset.step); }, 0);
    var timer = null;

    function show(step) {
      marks.forEach(function (m) { m.classList.toggle("on", +m.dataset.step <= step); });
    }
    function done() {
      timer = null;
      button.textContent = fig.dataset.again;
      live.textContent = fig.dataset.done;          /* announced once, at the end */
    }

    button.hidden = false;
    button.addEventListener("click", function () {
      if (timer) return;                            /* a run is already going */
      live.textContent = "";
      if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) {
        show(last);
        done();
        return;
      }
      var step = 0;
      show(step);
      timer = setInterval(function () {
        step += 1;
        show(step);
        if (step >= last) { clearInterval(timer); done(); }
      }, ms);
    });
  });
})();
