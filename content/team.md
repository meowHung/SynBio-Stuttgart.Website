---
# Team page (subpage of About). Members, professors and advisors: data/team.yml and data/team/.
# V6 compares B's full grid (five frames and the table) with one frame and no table.
title: Team – SynBioTeam Stuttgart
description: The current SynBio Team of the University of Stuttgart.
eyebrow: [brobiotics, iGEM 2027]
statement: The team behind brobiotics.      # Build B [VERIFY]
lede: We are Bachelor's and Master's students who organized ourselves into a team, advised by professors, PhD students and former team members in our weekly meetings.
note: ""          # a [GAP]/[Placeholder] line under the lede; empty = no line (the members are real since 2026-11-26)
tabs:
  members:  { name: Members,  meta: "{member_count} people" }
  areas:    { name: Areas,    meta: "{area_count} areas" }
  professors: { name: Professors, meta: "{professor_count} professors" }
  advisors: { name: Instructors, meta: "" }     # the advisors of data/team.yml are called instructors (Hung, 2026-12-01)
members:
  heading: Who is in the team
  text: Many of us work in more than one area. The areas are listed with each person.
areas:
  heading: Who works where
  caption: Areas per person. A filled cell means the person works in that area.
professors:
  heading: Professors
  text: "The team is supported by three professors from the Institutes of Biochemical Engineering, Biomedical Genetics and Biomaterials and Biomolecular Systems, who give us lab space, equipment and scientific advice."   # Hung, 2026-12-01
advisors:
  heading: Instructors
  text: "PhD students and former team members advise us in our weekly meetings, on lab work, planning and the iGEM competition."   # Hung, 2026-12-01
---
