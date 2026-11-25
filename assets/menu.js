/* Mobile menu (DESIGN.md §12). Hand-written, no libraries.
   Below 640px the nav list is hidden; the Menu button shows it as a
   full-width list under the header. Escape or a link click closes it. */
(function () {
  "use strict";
  var nav = document.querySelector(".nav");
  var button = nav && nav.querySelector(".menu-btn");
  if (!button) return;
  var label = button.querySelector("span");
  var use = button.querySelector("use");

  function set(open) {
    nav.classList.toggle("is-open", open);
    button.setAttribute("aria-expanded", open ? "true" : "false");
    if (label) label.textContent = open ? "Close" : "Menu";
    if (use) use.setAttribute("href", open ? "#i-close" : "#i-menu");
  }

  button.addEventListener("click", function () { set(!nav.classList.contains("is-open")); });
  nav.addEventListener("click", function (e) { if (e.target.closest("a")) set(false); });
  document.addEventListener("keydown", function (e) {
    if (e.key === "Escape" && nav.classList.contains("is-open")) { set(false); button.focus(); }
  });
})();
