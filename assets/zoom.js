/* Photo zoom (DESIGN.md §13, Hung 2026-11-26). Hand-written, no libraries.
   A .pic__zoom button (the build puts one on each outreach photo) shows its photo large
   in a <dialog>: the largest size from the image's srcset, framed, with its caption.
   The X, a click anywhere outside the photo, or Esc closes it; the focus goes back to
   the button. Text is only ever set as text, never inserted as markup. */
(function () {
  "use strict";
  var buttons = document.querySelectorAll(".pic__zoom");
  if (!buttons.length || typeof HTMLDialogElement !== "function") return;

  var dialog = document.createElement("dialog");
  dialog.className = "zoom";
  dialog.innerHTML =
    '<button class="zoom__close" type="button"><svg class="icon" aria-hidden="true"><use href="#i-close"/></svg></button>' +
    '<figure class="zoom__figure"><img class="zoom__img" alt=""><figcaption class="zoom__caption label"></figcaption></figure>';
  document.body.appendChild(dialog);
  var close = dialog.querySelector(".zoom__close");
  var img = dialog.querySelector(".zoom__img");
  var caption = dialog.querySelector(".zoom__caption");

  /* the widest candidate of the image's srcset (the original photo), else what it shows now */
  function largest(photo) {
    var best = photo.currentSrc || photo.src, width = 0;
    (photo.getAttribute("srcset") || "").split(",").forEach(function (part) {
      var bits = part.trim().split(/\s+/), w = parseInt(bits[1], 10);
      if (bits[0] && w > width) { best = bits[0]; width = w; }
    });
    return best;
  }

  Array.prototype.forEach.call(buttons, function (button) {
    button.addEventListener("click", function () {
      var figure = button.closest(".pic");
      var photo = figure && figure.querySelector("img");
      if (!photo) return;
      img.src = largest(photo);
      img.alt = photo.alt;
      var title = figure.querySelector(".pic__title");
      caption.textContent = title ? title.textContent : "";
      caption.hidden = !caption.textContent;
      close.setAttribute("aria-label", button.getAttribute("data-close") || "Close");
      dialog.setAttribute("aria-label", photo.alt);
      document.documentElement.classList.add("zoom-open");
      dialog.showModal();
    });
  });

  close.addEventListener("click", function () { dialog.close(); });
  dialog.addEventListener("click", function (event) {      /* anywhere but the photo itself */
    if (event.target !== img) dialog.close();
  });
  dialog.addEventListener("close", function () {
    document.documentElement.classList.remove("zoom-open");
    img.removeAttribute("src");
  });
})();
