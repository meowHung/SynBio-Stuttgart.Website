---
# About us (docs/DESIGN.md §12). A's order: who we are, what we do,
# University of Stuttgart, day-to-day life in the lab; then the way to the team page.
# V3 and V5 decided 2026-11-18: A's photo sets and all six areas of work.
title: About us – SynBioTeam Stuttgart
description: Who the SynBio Team of the University of Stuttgart is, what it does, where it works and which university it belongs to.

heading: Who are we? What are we striving for?        # Build A about.html, sentence case
text:                                                 # Build A about.html
  - The SynBio Team gives students the opportunity to carry out their own research project.
  - We are Bachelor's and Master's students who organized ourselves into a team, advised by professors, PhD students and former team members in our weekly meetings.
  - The team first went public in 2017, with the iGEM project Light up the Pipe, and today has around 30 members.   # Hung, 2026-11-26 (questionnaire 1)
programmes_label: Our study programmes
programmes: [Technical Biology, Biochemistry, Chemical & Bioengineering]   # "Synthetic Biology" is not a programme (FUSION Q16)
synbio_line: "Whatever you study, in the team you can engage in synthetic biology. [VERIFY: wording, written from FUSION Q16]"
gaps: []
photo:
  file: SynBio2026_group_photo.jpeg
  width: 1600
  height: 1200
  alt: The SynBio Team 2026 in front of a science-themed mural, some seated on a pink sofa
  caption: "[GAP: occasion and place], 2026"
  credit: "Photo: SynBio Team Stuttgart"
contact_link: { label: Contact, href: contact.html }

tabs:
  what:   { name: Work,       meta: "{what_count} areas" }
  campus: { name: University, meta: "Founded 1829" }
  lab:    { name: Lab,        meta: "{lab_count} photos" }
  people: { name: People,     meta: "{member_count} people" }

what_heading: What we do
what:                                                 # Build A about.html
  - term: Lab work
    icon: flask
    text: We develop our concepts and run experiments at the Institute of Biomedical Genetics, collaborating with other institutes on materials, expertise and lab space.   # institute: FUSION Q26
  - term: Modeling
    icon: model
    text: We model our synthetic systems in Python to improve our wet-lab experiments.
  - term: Funding
    icon: funding
    text: We reach out to contributors to fund our project, materials and equipment.
  - term: Outreach
    icon: outreach
    text: "School visits, SRCSB Day, Science Day and exchange with other student teams. [VERIFY: is Science Day the Tag der Wissenschaft?]"
  - term: Expert interviews
    icon: interview
    text: We talk to experts in our field and use their insights to improve our project.
  - term: Design
    icon: design
    text: Our own logos, colour schemes and visual identity, for presentations and this website.
goal: "Our goal: refine our project and compete with it at iGEM."
goal_link: { label: "What is iGEM?", href: igem.html }

campus_heading: University of Stuttgart
campus_text: The University of Stuttgart, founded in 1829, has around 24,000 students. Its vision of “Intelligent systems for a sustainable society” and its distinctive “Stuttgart Way” stand for consistent interdisciplinary networking of complementary specialist disciplines as well as integrating engineering, science, humanities and social studies.
campus_link: { label: uni-stuttgart.de, href: "https://www.uni-stuttgart.de/en/" }
campus_photos:                                        # Build A about.html (alt texts and credits)
  - { file: photos/campus-stadtmitte-k1-k2.jpg, width: 1280, height: 852, alt: Campus Stadtmitte with the K1 and K2 towers in autumn, caption: Campus Stadtmitte, credit: "© University of Stuttgart / Uli Regenscheit" }
  - { file: photos/campus-stadtmitte-research-pavilion.jpg, width: 1280, height: 853, alt: "Students at Campus Stadtmitte next to the ICD/ITKE Research Pavilion 2014–15", caption: Research pavilion, Campus Stadtmitte, credit: "© University of Stuttgart / Uli Regenscheit" }
  - { file: photos/campus-vaihingen-informatik.jpg, width: 1600, height: 1067, alt: "Students outside the computer science building on Universitätsstraße, Campus Vaihingen", caption: Computer science building, credit: "© University of Stuttgart" }
  - { file: photos/campus-vaihingen-pfaffenwaldring.jpg, width: 1600, height: 1067, alt: University buildings at Pfaffenwaldring, Campus Vaihingen, caption: Pfaffenwaldring, Campus Vaihingen, credit: "© University of Stuttgart / Uli Regenscheit" }
  - { file: photos/campus-vaihingen-from-above.jpg, width: 1600, height: 1067, alt: View over Campus Vaihingen from above, caption: Campus Vaihingen, credit: "© University of Stuttgart / Uli Regenscheit" }

lab_heading: Some insight into our day-to-day life    # Build A about.html, sentence case
lab_photos:                                           # Build A about.html; the first is framed
  - { file: photos/pipetting_into_tecan.jpeg, width: 1600, height: 1200, alt: Team member pipetting samples into the Tecan plate reader, caption: "[VERIFY: Pipetting samples into the plate reader]", credit: "Photo: SynBio Team Stuttgart" }
  - { file: photos/lab_rightside.jpeg, width: 1600, height: 1200, alt: Right side of our student lab, caption: "[VERIFY: which lab and bench]", credit: "Photo: SynBio Team Stuttgart" }
  - { file: photos/pipetting_in_schottflask.jpeg, width: 1600, height: 1200, alt: Team member pipetting into a Schott flask, caption: "[VERIFY: Preparing a medium in a glass bottle]", credit: "Photo: SynBio Team Stuttgart" }
  - { file: photos/lab_leftside.jpeg, width: 1600, height: 1200, alt: Left side of our student lab, caption: "[VERIFY: caption]", credit: "Photo: SynBio Team Stuttgart" }
  - { file: photos/students_pointing_at_monitor.jpeg, width: 1200, height: 1600, alt: Students pointing at results on a monitor, caption: "[VERIFY: In the lab, year]", credit: "Photo: SynBio Team Stuttgart" }

people_heading: Who is in the team
people_text: "The current team, the areas each person works in, and the advisors. [VERIFY: Build B wording]"
people_preview: 4                                       # portraits shown here; all of them on the team page
people_link: { label: Meet the team, href: team.html }
---
