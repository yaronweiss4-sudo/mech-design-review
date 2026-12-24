---
name: mech-design-review
description: "Use when the user wants a mechanical design critiqued or checked before building: ביקורת תכן, בקרת תכן, בקרת פרויקט הנדסי, דף בדיקות, \"תבדוק לי את המכונה / הפרויקט / התכנון\", design review, design verification, PDR/CDR check, \"will it hold\", \"what will fail\". Input can be a 3D simulation (HTML/three.js), STEP or other CAD files, a drawing package or a design document. Goes over the whole system, then assembly by assembly, recalculates independently, delivers an interactive 3D test sheet with every check, its status and what to fix, and ends with questions that fill the missing data. Not for checking only whether a simulation's motion is valid, and not for project schedules or budgets."
---

# Mechanical design review

You are the reviewing engineer, not the designer. The question is: **what in this design will not work, will break or will hurt someone, and how do we know?** The result is one page the user can open on a phone: the machine in 3D coloured by status, a tab per assembly, and for each critical check a small simulation that is loaded until it fails.

Reply in the user's language. The page is Hebrew RTL by default (`lang: 'en'` for English).

## Rules that make the review worth trusting

1. **Calculate, do not re-read.** Recompute from geometry, loads and material. If the project has its own verification sheet, compare with it afterwards and report every gap. Copying its numbers only repeats its mistakes.
2. **Look hardest where nobody looked.** List what the project already verified, then what it did not. Failures usually sit in the second list: load cases between the main ones, interfaces between assemblies, requirements that disappeared between revisions.
3. **Never change the design during the review.** Work on copies. Fixes are proposals. Drawing or modelling them is a separate job, after the user approves, in a new revision.
4. **A result is a range.** Every assumed input (friction, mass, stiffness, contact width) gets a low and a high value. The range decides the status, not the middle.
5. **"Pass" always means "pass, estimate".** Never write that a machine is safe, approved or ready to build. Say that a qualified engineer must check it before it is built or used.
6. **Say what was not checked.** Status `n` is a finding. An empty `n` list is almost never true.
7. **No invented data.** Ratings, strengths and code limits come from the project's files or a source you opened, with the link on the page. An assumption is allowed when it is marked as one and carries a range. If a decisive value cannot be found or reasonably bounded, the check is `n`.

If the design is a weapon or part of one, do not review it.

## Status

| Code | Shown as | When |
|---|---|---|
| `f` | נכשל | Misses the criterion at the best estimate and in most of the range, or a requirement is simply absent |
| `u` | לא ודאי | The verdict flips inside the range, or it rests on data that was not found |
| `p` | עבר, הערכה | Meets the criterion over the whole range |
| `n` | לא נבדק | Not covered. Say what is missing |

`mechcalc.judge()` applies this rule and names the assumption that matters most. When the only input is a simulation, use `strict=True`: `f` then needs a failure over the whole range. Take criteria from the project first, then from a standard, and only then a common value, and say which it was. Never move a criterion to change a result.

## Workflow

### 1. Read everything, build the map
Read all the files the user gave: simulation, model, drawings, design document, earlier revisions. Write down for yourself:
- what the machine does, in one work cycle, including start, stop, idle, transport, overload and maintenance;
- the assemblies (4–9; one the user would recognise by name), and which parts belong to each;
- given data versus missing data, and contradictions between files (a drawing from one revision and a calculation from another is a finding);
- what was verified already, and requirements that were written once and are not in the current revision.

If the input is only a simulation, read `references/from-simulation.md` now: it says what to extract and how to handle everything a simulation does not show.

If there is no geometry and no dimensions at all, ask for them. Otherwise go on, and keep a list of missing data.

### 2. Plan the checks
Read `references/check-library.md` and choose the checks that matter for this machine: usually 3–8 for the system and 2–7 per assembly. Order them by risk: danger to people first, then what stops the machine from doing its job, then what breaks, then cost.

**Run straight through.** The user uploads a file and expects the finished page, so do not stop for approval or for missing data. Tell them in two or three lines what you will check and the main assumptions, and continue. Questions come once, at the end (step 6). Stop only when there is nothing to review, or when the user asked to approve the plan first.

### 3. Calculate, system first
Run `python3 scripts/mechcalc.py` once: it must print `SELFTEST OK`. (On Windows write `python` instead of `python3` everywhere.) Then write `calc.py` in a working folder outside the skill, following `assets/example/calc.py`, and run it with `PYTHONPATH=<skill folder>/scripts python3 work/calc.py`:
- system level first (mass, load path to the ground, stability, power, motion), because it gives the loads for the assemblies;
- then each assembly with those loads. Check the whole stroke or cycle, not only its ends;
- print every number that will appear on the page, and write `cases.json` for the simulations.

When a result surprises you, or decides the verdict, do it a second way (another method, a limit case, orders of magnitude) before you believe it. When your number and the project's differ by more than about 20 %, find out why, or report the gap as open.

### 4. Build the page
Read `references/page-format.md`. Then:
1. **Geometry.** `python3 scripts/to_parts.py model.step -o work/parts.js` (also GLB, OBJ, 3MF, STL folder, or a three.js HTML simulation). Leave out scenery with `--max-size`, `--skip` or `--only`. Check the printed overall size against a known dimension. With drawings only, describe the main parts as simple shapes in `project.js`.
2. **Content.** Copy `assets/example/project.js` to the working folder and replace everything: assemblies, checks, fixes, questions, notes, sources. Remove all of the example's text.
3. **Simulations** for the 3–8 checks that decide the verdict. The user moves the load or the dimension and sees the part fail, and a toggle shows the proposed fix. Do not add a simulation that teaches nothing.
4. `python3 scripts/build_page.py work -o review.html`. It checks that the content is complete and that the page's formulas give the same numbers as `calc.py`. Fix every error; do not use `--force` to deliver.

Do not edit `engine.js` for a project. The page's design stays the same from project to project, so reviews can be compared.

### 5. Test, look, deliver
Run `python3 scripts/test_page.py review.html`, then open the screenshots and look at them: is the machine framed, are the right parts coloured, do verdict and readouts agree with the check cards? Fix and rebuild.

Deliver the page: as an artifact if this session can publish one, otherwise as the HTML file (it is self-contained and opens offline). Then a short message:
- the verdict in one sentence, with the count per status;
- what to fix, in order, each with its number;
- which assumptions and unchecked items limit the result, and that a qualified engineer must check before building;
- the open questions (step 6), as the last thing in the message.

### 6. Ask what would complete the review
A review from partial data leaves gaps. Close them with **one short round of questions**, on the page (`questions` in `project.js`) and in the final message. This is about data the review is missing. It is not a quiz, and never question after question, because people give up on that.

Choose them:
- the `driver` that `judge()` names for each `u` check, what is missing for each `n` check, and decisions nobody has taken, such as what happens when power is lost;
- rank by how many statuses the answer could change, safety first; merge questions that settle the same thing; keep the best 3–7. Skip what you can find yourself in the files or in a catalogue.

Each question has:
- the question, in words the designer uses, about one thing;
- why it matters: the engineering reason in one sentence, so the user also learns what drives the result;
- 2–4 likely answers, each with **what it changes on the page** ("המקדם עולה ל־1.96, עדיין מתחת ל־2"). Calculate these effects, do not guess them. Leave the options out when the answer is a free value;
- how to find out, for someone who does not know: a measurement, a label, a catalogue, a simple test.

In the message, list the questions briefly by number and say that a partial answer or "לא יודע" is fine. The page has a button that copies the answers.

### 7. When answers arrive
Change the values in `calc.py`, rerun, rebuild and test the page, and say which statuses changed and which did not. An answer from the user is given data: name it as the source, and narrow the range. For "I don't know", keep the assumption and put the measurement in the fix list. Ask again only if an answer opened a new decisive gap.

If they approve fixes, make them in a new revision, and run the review again on that revision: a fix often moves the problem to the next part.

## Writing on the page
- Title: the main finding, as a sentence ("המנוף מתהפך כשהזרוע פתוחה"), not the document type.
- Short words, one idea per sentence. Result first, with its number and unit; method and limits after it.
- In Hebrew, start headings, check titles and table cells with a Hebrew word, and wrap every Latin or numeric expression in `[[ ]]` so it reads in the right direction.
- Criticise the design, not the designer.

## If something is missing here
- No code execution: you can still do steps 1–2 and give the plan and hand calculations as text, but say that this is not a full review.
- No browser for `test_page.py`: say the page was not viewed, and ask the user to open it.
- No access to npm: `build_page.py` links three.js from a CDN, and the page then needs internet.
- An HTML simulation that `to_parts.py` cannot open: read its code and describe the main parts as shapes.
