# Memory

## Project Overview
This repository is a curated collection of self-contained Agent Skills (`skills/<skill-name>/SKILL.md` plus optional `scripts/`, `references/`, and `assets/`) and OpenCode agents (`agents/opencode/`). Skills are loaded on demand by agents and may be installed individually with the `skills` CLI. See @README.md for the full project overview and usage instructions.

## Skills
- [ask](skills/ask/SKILL.md) - Read-only technical Q&A mode that explains code, concepts, and architecture grounded in the codebase without modifying files or running state-changing commands.
- [audit-codebase](skills/audit-codebase/SKILL.md) - Read-only full-codebase audit that finds concrete bugs, security and reliability risks, performance bottlenecks, architectural problems, duplication, and AI code smells, then reports prioritized, evidence-backed findings.
- [audit-skill](skills/audit-skill/SKILL.md) - Audits a skill directory's `SKILL.md` and supporting files for conflicts, redundancy, trigger quality, broken paths, permission friction, efficiency, and safety, then guides the user through approval-only fixes.
- [blender-uber-guide](skills/blender-uber-guide/SKILL.md) - Complete Blender 5.3+ reference guide for the official Blender Lab MCP: a lean router to 28 on-demand workflow guides, starting with an MCP setup and preflight guide, plus bundled `bpy` scripts and assets.
- [build-plan](skills/build-plan/SKILL.md) - Executes an approved implementation plan from `.agents/plans/` or a named path in one focused session, implements it as written, writes and runs required tests, reviews the full diff, runs verification, and leaves changes uncommitted.
- [build-waves-plan](skills/build-waves-plan/SKILL.md) - Executes an approved plan, running wave plans through parallel implementer subagents with per-wave spec and quality reviews, fix loops, coordinator commits, and a resumable ledger; plans without waves run directly in one session.
- [easy-profiler-guide](skills/easy-profiler-guide/SKILL.md) - End-to-end guide for integrating and instrumenting the `easy_profiler` C++ library (v2.1.0) on Windows, Linux, and macOS, covering `EASY_*` macros, build integration, capturing and analyzing `.prof` files, and bundled summarize/compare scripts.
- [github](skills/github/SKILL.md) - GitHub operations via the `gh` CLI and REST/GraphQL APIs, covering repositories, commits, branches, pull requests, issues, Actions workflows, authentication, security, and troubleshooting.
- [github-deploy-win](skills/github-deploy-win/SKILL.md) - Deploys, redeploys, or uninstalls a web repository on a remote Windows 11 host using a per-repo GitHub Actions self-hosted runner, Docker Compose with named volumes, and a Cloudflare Tunnel while preserving shared host infrastructure.
- [init-project-docs](skills/init-project-docs/SKILL.md) - One-time initialization of the canonical `docs/` set (`ARCH`, `DECISIONS`, `GLOSSARY`, `ISSUES`, `NOTES`, `RUNBOOK`, `TECH_DEBT`, `TOOLS`) with embedded maintenance guides, registers the docs in the root `AGENTS.md`, and drafts initial content from the codebase.
- [qt-coding-guide](skills/qt-coding-guide/SKILL.md) - Modern Qt 6 and QML development guide for Windows with Visual Studio and MSBuild, covering strict MVVM separation, C++/QML integration, layouts and performance, and `qmllint`, `qmlcachegen`, `qmltyperegistrar`, `moc`, and `windeployqt`.
- [write-changelog](skills/write-changelog/SKILL.md) - Creates or updates a concise, user-facing `CHANGELOG.md` following Keep a Changelog 2.0.0, initializing a new changelog or appending user-relevant entries under Unreleased while preserving existing release history.
- [write-for-humans](skills/write-for-humans/SKILL.md) - Edits a target text to remove AI writing tells and hollow content while keeping its facts, voice, and protected content, across blog posts, emails, documentation, and other prose.
- [write-plan](skills/write-plan/SKILL.md) - Decomposes bug reports, issue tracker items, or refactors into a self-contained Implementation Plan saved in `.agents/plans/`, then pauses for user review without changing the codebase.
- [write-readme](skills/write-readme/SKILL.md) - Creates or updates a concise, user-facing `README.md` that takes a new reader from "What is this?" to a working first result, detecting create, update, or review mode and verifying commands, links, claims, and rendering.
- [write-spec](skills/write-spec/SKILL.md) - Interactive spec-grilling workflow that interviews the user in decision-tree rounds, writes or updates the canonical project spec (`docs/SPEC.md`) and a dated local snapshot under `.agents/specs/` before code is written.
- [write-waves-plan](skills/write-waves-plan/SKILL.md) - Decomposes large or multi-subsystem work into dependency-ordered, self-contained Work Waves saved in `.agents/plans/`, then pauses for review; each wave is designed to run independently without file-level merge conflicts.

## Agents
- [ask](agents/opencode/ask.md) - Read-only assistant that answers questions without modifying the codebase.
- [build plan](agents/opencode/build%20plan.md) - Executes an approved plan directly in one focused session; hands plans with Waves off to `build waves plan`.
- [build waves plan](agents/opencode/build%20waves%20plan.md) - Executes approved wave plans with parallel implementer subagents, per-wave spec and quality reviews, fix loops, coordinator commits, and a resumable ledger; plans without waves run directly in one session.
- [write plan](agents/opencode/write%20plan.md) - Decomposes work into a self-contained Implementation Plan in `.agents/plans/` and pauses for review via the question tool.
- [write waves plan](agents/opencode/write%20waves%20plan.md) - Decomposes large work into dependency-ordered Work Waves in `.agents/plans/` and pauses for review via the question tool.

## Special Instructions

### Synchronized sibling sets
- **Planning set:** `skills/write-waves-plan/SKILL.md` ↔ `skills/write-plan/SKILL.md`; `agents/opencode/write waves plan.md` ↔ `agents/opencode/write plan.md`.
- **Build set:** `skills/build-waves-plan/SKILL.md` ↔ `skills/build-plan/SKILL.md`; `agents/opencode/build waves plan.md` ↔ `agents/opencode/build plan.md`.

Within each set:
- The waves skill and non-waves skill are siblings that do nearly the same thing. The non-waves skill mirrors the inline flow of the waves skill verbatim. If you took out the references to waves in the waves skill (`## Waves`, `WAVE-XXX`, wave decomposition, wave workspaces, wave execution/ledger/review routing, and wave-plan handoff wording), the headings, ordering, rules, and prose must be identical to the non-waves skill. Do not independently rewrite shared passages.
- Each agent body mirrors its matching skill body, with the skill's general instructions mapped to specific OpenCode tools and permissions: interactive user questions → `question`; file-write tool → `write`/`edit`; read-only file inspection and search → `read`/`glob`/`grep`; read-only exploration subagents → `subagent` restricted to `explore`; read-only web/URL fetching → `webfetch`; shell inspection → `shell` limited to read-only use. Skill/agent handoffs use the matching OpenCode agent name, and frontmatter `permissions` must match the allowed capabilities (for example, planning agents allow `edit` only on `.agents/plans/*.md`). Keep the source skill's section order, rules, and wording; change only the tool/permission mapping.
- Whenever any one of the 4 files in a set is updated, update the other 3 in the same change. Use the waves skill as the source of truth for the shared inline flow; if an edit starts in another sibling, propagate the same wording back to the waves skill and forward to the remaining siblings so all 4 converge.

**Example:** Add a rule to `## Phase 2: Question Rounds` in `skills/write-waves-plan/SKILL.md`, copy it into `skills/write-plan/SKILL.md` at the same position with identical shared wording (omitting only wave-specific wording), then add the same rule to `agents/opencode/write waves plan.md` and `agents/opencode/write plan.md`, replacing only general tool terms with the concrete OpenCode tool names and keeping their permission frontmatter consistent.

**Validation pass (required before finishing any edit to a sibling file):** Re-read or diff all 4 files in the set and confirm:
1. The same change is present in all 4 files, or intentionally absent only where a wave-specific rule cannot apply to the non-waves sibling.
2. Removing wave references from the waves skill leaves the non-waves skill identical in headings, ordering, rules, and wording.
3. Each agent mirrors its skill with matching OpenCode tool names, agent handoffs, and permission frontmatter.
4. No shared passage was paraphrased or left stale in any sibling.
Fix any mismatch before reporting the edit complete.

## OpenCode Documentation References
Reference these docs whenever OpenCode tools and permissions are being configured, reviewed, or updated:
- [Agents](https://opencode.ai/docs/agents/)
- [Tools](https://opencode.ai/docs/tools/)
- [Permissions](https://opencode.ai/docs/permissions/)

## Code Style Guidelines
- Use descriptive variable names
- Follow existing patterns in the codebase
- Extract complex conditions into meaningful boolean variables

## Common Workflows
- **"install agents" / "install agent X":** copy and overwrite the matching agent(s) in `~\.config\opencode\agents`.
- **"install skills" / "install skill X":** ensure the working tree is clean. If dirty, ask the user to commit and push; stop if they decline. Otherwise install using the `npx skills add ...` commands in the README. Never copy skills directly.
