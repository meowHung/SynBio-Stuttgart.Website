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
      a: Not to join the team. To work in the lab, you need to study a biology-related subject and be at least in the third semester of your Bachelor's.   # Hung, 2026-11-26
    - q: Do I have to work in the lab?
      a: No. Besides lab work there is modeling, IT, funding, outreach, organisation and design, and many members work in more than one area.   # areas as in data/team.yml (2026-11-26)
    - q: When does the next cycle start?
      a: Probably around November 2027. That is when we plan to start a new project and put the new team together.   # Hung, 2026-11-26: not fixed yet
    - q: How much time does it take?
      a: "A lot: expect about 10 hours a week, sometimes more, depending on where the project stands."   # Hung, 2026-11-26
    - q: What happens after I apply?
      a: We read your message and your CV, if you attached one. Then we invite you to an interview, and afterwards we take some time to decide whether you fit into the team.   # Hung, 2026-11-26
    - q: Do I get credits for it?
      a: You can earn 6 ECTS credits, but they are optional and have to be earned through real work. Ask the manager of your study programme whether the credits count for you. We are looking for people who join for the project, not for the credits, and who stay involved after they have earned them.   # Hung, 2026-11-26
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
