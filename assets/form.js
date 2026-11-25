/* Prefilled subject (DESIGN.md §12a). Hand-written, no libraries.
   A link like contact.html?subject=News%20issue%2002 opens the contact form
   with that subject already filled in, so enquiries arrive sorted. The value
   is only ever set as a field value, never inserted as markup. */
(function () {
  "use strict";
  var field = document.getElementById("subject");
  if (!field) return;
  var subject = new URLSearchParams(location.search).get("subject");
  if (!subject) return;
  field.value = subject.slice(0, 120);
  /* No autofocus: it would scroll the page and drop screen readers into the
     middle of the form. The filled field is enough. */
})();
