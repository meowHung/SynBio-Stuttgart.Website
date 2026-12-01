---
# Contributor page (was sponsor.html; the team cannot accept sponsoring, 2026-11-18). Sources: Build A contact.html (heading, lede), Build A sponsor.html (form, "Your logo here?"),
# data/sponsors.yml (unchanged sponsors), Build B (press kit). Fields: send-mail.php form "sponsor".
title: Become a contributor – SynBioTeam Stuttgart
description: How companies, institutions and individuals can contribute to the SynBio Team of the University of Stuttgart.
statement: Support our research.
lede: "As a student team, every iGEM project depends on partners from industry and research. If you would like to support our work, fill out our contributor form and we will get back to you with more information."
jump: { label: To the form, href: "#form" }
tabs:
  offer:   { name: Ways to help, meta: "" }
  form:    { name: Get in touch, meta: "" }
  current: { name: Contributors, meta: "{contributor_count} supporters" }
  press:   { name: Press kit, meta: "{press_count} files" }
offer:
  heading: How you can help
  text: "We would highly appreciate donations: they finance our lab supplies and our participation in the iGEM competition. Contributions in kind, such as materials, software or lab equipment, help us too. We name our contributors on this page, and larger donations may also earn a place on the T-shirts we wear at the iGEM competition. You can get a donation receipt. To donate, contact us by e-mail at {email} or through the form below."   # wording approved in round 6; T-shirt, receipt and how to donate added 2026-12-01 (Hung)
  gap: ""            # a [GAP] line under the text; empty = no line
current_heading: Our contributors
cta: { label: Become a contributor, href: "#form" }     # was A's "Your logo here?", reworded in round 5 (it promised a logo in return)
press:
  heading: Logo, photo and a short text
  text: For posters, articles and your own website. Please use the logo unchanged, credit photos to the SynBio Team Stuttgart, and let us know before you publish.   # Build B; the team read it and wants to be notified before publication (Hung, 2026-12-01)
  items:
    - { label: "Logo, dark on light", file: SynBio_logo.svg, note: "SVG, for light backgrounds" }
    - { label: "Logo, white", file: SynBio_logo_white.svg, note: "SVG, for dark backgrounds" }
    - { label: Team photo 2026, file: SynBio2026_group_photo.jpeg, note: "JPEG, 1600 x 1200" }
    - { label: Short text about the team, file: downloads/about-the-team.txt, note: "Text, short and long version" }
form:
  heading: Get in touch
  intro: "To become a contributor to the research group, fill out this form or contact us by e-mail: {email}"
  privacy: We only use your details to answer you. See our privacy policy.
  notice: Your entries are filled in again. Please correct your e-mail address and send the form once more (attach your file again if you added one).
  button: Send request
  form: sponsor
  upload: true
  fields:
    - { name: first_name, label: First name, type: text, max: 60, autocomplete: given-name, required: true }
    - { name: last_name,  label: Last name,  type: text, max: 60, autocomplete: family-name, required: true }
    - { name: company,    label: Company or organisation, type: text, max: 150, autocomplete: organization, required: true }
    - { name: phone,      label: Phone, type: tel, max: 40, autocomplete: tel }
    - { name: email,      label: E-mail, type: email, max: 254, autocomplete: email, required: true }
    - { name: website,    label: Website, type: text, max: 200, autocomplete: url, inputmode: url }
    - { name: message,    label: "How would you like to support us?", type: textarea, max: 5000, required: true, hint: "Tell us about your company and the kind of support you have in mind: money, materials, software." }
    - { name: attachment, label: Additional file, type: file, hint: "PDF, Word, OpenDocument, text, JPG or PNG, up to 10 MB." }
---
