# Skills reference

Skills are reusable instruction packs that Claude Code (and other agent runtimes that read the same format) load on demand. Each one lives under `~/.claude/skills/<name>/SKILL.md` with frontmatter that tells the agent **when** to fire it. You don't invoke them by name in normal use — the agent picks them up automatically based on what you're working on. The list below is the set I have installed; treat it as a tour of what's possible, not a menu to memorize.

If you want to add one I don't have, run `find-skills` inside Claude Code and ask for what you need — the marketplace search lives behind that skill.

---

## Authentication & user management — Clerk family

The most-used family. One router skill (`clerk`) dispatches into framework-specific patterns so the agent only loads what's relevant to the file you're editing.

| Skill | What it does |
|---|---|
| `clerk` | Router. Picks the right sub-skill based on whether you're in Next.js, React, Vue, Astro, Expo, etc. Start here whenever you say "add auth." |
| `clerk-setup` | Walks the official quickstart for any project: install package, wrap with `<ClerkProvider>`, add middleware, drop in sign-in. |
| `clerk-nextjs-patterns` | Middleware, Server Actions, route handlers, App Router caching — Next-specific patterns that don't transfer to other frameworks. |
| `clerk-react-patterns` | Vite / CRA SPAs: `ClerkProvider`, `useAuth` / `useUser` / `useClerk`, React Router protected routes, custom sign-in forms. |
| `clerk-react-router-patterns` | React Router v7: `rootAuthLoader`, `getAuth` in loaders, `clerkMiddleware`, SSR user data. |
| `clerk-vue-patterns` | Vue 3 composables (`useAuth`, `useUser`, etc.), Vue Router guards, Pinia store integration. |
| `clerk-nuxt-patterns` | Nuxt 3 with `@clerk/nuxt`: middleware, composables, server API routes, SSR. |
| `clerk-astro-patterns` | Astro middleware, SSR pages, island components, API routes, static vs SSR rendering. |
| `clerk-tanstack-patterns` | TanStack Start: `createServerFn`, `beforeLoad` guards, loaders, Vinxi server. |
| `clerk-expo` | Expo / React Native: `SecureStore` token cache, OAuth deep linking, Expo Router protected routes. |
| `clerk-swift` | Native iOS via `ClerkKit` / `ClerkKitUI`. Prebuilt `AuthView` or custom flows. Not for React Native. |
| `clerk-android` | Native Android via `clerk-android` + Jetpack Compose. Prebuilt `AuthView` / `UserButton` or API-driven flows. Not for React Native. |
| `clerk-chrome-extension-patterns` | Chrome extensions: popup / sidepanel setup, `syncHost` for OAuth via web app, `createClerkClient` for service workers, stable CRX IDs. |
| `clerk-custom-ui` | Custom sign-in/sign-up flows with the headless hooks; theming, colors, fonts, CSS overrides. |
| `clerk-orgs` | B2B multi-tenant: org switching, role-based access, verified domains, enterprise SSO. |
| `clerk-billing` | Subscriptions via Clerk Billing: `PricingTable`, checkout drawer, seat-limit plans, `has()` for feature gating, billing webhooks. |
| `clerk-webhooks` | `verifyWebhook` patterns. Handle user / session / org / billing / payment events for DB sync, notifications, integrations. |
| `clerk-backend-api` | REST API explorer for Clerk Backend. Browse tags, inspect schemas, execute authenticated requests — list users, manage orgs, anything the API supports. |
| `clerk-testing` | E2E tests with Playwright or Cypress against Clerk auth flows. |

**When to install only a subset:** if you only build Next.js apps, you only need `clerk` + `clerk-setup` + `clerk-nextjs-patterns` + whichever of `clerk-orgs` / `clerk-billing` / `clerk-webhooks` you actually use.

---

## Vercel, React, Next.js performance

| Skill | What it does |
|---|---|
| `deploy-to-vercel` | Deploys an app to Vercel and hands you back a link. Fires on phrases like "deploy my app," "push this live," "create a preview deployment." |
| `vercel-cli-with-tokens` | Same, but token-based instead of interactive login. Use in CI or when you don't want a browser to pop. |
| `vercel-react-best-practices` | Vercel Engineering's React + Next perf guidelines. Loads when writing / reviewing / refactoring React or Next code. |
| `vercel-composition-patterns` | Compound components, render props, context providers, React 19 API changes. Loads when you're designing a reusable component API. |
| `vercel-react-view-transitions` | React's View Transition API: `<ViewTransition>`, `addTransitionType`, CSS view transition pseudo-elements. Page transitions, shared element animations, list reorder, directional nav. |
| `vercel-react-native-skills` | React Native + Expo: list perf, animations, native modules. |

---

## Code intelligence & quality

| Skill | What it does |
|---|---|
| `fallow` | Static + runtime code-health analyzer for JS/TS. Reports quality, PR risk, unused files/exports/deps, duplication, circular deps, complexity hotspots, architecture boundary violations, feature flags, security candidates. 118 framework plugins, zero config, sub-second static analysis. Optional runtime mode merges production execution data. |
| `code-structure` | Fires when multiple workflows duplicate the same operational logic, or when deciding what belongs in actions vs shared services. Refactoring-focused. Source: [github.com/michaelshimeles/rstack](https://github.com/michaelshimeles/rstack/tree/main/code-structure). |
| `simplify` | Reviews changed code for reuse, quality, efficiency. Fixes issues it finds. |
| `review` | Reviews a pull request. |
| `security-review` | Security review of pending changes on the current branch. |
| `reverse-engineer-anything` | REA investigation playbook: routes a target (native binary, managed .NET, Electron/ASAR, APK, firmware, WASM, PE/ELF metadata, packet/HAR captures, live browser or Electron pages) to the right REA MCP tool, then works summary-first and keeps observations, inferences and unknowns separate with Evidence IDs. Also builds AgentEnv bundles of web apps. Fires when a question depends on a shipped binary or package, decompilation, or runtime evidence; skips plain source repos. Instructions only: the REA MCP server and engines (Ghidra, JADX, Binwalk, ...) need `npx rea-agents@latest setup` and their own installs. Source: [github.com/morluto/rea](https://github.com/morluto/rea/tree/main/.agents/skills/reverse-engineer-anything). |
| `reverse-engineering` | Binary analysis reference: setup notes for the Ghidra (GhidrAssistMCP, GhidraMCP), IDA Pro, and radare2 MCP servers, step-by-step workflows for malware triage, vuln research, and CTF binaries, plus an r2 / Ghidra headless cheat sheet. Fires when you ask to disassemble, decompile, or analyze a binary. Docs only: the MCP servers and tools (`brew install radare2`, Ghidra) are separate installs. Source: [github.com/plurigrid/asi](https://github.com/plurigrid/asi/tree/main/plugins/asi/skills/reverse-engineering), installed via `skillfish`. |
| `resilient-web-app` | Build-time defaults for web apps that survive backgrounded/idle tabs, expired sessions, and redeploys — no frozen spinners, stuck redirects, or hung actions. Fires when scaffolding a new web app/SPA, writing Server Actions, wiring auth/sessions, adding fetch/loading states, or adding SSE/WebSockets. Applied proactively, not just on review. |
| `diagnosing-bugs` | Disciplined diagnosis loop for hard bugs and performance regressions: reproduce, hypothesize, instrument, bisect, fix, then verify, skipping phases only with a stated reason. Fires on "diagnose" / "debug this" or when something is broken, throwing, failing or slow. Ships helper agents and scripts. |
| `tdd` | Test-first loop: red → green → refactor, with the reference material that makes the tests worth keeping — what a good test is, seams (test at public boundaries, never internals), where mocks belong, and the anti-patterns. Fires when you ask to build a feature or fix a bug test-first, say "red-green-refactor," or want integration tests. Reads `CONTEXT.md` and local ADRs first so test names match the project's domain language. |

---

## Planning & decision-making

| Skill | What it does |
|---|---|
| `grilling` | Interviews you relentlessly about a plan, decision, or idea until you both land on a shared understanding. Maps the problem as a design tree and works it in numbered rounds, asking every question whose prerequisites are already settled, with its own recommended answer attached to each so you can wave through the ones you don't care about. Fires on any "grill" trigger phrase. |
| `grill-me` | The `/grill-me` entrypoint. Marked `disable-model-invocation`, so it never fires on its own; it only runs when you invoke it by name, and it hands straight off to `grilling`. Install both: on its own it has nothing to call. |

---

## Documentation & research

| Skill | What it does |
|---|---|
| `context7-mcp` | Routes library / framework / SDK / API questions to the Context7 MCP server for current docs instead of relying on training data. Auto-installed by `npx ctx7 setup`. Companion rule at `~/.claude/rules/context7.md` makes this mandatory for any library question. |
| `pdf-to-markdown` | Converts whole PDFs to clean Markdown so the agent can load the full document into context. Use when grep / page-by-page would miss something. |
| `repo-docs` | Writes or refreshes a repo's engineering docs in my house style: README as an index plus a `docs/` folder of numbered, code-verified topic docs, glossary, known issues and diagrams. `disable-model-invocation`, so it only runs as `/repo-docs [doc-name]`. My own skill, vendored in `skills/`. |
| `devkit` | Manual only (`disable-model-invocation`; zero tokens until used). `/devkit setup`, `/devkit sync`, `/devkit undo`, `/devkit status` drive `scripts/sync.py` to set up, restore, sync or undo this whole environment (Codex: `$devkit …`). Install on a new machine with `npx skills add preston176/personal-devkit --skill devkit -g -y`. My own skill, in `skills/`. |
| `clear-diagrams` | Draws diagrams in my house style (maroon outlines, numbered step badges on arrows, short plain labels) as PNG + SVG: overview/architecture, sequence and yes/no flowcharts. Fires whenever a diagram is needed for a doc, slide, HTML page or README; preferred over Mermaid/ASCII for human readers. Needs `python3` + Pillow. My own skill, vendored in `skills/`. |
| `claude-api` | Build / debug / optimize Claude API + Anthropic SDK apps. Handles prompt caching, model migrations between Claude versions, replacements for retired models. Fires on `anthropic` / `@anthropic-ai/sdk` imports or when adding tool use / batching / files / citations / memory. |

---

## Writing

| Skill | What it does |
|---|---|
| `unslop` | Edits text to remove AI-writing tells (em dashes, hedging, filler) and add human voice. Marked "must always apply" — fires on any generated prose, not just on request. |

---

## Database

| Skill | What it does |
|---|---|
| `drizzle` | Drizzle ORM schema and migrations. Fires when editing files under `src/database/schemas/*` or defining tables / migrations. |
| `neon:*` | Seven skills from the `neon-postgres` plugin (`neon`, `neon-postgres`, `neon-auth`, `neon-functions`, `neon-object-storage`, `neon-realtime`, `neon-ai-gateway`): Neon serverless Postgres, Managed Better Auth, Realtime, Object Storage, Functions, the Data API and AI Gateway. The plugin also adds Neon's MCP server. See [Plugins](#plugins-enabled). |

---

## Mobile & game development

| Skill | What it does |
|---|---|
| `flutter-development` | Cross-platform Flutter / Dart. Widgets, Provider / BLoC, navigation, API integration, Material. |
| `godot` | Godot Engine projects. `.gd` / `.tscn` / `.tres` formats, signal-driven and resource-based patterns, scene/resource debugging, CLI workflows. Provides the `godot` command for run / validate / import / export. |

### Expo / React Native — `expo/skills`

The official Expo skill family. Framework skills are open source; the `eas-*` skills drive the paid EAS cloud services.

| Skill | What it does |
|---|---|
| `expo-router` | File-based navigation: routes, groups, dynamic routes, `Link` with previews, folder organization. |
| `expo-project-structure` | Folder layout for a new Expo app — where each file should live when scaffolding with Expo Router. |
| `expo-ui` | Native UI via `@expo/ui`: real SwiftUI on iOS and Jetpack Compose on Android, rendered from React. |
| `expo-native-ui` | Native-feeling screens: Apple HIG styling, semantic colors, native controls, SF Symbols, animations. |
| `expo-dom` | Expo DOM components — run web code in a webview on native, as-is on web. Incremental web→native migration. |
| `expo-web-to-native` | Port an existing web React app (e.g. Next.js) into a native iOS/Android app. |
| `expo-data-fetching` | Any network request / API call: `fetch`, React Query, SWR, error handling, caching. |
| `expo-tailwind-setup` | Tailwind CSS v4 in Expo via react-native-css + NativeWind v5 for universal styling. |
| `expo-dev-client` | Build and distribute dev clients locally or via TestFlight for internal testing. |
| `expo-module` | Write Expo native modules/views with the Expo Modules API (Swift, Kotlin, TypeScript). |
| `expo-migrate-module` | Migrate an Apple/Swift native module from Expo Modules API 1.0 DSL to the 2.0 macro API. |
| `expo-brownfield` | Embed Expo / React Native into an existing native iOS or Android app. |
| `expo-app-clip` | Add an iOS App Clip target: AASA, `apple-app-site-association`, smart app banners. |
| `expo-upgrade` | Upgrade Expo SDK versions and fix dependency issues. |
| `expo-examples` | The `expo/examples` repo (~70 `with-*` integrations: Stripe, Clerk, Supabase, OpenAI, maps, SQLite…). |
| `expo-skill-eval` | Evaluate Expo skills end-to-end — trigger accuracy, code quality, simulator/emulator screenshots. |
| `expo-skill-feedback` | Submit feedback on an Expo skill (or Expo itself); toggle the opt-in anonymous usage telemetry. |
| `eas-workflows` | Write and understand EAS workflow YAML (CI/CD for Expo projects). |
| `eas-hosting` | Deploy Expo websites and Router API routes to EAS Hosting: web export, `eas deploy`, PR preview URLs. |
| `eas-update-insights` | Health of published EAS Updates: crash rates, install/launch counts, unique users, payload size. |
| `eas-observe` | EAS Observe: add `expo-observe` (AppMetricsRoot/ObserveRoot HOC, `markInteractive`) and read metrics. |
| `eas-simulator` | Run and control your app on a remote iOS/Android simulator hosted on EAS cloud. |
| `eas-app-stores` | Build and submit to the App Store, Google Play, and TestFlight; configure `eas.json`. |

---

## UI & design

| Skill | What it does |
|---|---|
| `landing-page-design` | A full landing page system: intake questions, page structure, conversion copy, SEO, plus a strict visual layer (typography, spacing, corner radius, backgrounds, hero layout, icons, motion). Fires on any landing page, marketing site, or page section work, even when you never say "design". Opinionated by intent: when its rules conflict with a framework default, it wins; when they conflict with your explicit prompt, you win. Standalone folder, vendored in this repo. |
| `impeccable` | Design and frontend quality: UX review, visual hierarchy, information architecture, accessibility, responsive behavior, theming, typography, spacing, color, motion, UX copy, error and empty states. Bundles an anti-pattern detector (`npx impeccable detect`) and installs PostToolUse + Stop hooks that check UI files as you edit. Run `/impeccable init` once per project to give it design context. Installed by its own CLI, not the skills marketplace. |
| `shadcn` | Manages shadcn/ui components: add, search, fix, debug, style, compose. Triggers on `components.json` projects, `shadcn init`, or any preset code. |
| `web-design-guidelines` | Reviews UI code for accessibility, UX, and Web Interface Guidelines compliance. Fires on "review my UI," "check accessibility," "audit design." |
| `modern-web-guidance` | Google Chrome's searchable guide to current web platform practice (dialogs/popovers, anchor positioning, container queries, view transitions, scroll-driven animation, forms, CWV, passkeys, etc.). Marked mandatory for HTML/CSS/client JS work so the agent checks current APIs before writing them; skips backend, infra and tooling. |
| `screen-demo` | Recording / capturing UI for demos. |

### Motion and design engineering (`emilkowalski/skills`)

| Skill | What it does |
|---|---|
| `animate` | Builds a web animation by working through the decisions in the order that actually determines whether it feels right: should this animate at all, what purpose does it serve, which properties, which curve and duration, how it interrupts, how it exits. Writes the implementation, not just advice. |
| `animate-expo` | The same discipline for React Native and Expo, where the constraints differ: which thread the animation runs on, spring versus timing, how a gesture hands off, how it degrades on a slow device. Uses Reanimated, Gesture Handler, Expo Router, and expo-haptics. Reach for this over `animate` in any RN app. |
| `emil-design-eng` | The taste layer behind the other two. Emil Kowalski's philosophy on UI polish, component design, and the invisible details that separate software that works from software that feels good. Read it when you want judgement, not a recipe. |

### UI/UX Pro Max suite (`nextlevelbuilder/ui-ux-pro-max-skill`)

Seven skills installed together by the `uipro` CLI. `ui-ux-pro-max` is the core;
the other six are ClaudeKit design skills that ship in the same repo. The logo,
icon and CIP generators in `design` call Gemini and need `GEMINI_API_KEY`.

| Skill | What it does |
|---|---|
| `ui-ux-pro-max` | Design intelligence for web, mobile and desktop UI, backed by searchable local data: 79 styles, 192 product palettes, 74 font pairings, 119 UX guidelines, 25 chart types and 22 stacks. Fires when designing, building, reviewing or fixing interfaces. |
| `design` | The umbrella skill: brand identity, design tokens, UI styling, logo generation (55 styles), corporate identity mockups, HTML presentations, banners, SVG icons and social images. |
| `banner-design` | Banners for social, ads, website heroes and print, with several art-direction options per request. |
| `brand` | Brand voice, visual identity, messaging frameworks and consistency checks across branded content. |
| `design-system` | Three-layer tokens (primitive, semantic, component), CSS variables, spacing and type scales, component specs. |
| `slides` | Strategic HTML presentations with Chart.js, design tokens and copywriting formulas. |
| `ui-styling` | shadcn/ui + Tailwind interfaces: accessible components, theming, dark mode, responsive layouts, canvas visuals. |

---

## Creative & media generation (`higgsfield-ai/skills`)

Eight routers over one CLI. They do not generate anything themselves: each one
assembles a prompt and shells out to `higgsfield`, which is a **separate global
install** and needs an account:

```bash
npm i -g @higgsfield/cli
higgsfield login
```

Without that, the skills still load and still fire, and then fail at the first
Bash call. Install the CLI first or skip the whole group.

| Skill | What it does |
|---|---|
| `higgsfield-generate` | The entry point, and the one to reach for by default. Generic image, video, 3D asset, and audio generation, plus image-to-video, reframing, ad creative via Marketing Studio, and virality prediction. |
| `higgsfield-brandkit` | Complete visual brand systems: palettes, SVG logo marks, typography, mockups, packaging, signage, posters, decks, and editable PPTX/PDF brandbooks. Preserves supplied official assets and regenerates only what depends on a change. |
| `higgsfield-product-photoshoot` | Brand-quality product photography: studio shots, lifestyle scenes, hero banners, carousels, virtual try-on, ad creative packs. |
| `higgsfield-marketplace-cards` | Marketplace listing images specifically: compliant main image, secondary shots, A+ content modules. The compliance rules live server-side. |
| `higgsfield-youtube-thumbnail` | High click-through YouTube thumbnails and vertical covers. Builds a truthful information-gap concept and preserves up to three referenced identities. |
| `higgsfield-video-explainer` | Narrated explainer videos assembled from ordered 10-second blocks: one narrator, one style key, per-block audio and video, then server-side assembly. Faceless and mascot modes, optional burned subtitles. |
| `higgsfield-soul-id` | Trains a Soul Character, a personalized model on a real face, so generated images and video stay identity-faithful. One-time training returns a `reference_id` you then pass to `higgsfield-generate`. |
| `higgsfield-websites` | Builds and deploys full-stack sites, apps, and games through the Higgsfield CLI (React 19 + TanStack Start on a Cloudflare Worker). Also owns game art: spritesheets, tileable textures, 3D character animation, music and SFX. |

---

## Agent infrastructure & meta

These are the skills that operate on Claude Code itself rather than on your codebase.

| Skill | What it does |
|---|---|
| `find-skills` | Discovery. Fires when you ask "how do I do X" / "is there a skill for X" / "find a skill that…" Searches available skill marketplaces and installs the one you pick. |
| `create-task` | Scaffolds a new Harbor eval task — instruction writing, environment setup, verifier design (pytest / Reward Kit / custom), solution scripting. Use when building benchmarks or evals. |
| `init` | Initialize a new `CLAUDE.md` with codebase docs. Run once per project to give Claude Code persistent project context. |
| `update-config` | Edits `~/.claude/settings.json` (or project-level `settings.local.json`). Use for permissions, env vars, hooks, automated behaviors ("from now on when X…" — those need hooks, not memory). |
| `keybindings-help` | Customize keyboard shortcuts in `~/.claude/keybindings.json` — rebind, add chord bindings, change submit key. |
| `fewer-permission-prompts` | Scans your transcripts for common read-only Bash / MCP calls, generates a prioritized allowlist for project `.claude/settings.json`. Reduces permission noise. |
| `loop` | Run a prompt / slash command on a recurring interval (`/loop 5m /foo`). Omit the interval to let the model self-pace. For polling, status checks, repeated tasks. |
| `schedule` | Create / update / list / run scheduled remote agents on a cron schedule. Also handles one-time runs ("at 3pm, do X"). |

---

## Offensive security — Claude-BugHunter bundle

An 83-skill external-red-team / bug-bounty bundle from [`elementalsouls/Claude-BugHunter`](https://github.com/elementalsouls/Claude-BugHunter), plus 15 slash commands and the `cbh` recon CLI. Only for authorized testing (your own targets, signed engagements, bug-bounty programs in scope). It is **not** a `npx skills` package: it ships its own `install.sh`, which `scripts/install-skills.sh` runs (section 7) from a checkout at `~/security-research/Claude-BugHunter`. Skills auto-load by topic like any other; the slash commands + `cbh` are the orchestration layer.

| Group | What it covers |
|---|---|
| `hunt-*` (58) | One skill per web/vuln class — `hunt-xss`, `hunt-sqli`, `hunt-ssrf`, `hunt-idor`, `hunt-oauth`, `hunt-graphql`, `hunt-jwt-crypto`, `hunt-race-condition`, `hunt-rce`, plus framework-specific ones (`hunt-nextjs`, `hunt-nodejs`, `hunt-laravel`, `hunt-springboot`, `hunt-aspnet`). Each fires when you're testing that class. |
| Platform attack chains | `m365-entra-attack`, `okta-attack`, `hunt-sharepoint`, `vmware-vcenter-attack`, `enterprise-vpn-attack`, `cloud-iam-deep`, `hunt-k8s`, `apk-redteam-pipeline`, `ios-redteam-pipeline`. |
| Recon & OSINT | `web2-recon`, `recon-scope-triage`, `offensive-osint`, `osint-methodology`, `hunt-subdomain`, `supply-chain-attack-recon`. |
| Methodology & reporting | `bug-bounty`, `bb-methodology`, `redteam-mindset`, `report-writing`, `bugcrowd-reporting`, `triage-validation`, `evidence-hygiene`. |
| Slash commands (15) | `/hunt`, `/recon`, `/scope`, `/surface`, `/triage`, `/validate`, `/report`, `/chain`, `/intel`, `/autopilot`, `/pickup`, `/remember`, `/memory-gc`, `/token-scan`, `/web3-audit`. |

Burp MCP and the `hunt` shell scaffolder are optional and not installed by the devkit (the latter would edit `~/.zshrc`; add `source ~/.claude/scripts/hunt.sh` yourself if you want it). See the bundle's `INSTALL.md`. Uninstall with `bash ~/security-research/Claude-BugHunter/scripts/install.sh --uninstall`.

---

## Plugins (enabled)

Plugins bundle a set of skills + agents + slash commands under one install. Enabled via `/plugin install <name>` from inside Claude Code (see [`config.md`](./config.md) for the marketplace).

| Plugin | What it adds |
|---|---|
| `superpowers` | A ~14-skill process pack that changes how the agent works, not just what it knows. Includes `brainstorming` (mandatory before creative work), `systematic-debugging` (mandatory for any bug/test failure), `test-driven-development`, `writing-plans` + `executing-plans` + `subagent-driven-development`, `verification-before-completion`, `requesting-code-review` + `receiving-code-review`, `dispatching-parallel-agents`, `using-git-worktrees`, `writing-skills`, `finishing-a-development-branch`, `using-superpowers` (the entry-point rule). If you install one plugin, install this one. |
| `pr-review-toolkit` | Adds the `/review-pr` slash command plus a fleet of subagents: `code-reviewer`, `silent-failure-hunter`, `type-design-analyzer`, `comment-analyzer`, `pr-test-analyzer`, `code-simplifier`. Use before opening or merging a PR. |
| `mcpmarket-me` | Bundles the `javascript` skill (core JS conventions, idioms, and modern practices, with references on async, functions, modules, objects and arrays, and JSDoc) plus hooks: a `SessionStart` hook that syncs skills on startup, and `PostToolUse` hooks that log skill invocations. Installed from a local directory marketplace at `~/.claude/plugins/mcpmarket-me`, so it needs re-adding from its upstream repo on a new machine (see [`config.md`](./config.md#5-plugin-marketplaces)). |
| `ponytail` | "Lazy senior dev" mode: pushes every coding task toward the smallest complete change (YAGNI, stdlib first, no unrequested abstractions) and a short reply. Skills `ponytail`, `ponytail-audit`, `ponytail-debt`, `ponytail-gain`, `ponytail-help`, `ponytail-review`, plus hooks that switch it on at session start and log each task to `~/.config/ponytail/band/<project>.csv`. Levels via `/ponytail lite\|full\|ultra`. |
| `neon-postgres` | Neon's plugin: the seven `neon:*` skills plus the Neon MCP server (`https://mcp.neon.tech/mcp`, OAuth on first use). |
| `paper-desktop` | Connects Claude to the [Paper](https://paper.design) design canvas through an MCP server (`~/.paper/bin/paper mcp`) to read designs, write HTML into artboards and export JSX. Needs the Paper desktop app installed. |
| `clangd-lsp` | C/C++ language server for code intelligence, diagnostics and formatting on `.c` / `.cpp` / `.h` files. Uses `clangd`, which ships with Xcode at `/usr/bin/clangd` (or `brew install llvm`). |

---

## Where each skill comes from

Upstream repos, for reference: where to read the original, check for updates,
or file an issue. Most were installed with `npx skills add`, which records the
repo and path in `~/.agents/.skill-lock.json`.

| Repo | Skills | Installed via |
|---|---|---|
| [clerk/skills](https://github.com/clerk/skills) | `clerk` and all 18 `clerk-*` skills | marketplace |
| [vercel-labs/agent-skills](https://github.com/vercel-labs/agent-skills) | `deploy-to-vercel`, `vercel-cli-with-tokens`, `vercel-composition-patterns`, `vercel-react-best-practices`, `vercel-react-native-skills`, `vercel-react-view-transitions`, `web-design-guidelines` | marketplace |
| [vercel-labs/skills](https://github.com/vercel-labs/skills) | `find-skills` | marketplace |
| [expo/skills](https://github.com/expo/skills) | all `expo-*` and `eas-*` skills | marketplace |
| [shadcn-ui/ui](https://github.com/shadcn-ui/ui) | `shadcn` | marketplace (`shadcn/ui`) |
| [fallow-rs/fallow-skills](https://github.com/fallow-rs/fallow-skills) | `fallow` | marketplace |
| [harbor-framework/harbor](https://github.com/harbor-framework/harbor) | `create-task` | marketplace |
| [cursor/plugins](https://github.com/cursor/plugins/tree/main/pstack/skills/unslop) | `unslop` | marketplace (`pstack/skills`) |
| [mattpocock/skills](https://github.com/mattpocock/skills) | `grilling`, `grill-me`, `tdd`, `diagnosing-bugs` | marketplace |
| [GoogleChrome/modern-web-guidance](https://github.com/GoogleChrome/modern-web-guidance) | `modern-web-guidance` | marketplace |
| [higgsfield-ai/skills](https://github.com/higgsfield-ai/skills) | all 8 `higgsfield-*` skills | marketplace |
| [emilkowalski/skills](https://github.com/emilkowalski/skills) | `animate`, `animate-expo`, `emil-design-eng` | marketplace |
| [nextlevelbuilder/ui-ux-pro-max-skill](https://github.com/nextlevelbuilder/ui-ux-pro-max-skill) | `ui-ux-pro-max`, `design`, `banner-design`, `brand`, `design-system`, `slides`, `ui-styling` | `uipro init --ai claude --global` |
| [morluto/rea](https://github.com/morluto/rea/tree/main/.agents/skills/reverse-engineer-anything) | `reverse-engineer-anything` | marketplace |
| [plurigrid/asi](https://github.com/plurigrid/asi/tree/main/plugins/asi/skills/reverse-engineering) | `reverse-engineering` | skillfish |
| [pbakaus/impeccable](https://github.com/pbakaus/impeccable) | `impeccable` | its own npm installer |
| [upstash/context7](https://github.com/upstash/context7) | `context7-mcp` | `npx ctx7 setup` |
| [michaelshimeles/rstack](https://github.com/michaelshimeles/rstack/tree/main/code-structure) | `code-structure` | standalone copy |
| [elayadesign/ai-design-skills](https://github.com/elayadesign/ai-design-skills/tree/main/skills/landing-page-design) | `landing-page-design` | standalone copy |
| [lobehub/lobehub](https://github.com/lobehub/lobehub/tree/canary/.agents/skills/drizzle) | `drizzle` | standalone copy |
| [aliceisjustplaying/claude-skill-pdf-to-markdown](https://github.com/aliceisjustplaying/claude-skill-pdf-to-markdown) | `pdf-to-markdown` | standalone copy |
| [aj-geddes/useful-ai-prompts](https://github.com/aj-geddes/useful-ai-prompts/tree/main/skills/flutter-development) | `flutter-development` | standalone copy |
| [bfollington/terma](https://github.com/bfollington/terma/tree/main/plugins/tsal/skills/godot) | `godot` | standalone copy |
| [preston176/screen-demo-skill](https://github.com/preston176/screen-demo-skill) | `screen-demo` | git clone (on demand) |
| [anthropics/claude-plugins-official](https://github.com/anthropics/claude-plugins-official) | `pr-review-toolkit`, `clangd-lsp` plugins | `/plugin install` |
| [obra/superpowers](https://github.com/obra/superpowers) | `superpowers` plugin | `/plugin install` (via `claude-plugins-official`) |
| [knoxgraeme/mcpmarket-plugin](https://github.com/knoxgraeme/mcpmarket-plugin) | `mcpmarket-me` plugin (`javascript` skill) | `/plugin install` |
| [DietrichGebert/ponytail](https://github.com/DietrichGebert/ponytail) | `ponytail` plugin (6 `ponytail*` skills) | `/plugin install` |
| [neondatabase/agent-skills](https://github.com/neondatabase/agent-skills) | `neon-postgres` plugin (7 `neon:*` skills + MCP) | `/plugin install` |
| [paper-design/agent-plugins](https://github.com/paper-design/agent-plugins) | `paper-desktop` plugin (Paper MCP) | `/plugin install` |

No upstream repo:

- **Built into Claude Code:** `claude-api`, `fewer-permission-prompts`, `init`,
  `keybindings-help`, `loop`, `review`, `schedule`, `security-review`,
  `simplify`, `update-config`. They ship with the CLI and update with it.
- **No source recorded:** `resilient-web-app` (vendored in `skills/`).
- **My own:** `devkit`, `clear-diagrams`, `repo-docs` (vendored in `skills/`).

---

## How to add or remove skills on a new machine

This repo gives you two install paths:

```bash
# All at once (recommended)
./scripts/install-skills.sh

# Or selectively, by source
npx skills add clerk/skills@clerk-nextjs-patterns -g -y   # marketplace
./scripts/sync.py skills                                   # own/vendored (in-repo), linked into every tool
npx -y skillfish add plurigrid/asi reverse-engineering --global --yes   # skillfish
```

Find new skills via the `find-skills` skill inside Claude Code, or browse
[`skills.sh`](https://skills.sh/). Remove a marketplace one with `npx skills remove <name> -g`; remove an own one by deleting `skills/<name>` and its links in `~/.agents/skills` and `~/.claude/skills`.

### Why two paths?

| Source | Where it lives | How it replicates |
|---|---|---|
| Marketplace (Clerk, Vercel, Expo, shadcn, fallow, Harbor, unslop, grilling, tdd, diagnosing-bugs, modern-web-guidance, Higgsfield, emilkowalski, REA) | real folder in `~/.agents/skills/` (read by Codex, Cline, Gemini, Cursor, Copilot), symlinked from `~/.claude/skills/` | `npx skills add <owner/repo@skill> -g -y` |
| Standalone (drizzle, pdf-to-markdown, code-structure, flutter-development, godot, resilient-web-app, landing-page-design, clear-diagrams, repo-docs) | `skills/` in this repo, symlinked into `~/.agents/skills/` and `~/.claude/skills/` by `scripts/sync.py` | vendored in `skills/`. Upstream sources, where the skill came from someone else's repo, are noted in `scripts/install-skills.sh` |
| skillfish (reverse-engineering) | real folder under `~/.claude/skills/` with a `.skillfish.json` pin, also copied into `~/.codex`, `~/.gemini`, `~/.cline`, `~/.qwen`, `~/.github` | `npx -y skillfish add <owner/repo> <skill> --global --yes` (for repos that nest skills where `npx skills` can't find them) |
| Auto-installed (context7-mcp) | real folder under `~/.claude/skills/` | comes for free with `npx ctx7 setup` |
| Own installer (impeccable) | real folder under `~/.claude/skills/` (sync.py links it into `~/.agents/skills/`), plus hooks in `~/.claude/settings.local.json` | `npx impeccable install --global --providers claude --yes` |
| Own installer (ui-ux-pro-max suite) | 7 real folders under `~/.claude/skills/` (sync.py links them into `~/.agents/skills/`) | `npx -y -p ui-ux-pro-max-cli uipro init --ai claude --global` |
| Heavy (screen-demo, 454 MB) | real folder under `~/.agents/skills/` | install on demand; too big to bundle |
| CLI-backed (the 8 `higgsfield-*` routers) | symlink under `~/.claude/skills/`, but useless without the CLI | `npx skills add` for the skill, then `npm i -g @higgsfield/cli && higgsfield login` |
| Plugin-bundled (superpowers, pr-review-toolkit, mcpmarket-me) | under `~/.claude/plugins/cache/<marketplace>/<plugin>/<version>/skills/` | `/plugin install <name>` from inside Claude Code |
| Account-synced (the `synced/` bucket) | `~/.claude/skills/synced/<uuid>/` | nothing to do. These come down with the claude.ai login, not from this machine. Do not copy or bundle them. |

---

## How skills, rules, and plugins relate

- **Skills** (`~/.claude/skills/<name>/SKILL.md`) — loaded on demand based on the task. The agent decides when to fire one. Think: domain-specific instruction packs.
- **Rules** (`~/.claude/rules/<name>.md`) — always-on instructions. The Context7 rule, for example, *forces* the agent to look up library docs before answering. Use rules for guarantees, skills for capabilities.
- **Plugins** (`~/.claude/plugins/`) — bundle of skills + agents + commands + hooks. Installed from a marketplace via `/plugin install <name>`. See [`config.md`](./config.md) for the marketplace I use.

Skills are the unit you'll touch most often.
