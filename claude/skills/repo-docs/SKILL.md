---
name: repo-docs
description: Write or refresh a repository's engineering documentation set in the house style (README index + docs/ folder of numbered, code-verified topic docs, glossary, known issues, diagrams). Run only when the user invokes /repo-docs.
disable-model-invocation: true
argument-hint: "[optional: one doc name to write or refresh, e.g. architecture]"
---

# Repo docs

Turn the current repository into the house documentation set. The reference implementation is `~/Code/work/litmore/file-label-pro` (`README.md` + `docs/`). If that path exists, skim two of its docs before writing so the tone matches.

If `$ARGUMENTS` names one doc, write or refresh only that doc and update the README index and glossary to match. Otherwise do the whole set.

## Ground rules

- **Everything is read from the code, not guessed.** Every claim, path, env var, route and table must be checked in the repo. Run the commands you document (install, dev, test) where it is safe; say "not verified" when you could not.
- **Trust the code over comments and old docs.** When they disagree, document the code and log the disagreement in `known-issues.md`.
- **Do not fix anything you find.** Odd behaviour goes in Known issues as a question, not into a commit.
- **Keep existing docs.** Docs that predate the set stay where they are and get listed in the README's "predate this set" table. Never delete or rewrite them unasked.
- Plain, direct prose. No em dashes. No marketing tone. Short paragraphs, tables wherever something is a list of things with attributes.
- Links are relative markdown links to real files, written from the doc's own folder (`../app/lib/x.ts`), and code identifiers are in backticks.

## The set

Create only the docs the repo actually needs; a CLI with no database gets no `data-model.md`. Core docs (almost always):

| File | Covers |
| ---- | ------ |
| `README.md` (root) | One-line what-it-is, one paragraph on how it's split, "Start here" reading order, Documentation table |
| `docs/product-overview.md` | Problem, who uses it (table), core loop, feature map, user journey, how it's split. Stays above the code |
| `docs/getting-started.md` | Prerequisites table, clone to running, what works with how much config, scripts, configuration reference (every env var), tests/lint/typecheck, known local limitations, first-week checklist |
| `docs/architecture.md` | System context (external systems table: System / Used for / Where in code / When absent), containers, layering, route map, key request flows, cross-cutting concerns, design decisions and rationale |
| `docs/conventions.md` | Habits inferred from code and git history: layout and naming table (Thing / Convention / Example), where logic lives, tests, comments, commit and branch style |
| `docs/glossary.md` | Every domain term, alphabetical, grouped `## A to F` etc. `**Term.** One or two sentences. See [Doc](doc.md).` |
| `docs/known-issues.md` | Numbered tables (# / Observation / Where to look) under: Possible bugs, Configuration that disagrees with itself, Dead or unwired code, Stale comments and documents, Product and policy questions. Numbers run continuously across sections |

Then one **domain doc per major subsystem** (e.g. `data-model.md`, `accounts-and-billing.md`, `print-service.md`, the core engine). Kebab-case filenames named for the subject, not the folder.

## Every doc's shape

```markdown
# <Title>

<One paragraph: what this document explains and its scope. Say what is out of scope and where it lives.>

**Who this is for:** <the reader and what they need to do>. <What it assumes they know.>

## Contents

1. [Section](#1-section)
...

---

## 1. Section
...

## N-2. Where to look when

| Symptom or task | Start here |
| --------------- | ---------- |

## N-1. Gotchas

- **Bold one-line rule.** Why, with the evidence.

## N. Related documents

- [Doc](doc.md): one clause on what it adds.

Last verified against commit <short sha>.
```

- Number the sections (`## 1. Orientation`) in long docs; short reference docs (glossary, known issues, data model) may use unnumbered sections.
- Open the first section with an orientation: the end-to-end path in a numbered list, then "N design rules explain most of the code" as bold-led bullets.
- "Where to look when" and "Gotchas" belong in every domain doc and in architecture. Gotchas are things that bite people, not a feature list.
- Footer is always `Last verified against commit <sha>.` using `git rev-parse --short HEAD` at the time of writing.

## Diagrams

- Put images in `docs/diagrams/<name>.png` and their editable sources in `docs/diagrams/src/<name>.excalidraw`.
- Embed as `![Alt](diagrams/name.png)` followed by a one-line italic caption saying what the picture shows and leaves out.
- Good candidates: system context, containers, data model (ER), one diagram per non-obvious flow or decision tree. Skip diagrams that only restate a list.
- Use the Excalidraw tools if available to build and export them. If not, write the doc without the image and list the missing diagrams in your final report; do not leave broken image links.

## Process

1. Survey: README, package/build files, folder tree, entry points, routes, schema, env files, CI config (read only), existing docs, `git log --oneline | head -50`.
2. Decide the doc list and tell the user in two or three lines before writing.
3. Write the domain docs first, collecting terms for the glossary and oddities for known issues as you go. Use subagents in parallel for independent domain docs when the repo is large, giving each this file's path and its subsystem.
4. Write architecture, getting started, conventions, product overview, then glossary and known issues, then the README index last.
5. Check: every relative link resolves (`grep -o '](\.\./[^)]*)'` and test each path), every doc has the footer, every doc is in the README table.
6. Report: docs written, diagrams missing, anything you could not verify, and the count of known issues logged. Do not commit unless asked.
