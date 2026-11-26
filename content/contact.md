---
# Contact page. Sources: Build A contact.html (title, routes, form), Build A impressum.html (address).
# Fields: send-mail.php form "contact".
title: Contact – SynBioTeam Stuttgart
description: Contact the SynBio Team of the University of Stuttgart.
statement: Contact us
lede: "Write to us about the team, our projects, a collaboration or joining."   # Hung, 2026-11-26 (questionnaire 21)
jump: { label: To the form, href: "#message" }
tabs:
  routes:  { name: Who you are, meta: "" }
  message: { name: Message, meta: "" }
routes:
  heading: Two ways in
  items:
    - kicker: For contributors
      term: Support our research
      text: "As a student team, every iGEM project depends on partners from industry and research. If you would like to support our work, fill out our contributor form and we will get back to you with more information. [VERIFY: wording, \"sponsoring\" replaced]"
      link: { label: Become a contributor, href: contributors.html }  # FUSION FQ7; page renamed in round 5
    - kicker: For students
      term: Join the team
      text: You study at the University of Stuttgart and want to try out your own ideas in synthetic biology? We are looking for motivated students from all STEM fields.
      link: { label: How to join, href: join.html }
message:
  heading: Send a message
  privacy: We only use your details to answer your message. See our privacy policy.
  notice: Your entries are filled in again. Please correct your e-mail address and send the message once more.
  button: Send message
  form: contact
  upload: false
  fields:
    - { name: name,    label: Name,    type: text,  max: 100, autocomplete: name, required: true }
    - { name: email,   label: E-mail,  type: email, max: 254, autocomplete: email, required: true }
    - { name: subject, label: Subject, type: text,  max: 150, required: true }
    - { name: message, label: Message, type: textarea, max: 5000, required: true }
---
