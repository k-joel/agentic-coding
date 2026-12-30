# Memory

## Project Overview
This repository is a curated collection of self-contained Agent Skills (`skills/<skill-name>/SKILL.md` plus optional `scripts/`, `references/`, and `assets/`) and OpenCode agents (`agents/opencode/`). Skills are loaded on demand by agents and may be installed individually with the `skills` CLI. See @README.md for the full project overview and usage instructions.

## Skills
- [ask](skills/ask/SKILL.md) - Read-only technical Q&A mode that explains code, concepts, and architecture grounded in the codebase without modifying files or running state-changing commands.
- [audit-codebase](skills/audit-codebase/SKILL.md) - Read-only full-codebase audit that finds concrete bugs, security and reliability risks, performance bottlenecks, architectural problems, duplication, and AI code smells, then reports prioritized, evidence-backed findings.
- [audit-skill](skills/audit-skill/SKILL.md) - Audits a skill directory's `SKILL.md` and supporting files for conflicts, redundancy, trigger quality, broken paths, permission friction, efficiency, and safety, then guides the user through approval-only fixes.
- [blender-uber-guide](skills/blender-uber-guide/SKILL.md) - Complete Blender 5.3+ reference guide for the official Blender Lab MCP: a lean router to 28 on-demand workflow guides, starting with an MCP setup and preflight guide, plus bundled `bpy` scripts and assets.
- [build-plan](skills/build-plan/SKILL.md) - Executes an approved implementation plan from `.agents/plans/` or a named path. Plans with a `## Tasks` section run through staged task orchestration with parallel implementer subagents, per-task spec and quality reviews, fix loops, orchestrator commits, and a resumable progress log; plans without `## Tasks` execute directly in the current session.
- [easy-profiler-guide](skills/easy-profiler-guide/SKILL.md) - End-to-end guide for integrating and instrumenting the `easy_profiler` C++ library (v2.1.0) on Windows, Linux, and macOS, covering `EASY_*` macros, build integration, capturing and analyzing `.prof` files, and bundled summarize/compare scripts.
- [github](skills/github/SKILL.md) - GitHub operations via the `gh` CLI and REST/GraphQL APIs, covering repositories, commits, branches, pull requests, issues, Actions workflows, authentication, security, and troubleshooting.
- [github-deploy-win](skills/github-deploy-win/SKILL.md) - Deploys, redeploys, or uninstalls a web repository on a remote Windows 11 host using a per-repo GitHub Actions self-hosted runner, Docker Compose with named volumes, and a Cloudflare Tunnel while preserving shared host infrastructure.
- [init-project-docs](skills/init-project-docs/SKILL.md) - One-time initialization of the canonical `docs/` set (`ARCH`, `DECISIONS`, `GLOSSARY`, `ISSUES`, `NOTES`, `RUNBOOK`, `TECH_DEBT`, `TOOLS`) with embedded maintenance guides, registers the docs in the root `AGENTS.md`, and drafts initial content from the codebase.
- [qt-coding-guide](skills/qt-coding-guide/SKILL.md) - Modern Qt 6 and QML development guide for Windows with Visual Studio and MSBuild, covering strict MVVM separation, C++/QML integration, layouts and performance, and `qmllint`, `qmlcachegen`, `qmltyperegistrar`, `moc`, and `windeployqt`.
- [write-changelog](skills/write-changelog/SKILL.md) - Creates or updates a concise, user-facing `CHANGELOG.md` following Keep a Changelog 2.0.0, initializing a new changelog or appending user-relevant entries under Unreleased while preserving existing release history.
- [write-evals](skills/write-evals/SKILL.md) - Builds, runs, grades, and iterates evals ("agent unit tests") for skills, agents, prompts, workflows, and coding tasks: capability and regression evals, `evals/evals.json` cases, with-target vs baseline trials, code/rule/model/human graders, benchmark aggregation, eval viewer, and pass@k/pass^k metrics.
- [write-for-humans](skills/write-for-humans/SKILL.md) - Edits a target text to remove AI writing tells and hollow content while keeping its facts, voice, and protected content, across blog posts, emails, documentation, and other prose.
- [write-plan](skills/write-plan/SKILL.md) - Decomposes bug reports, issue tracker items, or refactors into a self-contained Implementation Plan saved in `.agents/plans/`, pauses for user review, then assesses accepted-plan complexity and, when decomposition is warranted, asks the user before rewriting complex plans into dependency-ordered task plans (`## Tasks`) without changing the codebase; stops with a fixed handoff template for starting execution in build-plan mode.
- [write-readme](skills/write-readme/SKILL.md) - Creates or updates a concise, user-facing `README.md` that takes a new reader from "What is this?" to a working first result, detecting create, update, or review mode and verifying commands, links, claims, and rendering.
- [write-spec](skills/write-spec/SKILL.md) - Interactive spec-grilling workflow that interviews the user in decision-tree rounds, writes or updates the canonical project spec (`docs/SPEC.md`) and a dated local snapshot under `.agents/specs/` before code is written.

## Agents
- [ask](agents/opencode/ask.md) - Read-only assistant that answers questions without modifying the codebase.
- [build plan](agents/opencode/build%20plan.md) - Build Plan mode for the build-plan skill: executes approved plans directly or runs staged task orchestration for plans with `## Tasks`; hard stops if the skill is unavailable.
- [write plan](agents/opencode/write%20plan.md) - Write Plan mode for the write-plan skill: creates or updates Implementation Plans, handles user-confirmed post-accept task decomposition, then stops with the fixed handoff template to start execution in build-plan mode; hard stops if the skill is unavailable.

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
