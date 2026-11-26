/* Forms (DESIGN.md §12a, TECH.md §3). Hand-written, no libraries.
   1. Prefilled subject: a link like contact.html?subject=News%20issue%2002 opens
      the contact form with that subject filled in, so enquiries arrive sorted.
   2. The mail forms (form.js-mail-form) go to send-mail.php in the background;
      on success the visitor goes to email-sent.html, on an error the message
      appears in the form's error box. Without JavaScript (or fetch) the form is a
      normal post and send-mail.php redirects by itself.
   3. The file box: "Remove the selected file", and the size check before sending.
   4. The text entries are kept for this tab (sessionStorage, never sent anywhere),
      so "To edit your E-Mail click here" on email-sent.html opens the same form
      again, filled in. Uploaded files are not kept.
   Values are only ever set as field values or text, never inserted as markup. */
(function () {
  "use strict";
  var KEY = "synbioLastForm";
  /* hidden field "form" → its page; the same pages as in send-mail.php */
  var PAGES = { contact: "contact.html", join: "join.html", join_new_project: "join.html", sponsor: "contributors.html" };

  function param(name) {
    try { return new URLSearchParams(location.search).get(name); } catch (e) { return null; }
  }

  function readLast() {
    try { return JSON.parse(sessionStorage.getItem(KEY)) || null; } catch (e) { return null; }
  }

  function save(form, id) {
    var data = {};
    new FormData(form).forEach(function (value, key) {
      if (typeof value === "string" && key !== "website_url") data[key] = value;
    });
    try { sessionStorage.setItem(KEY, JSON.stringify({ form: id, data: data })); } catch (e) { /* private mode */ }
  }

  /* Back from email-sent.html (?edit=1): the same entries again, the e-mail field selected */
  function restore(form, id) {
    if (param("edit") === null) return false;
    var saved = readLast();
    if (!saved || saved.form !== id || !saved.data) return false;
    Object.keys(saved.data).forEach(function (key) {
      var field = form.elements[key];
      if (field && field.type !== "file" && field.type !== "hidden") field.value = saved.data[key];
    });
    var notice = form.querySelector(".form-notice");
    if (notice) notice.hidden = false;
    var email = form.elements.email;
    if (email) {
      email.focus();             // also scrolls the form into view (the link has no #anchor:
      email.select();            // jumping to an anchor would take the focus away again)
    }
    return true;
  }

  function setup(form) {
    var id = form.elements.form.value;
    var error = form.querySelector(".form-error");
    var errorText = error && error.querySelector("span");
    var errorDefault = errorText ? errorText.innerHTML : "";     // our own markup: the text with the e-mail link
    var button = form.querySelector('button[type="submit"]');
    var label = button.textContent;
    var file = form.querySelector('input[type="file"]');
    var maxBytes = Number(form.getAttribute("data-max-upload") || 0);

    if (file) {
      var clear = form.querySelector(".file-box__clear");
      var update = function () {
        var chosen = file.files && file.files[0];
        if (clear) clear.hidden = !chosen;
        var tooBig = chosen && maxBytes && chosen.size > maxBytes;
        file.setCustomValidity(tooBig ? form.getAttribute("data-too-big") || "" : "");
        if (tooBig) file.reportValidity();
      };
      file.addEventListener("change", update);
      if (clear) {
        clear.addEventListener("click", function () {
          file.value = "";
          update();
          file.focus();
        });
      }
      update();
    }

    if (!restore(form, id) && form.elements.subject) {
      var subject = param("subject");
      if (subject) form.elements.subject.value = subject.slice(0, 120);
      /* No autofocus: it would scroll the page and drop screen readers into
         the middle of the form. The filled field is enough. */
    }

    function done() {
      button.disabled = false;
      button.textContent = label;
    }

    function showError(result, status) {
      if (!error) return;
      /* the server's own words for a wrong entry ("Last name is missing");
         for anything else the default text, which names the e-mail address */
      if (result.message && status >= 400 && status < 500) errorText.textContent = result.message;
      else errorText.innerHTML = errorDefault;
      if (result.detail) {            // sent only while 'debug' => true in mail-config.php
        errorText.appendChild(document.createElement("br"));
        var small = document.createElement("small");
        small.textContent = result.detail;
        errorText.appendChild(small);
      }
      error.hidden = false;
      error.scrollIntoView({ block: "nearest" });
    }

    form.addEventListener("submit", function (event) {
      if (!window.fetch || !window.FormData) return;          // a normal form post
      event.preventDefault();
      if (error) error.hidden = true;
      button.disabled = true;
      button.textContent = form.getAttribute("data-sending") || label;
      fetch(form.action, { method: "POST", body: new FormData(form), headers: { Accept: "application/json" } })
        .then(function (response) {
          return response.json()
            .catch(function () {
              if (window.console) console.error("Form: send-mail.php did not answer with JSON (HTTP " + response.status + ")");
              return {};
            })
            .then(function (result) {
              if (response.ok && result.ok) {
                save(form, id);
                location.href = result.redirect || "email-sent.html";
                return;
              }
              showError(result, response.status);
              done();
            });
        })
        .catch(function () {                                     // no connection, or opened from disk
          showError({}, 0);
          done();
        });
    });
  }

  Array.prototype.forEach.call(document.querySelectorAll("form.js-mail-form"), setup);

  /* email-sent.html: "To edit your E-Mail click here" leads back to the form that was sent */
  var link = document.getElementById("editEmailLink");
  var last = link && readLast();
  if (last && PAGES[last.form]) link.href = PAGES[last.form] + "?edit=1";
})();
