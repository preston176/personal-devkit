#!/usr/bin/env bash
#
# Install all agent skills used in this setup (Claude Code, Codex, Cursor,
# Gemini CLI, Copilot, Cline all read them; see scripts/sync.py).
#
# Main sources (special cases in sections 3-7):
#   1. Marketplace skills via the `npx skills` CLI (skills.sh ecosystem).
#   2. Own/vendored skills in skills/, symlinked by scripts/sync.py into
#      ~/.agents/skills (read by Codex, Cline, Gemini, Cursor, Copilot) and ~/.claude/skills.
#
# Run after scripts/install.sh. Re-running is idempotent (npx skills add is a
# no-op on already-installed skills; sync.py skips links that already exist).

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

echo "🧠 Installing Claude Code skills..."

# ---------- 1. Marketplace skills (via npx skills) ----------

MARKETPLACE_SKILLS=(
  # Clerk family (auth) — github.com/clerk/skills
  "clerk/skills@clerk"
  "clerk/skills@clerk-setup"
  "clerk/skills@clerk-android"
  "clerk/skills@clerk-astro-patterns"
  "clerk/skills@clerk-backend-api"
  "clerk/skills@clerk-billing"
  "clerk/skills@clerk-chrome-extension-patterns"
  "clerk/skills@clerk-custom-ui"
  "clerk/skills@clerk-expo"
  "clerk/skills@clerk-nextjs-patterns"
  "clerk/skills@clerk-nuxt-patterns"
  "clerk/skills@clerk-orgs"
  "clerk/skills@clerk-react-patterns"
  "clerk/skills@clerk-react-router-patterns"
  "clerk/skills@clerk-swift"
  "clerk/skills@clerk-tanstack-patterns"
  "clerk/skills@clerk-testing"
  "clerk/skills@clerk-vue-patterns"
  "clerk/skills@clerk-webhooks"

  # Vercel Labs — github.com/vercel-labs/agent-skills + vercel-labs/skills
  "vercel-labs/skills@find-skills"
  "vercel-labs/agent-skills@deploy-to-vercel"
  "vercel-labs/agent-skills@vercel-cli-with-tokens"
  "vercel-labs/agent-skills@vercel-composition-patterns"
  "vercel-labs/agent-skills@vercel-react-best-practices"
  "vercel-labs/agent-skills@vercel-react-native-skills"
  "vercel-labs/agent-skills@vercel-react-view-transitions"

  # Expo / EAS — github.com/expo/skills
  "expo/skills@expo-router"
  "expo/skills@expo-project-structure"
  "expo/skills@expo-ui"
  "expo/skills@expo-native-ui"
  "expo/skills@expo-dom"
  "expo/skills@expo-web-to-native"
  "expo/skills@expo-data-fetching"
  "expo/skills@expo-tailwind-setup"
  "expo/skills@expo-dev-client"
  "expo/skills@expo-module"
  "expo/skills@expo-migrate-module"
  "expo/skills@expo-brownfield"
  "expo/skills@expo-app-clip"
  "expo/skills@expo-upgrade"
  "expo/skills@expo-examples"
  "expo/skills@expo-skill-eval"
  "expo/skills@expo-skill-feedback"
  "expo/skills@eas-workflows"
  "expo/skills@eas-hosting"
  "expo/skills@eas-update-insights"
  "expo/skills@eas-observe"
  "expo/skills@eas-simulator"
  "expo/skills@eas-app-stores"

  # Other marketplaces
  "shadcn/ui@shadcn"
  "fallow-rs/fallow-skills@fallow"
  "harbor-framework/harbor@create-task"
  "pstack/skills@unslop"

  # Grilling (github.com/mattpocock/skills)
  # grill-me is only the /grill-me entrypoint; it calls `grilling`, so install both.
  "mattpocock/skills@grilling"
  "mattpocock/skills@grill-me"

  # Bug diagnosis loop (github.com/mattpocock/skills)
  "mattpocock/skills@diagnosing-bugs"

  # Modern web platform guidance (github.com/GoogleChrome/modern-web-guidance)
  "GoogleChrome/modern-web-guidance@modern-web-guidance"

  # Higgsfield creative suite (github.com/higgsfield-ai/skills)
  # All of these shell out to the `higgsfield` CLI and need an account.
  # higgsfield-generate is the entry point; the rest are specialised routers.
  "higgsfield-ai/skills@higgsfield-generate"
  "higgsfield-ai/skills@higgsfield-brandkit"
  "higgsfield-ai/skills@higgsfield-marketplace-cards"
  "higgsfield-ai/skills@higgsfield-product-photoshoot"
  "higgsfield-ai/skills@higgsfield-soul-id"
  "higgsfield-ai/skills@higgsfield-video-explainer"
  "higgsfield-ai/skills@higgsfield-websites"
  "higgsfield-ai/skills@higgsfield-youtube-thumbnail"

  # Motion & design engineering (github.com/emilkowalski/skills)
  "emilkowalski/skills@animate"
  "emilkowalski/skills@animate-expo"

  # REA reverse engineering (github.com/morluto/rea)
  # Instructions only. Section 5 below sets up the REA MCP server + Ghidra.
  "morluto/rea@reverse-engineer-anything"
)

for skill in "${MARKETPLACE_SKILLS[@]}"; do
  echo "  → $skill"
  npx -y skills add "$skill" -g -y || echo "    (skipped: install failed or already present)"
done

echo "✅ Marketplace skills processed (${#MARKETPLACE_SKILLS[@]} packages)"

# ---------- 2. Own / vendored skills (skills/ in this repo) ----------
#
# These are plain folders vendored into this repo, not marketplace packages.
# Upstream sources, for refreshing a copy later:
#
#   code-structure  https://github.com/michaelshimeles/rstack/tree/main/code-structure
#     refresh with:
#       curl -sL https://raw.githubusercontent.com/michaelshimeles/rstack/main/code-structure/SKILL.md \
#         -o skills/code-structure/SKILL.md
#
#   landing-page-design  https://github.com/elayadesign/ai-design-skills
#     Ships as a plain folder, not a marketplace package, so `npx skills add`
#     cannot fetch it. Refresh with:
#       curl -sL https://raw.githubusercontent.com/elayadesign/ai-design-skills/HEAD/skills/landing-page-design/SKILL.md \
#         -o skills/landing-page-design/SKILL.md
#     Companion skill for redesigning an existing site (not installed here):
#       https://github.com/elayadesign/redesign-skill
#
# drizzle, pdf-to-markdown, flutter-development and godot record their
# upstream in a `source:` line in their SKILL.md frontmatter (also listed in
# claude/skills.md, "Where each skill comes from"). resilient-web-app has none.
# devkit, clear-diagrams and repo-docs are my own (no upstream); clear-diagrams needs
# python3 + Pillow to render.

# Linked (not copied) by scripts/sync.py at the end of this script, so edits in
# this repo are live in every tool.

# ---------- 3. skillfish skills (repos `npx skills add` cannot index) ----------
#
# plurigrid/asi nests its skills under plugins/asi/skills/, so these go through
# the skillfish CLI instead. Pass --yes or it waits on a prompt forever. It
# installs into every agent it detects (Claude Code, Codex, Gemini, Cline, ...);
# add --agent "Claude Code" to keep it to Claude only.
#
#   reverse-engineering  https://github.com/plurigrid/asi/tree/main/plugins/asi/skills/reverse-engineering
#     Reference only: Ghidra / IDA / radare2 MCP setup notes and r2 commands.
#     The MCP servers it describes are not installed by this script.

SKILLFISH_SKILLS=(
  "plurigrid/asi reverse-engineering"
)

for entry in "${SKILLFISH_SKILLS[@]}"; do
  echo "  → $entry"
  # shellcheck disable=SC2086
  npx -y skillfish add $entry --global --yes < /dev/null \
    || echo "    (skipped: install failed or already present)"
done

echo "✅ skillfish skills processed (${#SKILLFISH_SKILLS[@]} packages)"

# ---------- 4. Impeccable (its own npm CLI, not the skills marketplace) ----------
#
# Ships its own installer, so `npx skills add` cannot fetch it. Two things to
# know: `--providers claude` keeps it out of ~/.codex, ~/.cursor and ~/.gemini,
# and the installer writes PostToolUse + Stop hooks into
# ~/.claude/settings.local.json. Without --global it installs into the current
# project instead, and will also target .github/ if the repo has a .github
# folder, which is rarely what you want.

echo "🎨 Installing impeccable (design skills + anti-pattern detection)..."
npx -y impeccable@latest install --global --providers claude --yes \
  || echo "  (skipped: install failed or already present)"

# ---------- 4b. UI/UX Pro Max suite (its own npm CLI) ----------
#
# github.com/nextlevelbuilder/ui-ux-pro-max-skill. One command installs seven
# skills into ~/.claude/skills; we keep ui-ux-pro-max and banner-design. Without --global it writes into the
# current project's .claude/skills instead.

echo "🎨 Installing UI/UX Pro Max suite (keeps 2 of its 7 skills)..."
npx -y -p ui-ux-pro-max-cli uipro init --ai claude --global < /dev/null \
  || echo "  (skipped: install failed or already present)"
# design, ui-styling, design-system and brand overlap impeccable + shadcn; slides needs design-system: drop them.
rm -rf "$HOME/.claude/skills/"{design,ui-styling,design-system,brand,slides}

# ---------- 5. REA MCP server + Ghidra (macOS arm64 only) ----------
#
# reverse-engineer-anything (marketplace list above) is instructions only. This
# registers the REA MCP server with Ghidra 12.1.4 + JDK 21, the pair REA is
# verified on. Official Ghidra zips ship no macOS decompiler, so buildNatives
# compiles one (needs Xcode). First run downloads ~570 MB; later runs skip
# whatever is already in place. Walkthrough: claude/config.md, "REA + Ghidra".
# Each step uses `|| return 1` because `set -e` is off inside a function
# called from `||`.

GHIDRA_VERSION="12.1.4"
GHIDRA_URL="https://github.com/NationalSecurityAgency/ghidra/releases/download/Ghidra_${GHIDRA_VERSION}_build/ghidra_${GHIDRA_VERSION}_PUBLIC_20260921.zip"
GHIDRA_SHA256="ddac49f903da9d5bac833e5cc79395098b9c33cfd3279be5f31bd00387d2d4db"

setup_rea_ghidra() {
  export GHIDRA_INSTALL_DIR="$HOME/Applications/ghidra_${GHIDRA_VERSION}_PUBLIC"
  brew list openjdk@21 >/dev/null 2>&1 || brew install openjdk@21 || return 1
  export JAVA_HOME="$(brew --prefix openjdk@21)/libexec/openjdk.jdk/Contents/Home"

  if [ ! -d "$GHIDRA_INSTALL_DIR" ]; then
    local tmp
    tmp="$(mktemp -d)" || return 1
    curl -fL -C - --retry 3 -o "$tmp/ghidra.zip" "$GHIDRA_URL" \
      && echo "$GHIDRA_SHA256  $tmp/ghidra.zip" | shasum -a 256 -c \
      && unzip -q "$tmp/ghidra.zip" -d "$tmp" \
      && mkdir -p "$HOME/Applications" \
      && mv "$tmp/ghidra_${GHIDRA_VERSION}_PUBLIC" "$GHIDRA_INSTALL_DIR"
    local status=$?
    rm -rf "$tmp"
    [ "$status" -eq 0 ] || return 1
  fi

  [ -x "$GHIDRA_INSTALL_DIR/Ghidra/Features/Decompiler/build/os/mac_arm_64/decompile" ] \
    || (cd "$GHIDRA_INSTALL_DIR/support/gradle" && ./gradlew buildNatives) \
    || return 1

  # Records both paths in the rea entry's env in ~/.claude.json (backs it up first).
  npx -y rea-agents@latest setup --client claude_code --skill=false --yes < /dev/null
}

if [ "$(uname -s)/$(uname -m)" != "Darwin/arm64" ]; then
  echo "🔬 Skipping REA + Ghidra (scripted for macOS arm64 only; see claude/config.md)"
elif ! xcode-select -p >/dev/null 2>&1; then
  echo "🔬 Skipping REA + Ghidra (needs Xcode tools: xcode-select --install)"
else
  echo "🔬 Setting up REA MCP server + Ghidra ${GHIDRA_VERSION}..."
  setup_rea_ghidra \
    && echo "✅ REA + Ghidra ready (restart Claude Code to load the tools)" \
    || echo "  (skipped: REA + Ghidra setup failed; see claude/config.md)"
fi

# ---------- 6. Notes on special cases ----------

cat <<'EOF'

ℹ️  Special-case skills / plugins not handled by this script:

   • context7       → not installed on purpose: the MCP server (servers.json)
                      brings its own instructions and rules/AGENTS.md has a
                      one-line pointer. `npx ctx7 setup` would re-add a
                      duplicate skill + rule.

   • higgsfield-*   → the 8 skills above are only routers; they shell out to
                      the `higgsfield` CLI, which is a separate global install
                      and needs an account:
                        npm i -g @higgsfield/cli
                        higgsfield login

   • synced/        → ~/.claude/skills/synced/ holds skills synced from the
                      claude.ai account, not from this machine. They ride with
                      the Anthropic login, same as the claude.ai connectors in
                      claude/config.md. Do not copy or bundle them.

   • bughunter      → folder-scoped on purpose (~13k tokens if global). Lives
                      in ~/Code/personal/bughunter/.claude/{skills,commands};
                      start Claude there for security work. Never install it
                      into ~/.claude or ~/.agents. See rules/AGENTS.md.

   • screen-demo    → 454 MB (Remotion + Steel browser deps). Install only
                      if you actually need it:
                        git clone https://github.com/preston176/screen-demo-skill.git \
                          ~/.agents/skills/screen-demo
                        bash ~/.agents/skills/screen-demo/install.sh
                      Then copy .env.example → .env and add your STEEL_API_KEY.

   • Plugins        → installed inside Claude Code, not via shell. Run:
                        /plugin marketplace add anthropics/claude-plugins-official
                        /plugin install superpowers
                        /plugin install pr-review-toolkit
                      superpowers bundles ~14 process skills (brainstorming,
                      systematic-debugging, TDD, writing-plans, etc.).
                      pr-review-toolkit adds /review-pr + review subagents.

                      More plugins (marketplace, then install):
                        /plugin marketplace add DietrichGebert/ponytail
                        /plugin install ponytail@ponytail
                        /plugin marketplace add neondatabase/agent-skills
                        /plugin install neon-postgres@neon
                        /plugin marketplace add paper-design/agent-plugins
                        /plugin install paper-desktop@paper   (needs the Paper app)
                        /plugin install clangd-lsp@claude-plugins-official

                      mcpmarket-me is a *local directory* marketplace at
                      ~/.claude/plugins/mcpmarket-me, not a GitHub one. It
                      bundles the `javascript` skill and SessionStart /
                      PostToolUse hooks. Re-add it with:
                        /plugin marketplace add knoxgraeme/mcpmarket-plugin
                        /plugin install mcpmarket-me

EOF

# ---------- 7. Claude-BugHunter (GitHub bundle, its own installer) ----------
#
# github.com/elementalsouls/Claude-BugHunter — 83 offensive-security hunt-*/
# recon/report skills + 15 slash commands + the `cbh` CLI. Distributed as a
# Claude Code plugin with its own idempotent install.sh, so it is NOT vendored
# into skills/ (too large) and NOT a `npx skills` package. We keep a
# checkout and run its installer. --no-shell leaves ~/.zshrc untouched (the
# optional `hunt` scaffolder would otherwise source itself from your rc; add
# `source ~/.claude/scripts/hunt.sh` yourself if you want it).
# Uninstall with:  bash ~/security-research/Claude-BugHunter/scripts/install.sh --uninstall

BUGHUNTER_DIR="$HOME/security-research/Claude-BugHunter"
echo "🐛 Installing Claude-BugHunter bundle..."
if [ -d "$BUGHUNTER_DIR/.git" ]; then
  git -C "$BUGHUNTER_DIR" pull --ff-only || echo "  (skipped pull: local changes or offline)"
else
  mkdir -p "$(dirname "$BUGHUNTER_DIR")"
  git clone https://github.com/elementalsouls/Claude-BugHunter.git "$BUGHUNTER_DIR" \
    || echo "  (skipped: clone failed)"
fi
[ -f "$BUGHUNTER_DIR/scripts/install.sh" ] \
  && bash "$BUGHUNTER_DIR/scripts/install.sh" --no-shell \
  || echo "  (skipped: installer not found)"

# ---------- 8. Link everything into every tool ----------
# Own skills from skills/, plus anything the Claude-only installers above put in
# ~/.claude/skills, become visible to every agent via ~/.agents/skills.
python3 "$SCRIPT_DIR/sync.py" skills

echo "🎉 Done. Run \`ls ~/.agents/skills ~/.claude/skills\` to confirm."
