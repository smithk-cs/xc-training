# Prompt for the next work session

Paste everything below the line into a new Claude Code session.

---

Working on the XC Training app (repo smithk-cs/xc-training, live at jesuitxc.org). Read CLAUDE.md first. Please do
these in order, testing each and deploying in batches:

1. **Dependency updates:** test and, if all tests pass, merge the two open Dependabot pull requests (#21 Python
   packages, #25 npm packages). If one breaks something, tell me what and leave it open.

2. **Season wrap-up page:** add an admin-only page (in the Admin menu) that walks through the yearly changeover as a
   checklist, with each step linking to or doing the work:
   - graduate this year's seniors to alumni
   - set next school year's season dates (summer, cross country, winter, track)
   - send new athletes their page links (only those not sent yet)
   - set up the summer mileage challenge with the summer dates

   Show which steps are already done.

3. **Track season:** add support for track, if it fits the existing season logic:
   - track time trials and race results at 800 m, 1600 m and 3200 m
   - track-season bests on athlete pages
   - track results counting toward VDOT the same way cross country does

   Show me a short plan before building it.

4. **xcstats history import:** I'll paste saved xcstats pages for the remaining 2023 meets and earlier seasons. Build
   CSV files in the existing race results import format so I can upload them on the Races page. Real student names
   stay out of the repo: work in the scratchpad only. Wait for my pastes before starting.

5. **Strength and mobility routines:** I'll upload my exercises and programs (files or text). Add them like the Form
   drills pages: a coaches' library, routines assigned by group or phase, athletes see theirs and tick them off. Ask
   me for the files when you get here.

Keep replies short, skip screenshots for small changes, and tell me when each deploy is live.
