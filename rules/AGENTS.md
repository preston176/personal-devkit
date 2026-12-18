# Global preferences

## Writing style

- Avoid em dashes (—) in prose and generated text. Rephrase with commas, parentheses, colons, or separate sentences instead.

## Git commits and PRs

- Do **not** add AI attribution to git artifacts. Omit any `Co-Authored-By:` trailer naming an AI tool (Claude, Codex, Copilot, Gemini, Cursor, etc.) from commit messages, and omit "🤖 Generated with …" footers from PR bodies. This applies to every repo unless a project-level instruction file (`AGENTS.md`, `CLAUDE.md`, etc.) overrides it.

## Code reuse (MANDATORY)

Duplicated code is a bug. Treat these as hard rules, not suggestions:

- **Search before you write.** Before adding any function, component, hook, type, constant, query, or style, grep the codebase for something that already does it (or nearly does). If it exists, use it.
- **Extend, don't copy.** If existing code almost fits, extend or generalize it (add a parameter, split out the shared core) and update its callers. Never copy-paste it and tweak the copy.
- **No parallel implementations.** One source of truth per concept: one validator, one API client, one formatter, one type definition, one set of constants. Derive variants from it instead of redefining them.
- **Rule of two.** The moment the same logic would appear in a second place, extract it into a shared helper/module and make both places call it.
- **Fix bugs at the source.** Fix the shared code once, not each call site. Grep all callers first.
- **Put shared code where the project already keeps it** (its existing `utils/`, `lib/`, `hooks/`, `components/ui/`, services, etc.). Follow the existing structure; don't invent a new layer.
- **Don't over-abstract.** Reuse means removing real duplication, not building speculative frameworks, config options, or wrappers for one caller.
- **Report it.** When you finish, say what you reused or extracted. If you find pre-existing duplication near your change, point it out (and consolidate it if it's in scope).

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

## Library docs (Context7)

When the Context7 MCP server is available, use it to fetch current documentation whenever the task involves a library, framework, SDK, API, CLI tool, or cloud service, even well-known ones. This covers API syntax, configuration, version migration, library-specific debugging, setup, and CLI usage. Use it even when you think you know the answer, since training data may be out of date. Prefer it over web search for library docs.

Do not use it for refactoring, writing scripts from scratch, debugging business logic, code review, or general programming concepts.

1. Start with `resolve-library-id` (library name + the question), unless an exact `/org/project` ID is given.
2. Pick the best match by exact name, description relevance, snippet count, source reputation (High/Medium) and benchmark score. Retry with alternate names if results look wrong. Use version-specific IDs when a version is mentioned.
3. Call `query-docs` with that ID and the full question, one concept per call. Split multi-concept questions into separate calls unless the question is about how they interact.
4. Answer from the fetched docs.

<!-- postman-cli:installation:start -->
Postman CLI is installed on this device, and can be used for API Engineering work.
<!-- postman-cli:installation:end -->
