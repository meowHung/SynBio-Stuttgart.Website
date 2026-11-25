---
# Join page. Sources: Build A join.html (headline, form, intro line), Build A contact.html (lede),
# Build A about.html (two answers). Fields: send-mail.php form "join", without birthday and
# registration number (FUSION Q5; send-mail.php change planned in docs/TECH.md §3).
title: Join the team – SynBioTeam Stuttgart
description: How students of the University of Stuttgart can join the SynBio Team.
statement: Student at the University of Stuttgart? Join our research group!     # Build A; "!" kept by decision (ANTIPATTERNS §8)
lede: You study at the University of Stuttgart and want to try out your own ideas in synthetic biology? We are looking for motivated students from all STEM fields.
jump: { label: To the application, href: "#apply" }
tabs:
  faq:   { name: Questions, meta: "{faq_count} questions" }
  apply: { name: Apply, meta: "" }
faq:
  heading: Questions before you apply
  items:
    - q: Who can join?
      a: Students of the University of Stuttgart from all STEM fields. We are Bachelor's and Master's students, and the team works in several areas at once, so you do not have to be a lab person to take part.
    - q: Do I need lab experience?
      a: "[GAP: what the team expects of beginners]"
    - q: Do I have to work in the lab?
      a: No. Besides lab work there is modeling, funding, outreach, expert interviews and design, and many members work in more than one area.
    - q: When does the next cycle start?
      a: "[GAP: when recruiting happens and when a project cycle starts]"
    - q: How much time does it take?
      a: "[GAP: hours per week, and how that changes over the season]"
    - q: What happens after I apply?
      a: "[GAP: for example a reply within X days, then a meeting with the team]"
    - q: Do I get credits for it?
      a: "[GAP: whether the work can count towards a study programme]"
apply:
  heading: Your application
  intro: "To apply for the research group, fill out this form or contact us by e-mail: {email}"
  privacy: We only use your details to answer you. See our privacy policy.
  notice: Your entries are filled in again. Please correct your e-mail address and send the form once more (attach your file again if you added one).
  button: Send application
  form: join
  upload: true
  fields:
    - { name: first_name, label: First name, type: text, max: 60, autocomplete: given-name, required: true }
    - { name: last_name,  label: Last name,  type: text, max: 60, autocomplete: family-name, required: true }
    - { name: major_term, label: Study programme and semester, type: text, max: 100, required: true, hint: "For example: Technical Biology, 3rd semester" }
    - { name: email,      label: E-mail, type: email, max: 254, autocomplete: email, required: true }
    - { name: message,    label: "Why do you want to join?", type: textarea, max: 5000, required: true }
    - { name: attachment, label: Additional file, type: file, hint: "PDF, Word, OpenDocument, text, JPG or PNG, up to 10 MB." }
---
