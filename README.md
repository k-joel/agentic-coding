# agentic-coding

> A curated collection of **Agent Skills** and **OpenCode agents** — self-contained playbooks that
> teach AI coding agents how to handle specific tasks, from GitHub operations and deployment to
> planning, audits, specs, Qt 6, and C++ profiling.

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

Each skill is a directory with a `SKILL.md` that an agent loads on demand, plus optional
`scripts/`, `references/`, and `assets/` to back it up. Skills are written to be precise,
opinionated, and grounded in real, validated workflows.

## Installation

Install any skill with the `skills` CLI:

```bash
npx skills add k-joel/agentic-coding --skill <skill-name>
```

## Skills

First-party skills maintained in this repository:

- **[ask](skills/ask/)** — Read-only technical Q&A mode. Explains code, concepts, and architecture grounded in the actual codebase, and recommends changes without modifying files or running state-changing commands.

  ```bash
  npx skills add k-joel/agentic-coding --skill ask
  ```

- **[audit-codebase](skills/audit-codebase/)** — Read-only full-codebase audit. Finds concrete bugs, security and reliability risks, performance bottlenecks, architectural problems, duplication, and AI code smells, then reports prioritized, evidence-backed findings.

  ```bash
  npx skills add k-joel/agentic-coding --skill audit-codebase
  ```

- **[audit-skill](skills/audit-skill/)** — Audits a skill directory's `SKILL.md` and supporting files for conflicts, redundancy, trigger quality, broken paths, permission friction, efficiency, and safety. Guides the user through fixing findings in batched, approval-only rounds.

  ```bash
  npx skills add k-joel/agentic-coding --skill audit-skill
  ```

- **[blender-uber-guide](skills/blender-uber-guide/)** — Complete Blender 5.3+ reference guide for the official Blender Lab MCP. A lean router loads only the on-demand workflow guides a task needs — 28 references covering modeling, sculpting, materials, lighting, rendering, rigging, animation, export, and more — starting with an MCP setup and preflight guide when the connection is unverified.

  ```bash
  npx skills add k-joel/agentic-coding --skill blender-uber-guide
  ```

- **[build-plan](skills/build-plan/)** — Executes an approved implementation plan from `.agents/plans/` or a named path. Plans with a `## Tasks` section run through staged task orchestration with parallel implementer subagents, per-task spec and quality reviews, fix loops, orchestrator commits, and a resumable progress log; plans without `## Tasks` execute directly in the current session, leaving changes uncommitted.

  ```bash
  npx skills add k-joel/agentic-coding --skill build-plan
  ```

- **[easy-profiler-guide](skills/easy-profiler-guide/)** — End-to-end guide for integrating and instrumenting the `easy_profiler` C++ library (v2.1.0) on Windows, Linux, and macOS. Covers the `EASY_*` macros, build integration, capturing and analyzing `.prof` files, and bundled scripts that summarize and compare captures.

  ```bash
  npx skills add k-joel/agentic-coding --skill easy-profiler-guide
  ```

- **[github](skills/github/)** — GitHub operations via the `gh` CLI and REST/GraphQL APIs. Covers repositories, commits, branches, pull requests, issues, Actions workflows, authentication, security, and troubleshooting.

  ```bash
  npx skills add k-joel/agentic-coding --skill github
  ```

- **[github-deploy-win](skills/github-deploy-win/)** — Deploys, redeploys, or uninstalls a web repository on a remote Windows 11 host. Uses a per-repo GitHub Actions self-hosted runner, Docker Compose with named volumes, and a Cloudflare Tunnel while preserving shared host infrastructure.

  ```bash
  npx skills add k-joel/agentic-coding --skill github-deploy-win
  ```

- **[init-project-docs](skills/init-project-docs/)** — One-time initialization of the canonical `docs/` set (`ARCH`, `DECISIONS`, `GLOSSARY`, `ISSUES`, `NOTES`, `RUNBOOK`, `TECH_DEBT`, `TOOLS`) with embedded maintenance guides. Registers the docs in the root `AGENTS.md` and drafts initial content from the codebase.

  ```bash
  npx skills add k-joel/agentic-coding --skill init-project-docs
  ```

- **[qt-coding-guide](skills/qt-coding-guide/)** — Modern Qt 6 and QML development guide for Windows with Visual Studio and MSBuild. Covers strict MVVM separation, C++/QML integration, layouts and performance, and the `qmllint`, `qmlcachegen`, `qmltyperegistrar`, `moc`, and `windeployqt` tooling.

  ```bash
  npx skills add k-joel/agentic-coding --skill qt-coding-guide
  ```

- **[write-changelog](skills/write-changelog/)** — Creates or updates a concise, user-facing `CHANGELOG.md` following Keep a Changelog 2.0.0. Initializes a new changelog or appends user-relevant entries under Unreleased while preserving existing release history.

  ```bash
  npx skills add k-joel/agentic-coding --skill write-changelog
  ```

- **[write-evals](skills/write-evals/)** — Builds, runs, grades, and iterates evals ("agent unit tests") for skills, agents, prompts, workflows, and coding tasks. Defines capability and regression evals before coding, writes `evals/evals.json` cases, runs with-target vs baseline trials, grades outputs, aggregates benchmarks with pass@k/pass^k metrics, and reviews results in the eval viewer.

  ```bash
  npx skills add k-joel/agentic-coding --skill write-evals
  ```

- **[write-for-humans](skills/write-for-humans/)** — Edits a target text to remove AI writing tells and hollow content while keeping its facts, voice, and protected content. Covers blog posts, emails, documentation, and other prose.

  ```bash
  npx skills add k-joel/agentic-coding --skill write-for-humans
  ```

- **[write-plan](skills/write-plan/)** — Decomposes bug reports, issue tracker items, or refactors into a self-contained Implementation Plan saved in `.agents/plans/`. Pauses for user review without changing the codebase; after acceptance, assesses complexity and, when decomposition is warranted, asks the user before rewriting complex plans into dependency-ordered task plans (`## Tasks`) for orchestrated execution, then stops with a fixed handoff template for starting execution in build-plan mode. Never executes the plan in the write-plan session.

  ```bash
  npx skills add k-joel/agentic-coding --skill write-plan
  ```

- **[write-readme](skills/write-readme/)** — Creates or updates a concise, user-facing `README.md` that takes a new reader from "What is this?" to a working first result. Handles create, update, and review modes, preserves accurate existing content, and verifies commands, links, claims, and rendering.

  ```bash
  npx skills add k-joel/agentic-coding --skill write-readme
  ```

- **[write-spec](skills/write-spec/)** — Interactive spec-grilling workflow that interviews the user in decision-tree rounds. Writes or updates the canonical project spec (`docs/SPEC.md`) and a dated local snapshot under `.agents/specs/` before code is written.

  ```bash
  npx skills add k-joel/agentic-coding --skill write-spec
  ```

## Opencode Agents

The `agents/opencode/` directory contains primary OpenCode agents that wrap the paired skills above — loading the exact skill ID first and hard stopping if it is unavailable. Copy an agent file into your OpenCode agent configuration together with its paired skill to use it.

- **[ask](agents/opencode/ask.md)** — Read-only assistant that answers questions without modifying the codebase.
- **[build plan](agents/opencode/build%20plan.md)** — Build Plan mode for the `build-plan` skill: executes approved plans directly or runs staged task orchestration for plans with `## Tasks`.
- **[write plan](agents/opencode/write%20plan.md)** — Write Plan mode for the `write-plan` skill: creates or updates Implementation Plans and handles user-confirmed post-accept task decomposition.

## Using a skill

Skills are designed to be loaded by an agent at the moment they become relevant:

- **Automatic** — an agent reads each skill's `description` and loads it when the task matches
  (for example, `qt-coding-guide` loads whenever Qt/QML code is written or reviewed).
- **Explicit** — invoke a skill directly with its name (e.g. `/ask how does this work?`).

Once loaded, follow the skill's `SKILL.md`. Skills that ship `scripts/` reference them by path
(`<skill-dir>/scripts/...`) so they run anywhere without installation.

> [!TIP]
> Skills are self-contained: copy any skill directory into your agent's skills folder to use it
> in another project.
