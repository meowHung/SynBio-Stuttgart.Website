/* Theme toggle (DESIGN.md §3.1). Hand-written, no libraries.
   The page starts in the system setting unless the visitor chose a theme
   before (the inline script in <head> applies it before the first paint).
   A click switches light <-> dark and remembers the choice in localStorage;
   if storage is blocked, the choice simply lasts for this page. */
(function () {
  "use strict";
  var root = document.documentElement;
  var button = document.querySelector(".theme-btn");
  if (!button) return;
  var system = window.matchMedia("(prefers-color-scheme: dark)");

  function current() {
    var forced = root.getAttribute("data-theme");
    return forced || (system.matches ? "dark" : "light");
  }

  function label() {
    button.setAttribute("aria-label", current() === "dark" ? "Switch to light mode" : "Switch to dark mode");
  }

  button.addEventListener("click", function () {
    var next = current() === "dark" ? "light" : "dark";
    root.setAttribute("data-theme", next);
    try { localStorage.setItem("synbio-theme", next); } catch (e) {}
    label();
  });
  system.addEventListener("change", label);
  label();
})();
