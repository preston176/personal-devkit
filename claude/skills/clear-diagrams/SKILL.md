---
name: clear-diagrams
description: Draw clear, non-generic diagrams in Preston's house style (maroon outlines, numbered step badges on arrows, short plain-language labels) as PNG + SVG. Covers overview/architecture diagrams, sequence diagrams and yes/no flowcharts. Use whenever a diagram, flow chart, sequence diagram, process map, swimlane or "how it works" picture is needed for a doc (docx, PDF, slides), an HTML page or a README, or when the user asks for diagrams "like the good one" or "not slop". Prefer this over Mermaid or ASCII when the result will be read by people.
---

# Clear diagrams

One look, every time: white rounded boxes with maroon outlines, a bold maroon title and a gray one-line
subtitle in each box, right-angle arrows, a numbered maroon badge on each arrow, and a short lowercase
label beside it. The numbers match a numbered list in the surrounding text.

Reference renders: `examples/overview.png`, `examples/sequence.png`, `examples/flowchart.png`.
Look at the one matching your diagram type before you draw.

## Tools

`scripts/diagram.py` (Python 3, stdlib only; PNG export uses the installed Google Chrome, headless):

```python
import sys; sys.path.insert(0, "<this skill dir>/scripts")
from diagram import Canvas, sequence, chain, decision_chain, render
render(canvas, "out/figure.png")   # writes figure.png (3x, crisp) and figure.svg
```

| Diagram | Use for | Builder |
|---|---|---|
| Overview | who/what is involved and who talks to whom | `Canvas` freeform; copy `examples/overview.py` |
| Sequence | the order things happen over time, between 3–7 parties | `sequence(lanes, steps)`, numbers automatically |
| Flowchart | a whole process: steps and yes/no checks in one straight line, side exits for "yes" | `chain(nodes)` (see its docstring); `decision_chain(...)` for checks-then-outcome |

Do not use Mermaid for these: its automatic layout zigzags, drifts and cannot hold this style.
For anything the builders don't cover, draw with `Canvas` primitives (`box`, `inner`, `diamond`,
`arrow`, `badge`, `text`, `band`) on a grid.

## Style rules

- **Box kinds** (`kind=`): `person` = filled pink, people and outside parties; `system` = pale panel,
  the thing being explained (put its parts inside with `inner`); `store` = white, databases, inboxes,
  other tools; `quiet` = gray outline, a "nothing happens / skip" outcome.
- **Every box**: title of 1–3 words, subtitle of at most 2 short lines saying what it is in plain words.
- **Arrows**: right angles only, never diagonal or curved. Solid = an action. Dashed = a reply, or
  something that happens later or only sometimes.
- **Badges**: one per arrow, in the order things happen, placed on the arrow's line, never touching a
  label or a box edge. If the text has a numbered list, the numbers must match one to one.
- **Labels**: lowercase verb phrases, 2–5 words ("posts the alert", "is this a contact?"). Wrap longer
  ones onto 2–3 lines. Put a label beside its arrow, on the side with free space.
- **Palette** is fixed: maroon `#7B1E2B`, fills `#F6E9EA` / `#FBF8F7`, text `#1F1F1F` / `#4A4A4A`,
  lines `#3A3A3A`, quiet `#D9D9D9`. Font Arial. No other colours, no gradients, shadows, icons or emoji.
- **Size**: 5–8 boxes per overview, at most 7 lanes and about 15 steps per sequence, at most 6 checks
  per flowchart. If it's bigger, split it into two figures.
- **Audience**: name things the way the reader does ("Teams channel", not "Bot Framework connector").
  For a non-technical reader: no code, endpoints, table names or acronyms.

## Layout method (overview diagrams)

1. List the parties and the numbered steps in words first. The diagram follows the list.
2. Place boxes on a grid (e.g. 3 columns x 2 rows): the system in the middle, people on top, stores below.
3. Route each arrow edge to edge with at most two bends. Arrows must not cross boxes or each other.
4. Put the badge on the longest straight segment, then the label beside it, on the side away from other lines.
5. Route a later or conditional step (dashed) around the outside, e.g. over the top.

## Checklist before you hand it over (always open the PNG and look)

- [ ] No text overlaps another text, a badge, a line or a box edge
- [ ] Nothing is cropped; the canvas fits the content without a big empty margin (trim `Canvas(w, h)`)
- [ ] Badge numbers run 1..n with no gaps and match the numbered list in the text
- [ ] Every arrow has a label, unless the boxes it joins already make the step obvious
- [ ] It reads at its printed size: in a Word page (6.5" wide = 624px) the smallest text should still be
      about 7pt, so a 980px-wide canvas prints at full width, and a tall one must be narrowed instead of shrunk
- [ ] Dashed is used only for replies or later/conditional steps

## Putting it in documents

- **docx**: insert the PNG with `ImageRun`, width 624px for a full-width figure (`height = 624 * h / w`),
  keep the image paragraph `keepNext` with its caption, and follow it with a numbered list whose numbers
  match the badges. Check the real page breaks by exporting a PDF and looking at the pages.
- **HTML / Markdown**: inline the SVG (it is plain, self-contained SVG) or link the PNG.
