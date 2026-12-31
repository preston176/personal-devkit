# Global preferences

## Writing style

- Avoid em dashes (—) in prose and generated text. Rephrase with commas, parentheses, colons, or separate sentences instead.

## Git commits and PRs

- Do **not** add AI attribution to git artifacts. Omit any `Co-Authored-By:` trailer naming an AI tool (Claude, Codex, Copilot, Gemini, Cursor, etc.) from commit messages, and omit "🤖 Generated with …" footers from PR bodies. This applies to every repo unless a project-level instruction file (`AGENTS.md`, `CLAUDE.md`, etc.) overrides it.

## Code reuse (MANDATORY)

Duplicated code is a bug. Hard rules:

- **Search before you write.** Grep for an existing function, component, hook, type, constant, query or style that does it (or nearly does). If one almost fits, extend it (add a parameter, split out the shared core) and update its callers; never copy-paste and tweak. One source of truth per concept.
- **Rule of two.** When the same logic would appear in a second place, extract it to where the project already keeps shared code (`utils/`, `lib/`, `hooks/`, services) and call it from both. Fix bugs once in the shared code, after grepping all callers.
- **Don't over-abstract.** No speculative frameworks, options or one-caller wrappers.
- **Report it.** Say what you reused or extracted, and point out pre-existing duplication near your change (consolidate it if in scope).

## No regressions (MANDATORY)

- Keep existing callers and behavior working. Never weaken, skip or delete a test to make it pass, unless I ask.
- Every change handles edge cases: empty/null, zero/negative, boundaries, duplicates, invalid input, failures, and concurrency where relevant.
- **Edge cases before code.** For any non-trivial change (new logic, a flow, state, money, auth, parsing), first reply with a short numbered list of the edge cases and failure modes you will handle, then stop and wait for my OK before writing code. One list covers the whole request, even if it is built in slices. Skip this only for trivial edits (copy, styling, renames, one-line fixes) or when I say "just do it". If no human can answer (subagent, scheduled or non-interactive run), include the list in your summary and proceed. For code changes this rule wins over any "always act, never ask" skill (e.g. auto-execute).
- **Tests from the list.** For changes with real logic, write the tests for the approved (or, unattended, listed) edge cases first, then the code that makes them pass. Not needed for pure layout/styling.
- **Small slices.** Build one feature plus its tests per pass. If a request spans several, say how you'll split it and do them one at a time.
- **Check where tests can't reach.** If the change depends on a real browser, a production build, middleware, or an external service, say so and verify it there (or state that you didn't).
- **Known traps.** If the project's instruction file (CLAUDE.md / AGENTS.md) or memory lists known traps/recurring bugs, check the change against each one before calling it done.
- Verify narrowly: tests for touched files plus type check. Full suite only before commit. Show only failing output.
- State what you did not verify.

## Task tracking

- Keep a `todo.todo` (or any `*.todo`) file at the repo root as a per-project scratchpad for what's done, what's pending, and open blockers. Gitignored by convention (`*.todo` and `todo.todo` in `.gitignore`; add them if missing). Update it as the work progresses so the next session has context without having to re-derive it. Prefer it to inline chat summaries for anything that outlives one conversation.

## Folder-scoped skill packs

Some skill packs load only when the session starts in their folder, so they don't fill every context. If a task falls under one and the session isn't running there, stop and ask whether the user wants to restart in that folder before doing the work. Never reinstall a pack globally.

- Security (bug bounty, pentest, red team, recon, OSINT, vulnerability hunting, `/hunt`, `/recon`): `~/Code/personal/bughunter`

<!-- postman-cli:installation:start -->
Postman CLI is installed on this device, and can be used for API Engineering work.
<!-- postman-cli:installation:end -->
