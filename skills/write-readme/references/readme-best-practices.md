# README best practices

How to write, or generate, a README that takes a new user from "What is this?" to a working first result. It applies whether a person or an AI tool does the writing.

## Contents

1. [Two rules that come first](#1-two-rules-that-come-first)
2. [Sections and their order](#2-sections-and-their-order)
3. [Section by section](#3-section-by-section)
4. [Formatting](#4-formatting)
5. [How to generate a README](#5-how-to-generate-a-readme)
6. [Keeping it accurate](#6-keeping-it-accurate)
7. [Template](#7-template)
8. [Checklist before publishing](#8-checklist-before-publishing)
9. [Common pitfalls](#9-common-pitfalls)

## 1. Two rules that come first

### Write for the user

**The README must be written for someone who is technically minded and wants to use the project, not for someone who already knows its internals or jargon.** This reader is comfortable with a terminal, package managers and code samples. They have never seen your code and don't know what your team calls things.

- Skip explanations of general tools (what Git is). Do say which tools they need, and which versions.
- Use an internal name only if the user has to type it or will see it on screen, and define it in plain words the first time.
- Describe features by what the user can do with them, not by how they are built.
- Establish the adoption path: an individual developer installing for themselves, a company or procurement evaluation, or both. A procurement reader needs verifiable trust, support and security facts; a solo developer needs a fast path to a working result.

### Keep contributor material out

A README has **no project structure section and no contribution section**. That material belongs in the project's other documentation.

| Content | Belongs in |
|---|---|
| Folder layout, design decisions, internal data flow, system diagrams | Architecture documentation |
| Development setup, building from source, tests, code style, pull requests, releases | Contribution guide |
| Instructions for AI coding agents | Agent instructions |
| Vulnerability handling and development security standards | Security policy |
| Long reference material and tutorials | Reference docs or wiki |
| Version history | Changelog or release notes |
| Full community health, support and security policies | Their own recognized files (for example `CONTRIBUTING.md`, `CODE_OF_CONDUCT.md`, `SUPPORT.md`, `SECURITY.md`), linked rather than inlined |

The test for any paragraph: **would someone who only ever uses this project need it?** If not, move it.

Building or deploying stays in the README only when it is how users get the product, such as a self-hosted app with no published package or image. When a docs site exists, keep the README a front door that links to it rather than mirroring it.

### Find documents before linking to them

A one-line link to one of these documents, in a list of further documentation, is fine. None of them gets a heading of its own.

Their names and locations differ between projects. Whether you are a person or an AI agent, **you must find the actual document in the project before you link to it**:

1. Check the project's agent instructions (such as `AGENTS.md`), which may say where documentation lives.
2. If they don't, search `docs/`, the repository root and similar places.
3. Open the document and confirm it covers what you are linking to.
4. Link to it with a relative path.

If no suitable document exists, leave the link out and tell the project owner. Don't guess a file name, and don't move the material into the README instead.

## 2. Sections and their order

The order follows the reader's questions: What is it? Is it for me? Can I run it? How do I use it? What if it breaks? Am I allowed to use it?

### Always include

| Section | Question it answers |
|---|---|
| Title and summary | What is this, and why would I want it? |
| Requirements | Will it work in my environment? |
| Installation | How do I get it? |
| Quick start | How do I see it work? |
| Usage | How do I do the things I came for? |
| Getting help | Where do I go when I'm stuck? |
| License | What am I allowed to do with it? |

For a very small project, Requirements can be one line under Installation, and Quick start and Usage can be one section.

### Include when they apply

| Section or element | Include it when |
|---|---|
| Screenshot or demo | The output is visual, or seeing it explains it faster |
| Badges | They carry facts that affect the decision to use the project |
| Features and limitations | The summary can't show the scope |
| Configuration | Users can or must change settings |
| Security and privacy | It needs elevated permissions, handles sensitive data or sends data elsewhere |
| Trust signals | The audience includes company or procurement evaluators, and real support, cadence, security or governance facts apply |
| Troubleshooting | You know of real, recurring problems |
| Upgrading | New versions can break existing setups |
| Documentation links | More detail exists elsewhere, including a docs site the README should route to |
| Acknowledgements | You owe credit (keep it short, near the end) |

Leave out any section you have nothing real to put in. An empty heading or "Coming soon" costs the reader time.

Keep the README scannable and progressive: a reader should be able to stop after any section and have a working setup for that level of use. As a working target, aim for no more than about 250 lines for tools and libraries and 350 for large surfaces; when a section grows past a screen, move detail to a linked document and leave a one-line pointer. Avoid a wall of marketing bullets (more than about six); fold real capabilities into the sections that demonstrate them.

## 3. Section by section

### Title and summary

Give the name, then one to three sentences covering what it does, who it is for and what problem it solves. Say *what* before *why*.

> **Before:** Hydra is a DAG-based orchestrator that hydrates shards via the Reaper daemon.
>
> **After:** acme-backup copies your PostgreSQL database to cloud storage on a schedule, so you can restore it after data loss.

Prefer facts to adjectives. "Fast" means little; a measured number with a link to how it was measured means something.

If the project is experimental, unmaintained or deprecated, say so here, not at the bottom. State the honest status: early beta, actively maintained, stable or feature-frozen, seeking maintainers, unmaintained, or deprecated. Never claim "production ready", "battle-tested", user counts, performance figures, or compatibility without a verifiable source; an overstated claim is disproved by one glance at the commit history.

### Screenshot or demo

- Show real output. One clear image usually does more than several.
- Add alt text that says what the image shows.
- Put commands and other copyable text in code blocks, never in images.
- Keep existing project art when it applies, and keep images small and legible at embed scale.

### Badges

Badges are optional. Each badge should answer a user's question: latest version, supported platforms, build status, license. Keep to a handful — at most four by default — and justify each by the reader question it answers. Prefer dynamic, third-party assessment signals (CI status, published version, runtime or platform support, license) over conventional badges that only state intent. Never hardcode versions into badge URLs; use the repository's actual workflow filename and default branch, and verify every badge renders rather than showing an "invalid" card. A broken or stale badge is worse than none.

### Features and limitations

List capabilities in the user's terms. Also state the important things it does *not* do, when to use something else, and how it differs from alternatives readers may already know, so readers can rule it out quickly.

List only facts: avoid vague lines ("various improvements", "simple", "powerful", "seamless"), marketing hype, and "fast" or "easy" without checkable support. Explain a limitation or trade-off when its importance is not obvious. Never repeat unsourced README folklore statistics or promise percentage lifts; cite only measured facts.

### Requirements

List operating systems, runtimes with minimum versions, required services, accounts and unusual hardware. Put this before installation so nobody gets halfway and stops.

### Installation

- Lead with the simplest supported route: package manager, release download or container image. Use `git clone` only if there is no other way.
- Include every step, in order, starting from a clean machine.
- Label platform differences clearly, with a separate block for each.
- End with a command that confirms the install worked, and show what success looks like.

### Quick start

Give the smallest complete example that does something useful. It must work when copied and pasted. Say what it does, then show the expected result.

```bash
acme-backup run --database mydb
```

```text
Backup complete: mydb-2026-12-23.sql.gz
```

### Usage

Organize by task ("Restore a backup"), not by internal module. Cover the few things most users do and link to reference docs for the rest.

| Project type | What Usage should show |
|---|---|
| Library | Import, a minimal working snippet, the main calls and what they return |
| Command-line tool | The common commands and options, with output |
| App or service | How to start it, first-time setup, the core workflow |
| Web API | How to authenticate, one request and its response, common errors |

For platform ecosystems, include the real install line and a compiling or runnable sample, then link the API reference.

### Configuration

Put required settings first. A table works well:

| Setting | Type | Default | What it does |
|---|---|---|---|
| `BACKUP_BUCKET` | text | none (required) | Where backup files are stored |
| `BACKUP_KEEP_DAYS` | number | `30` | How long old backups are kept |

If the table grows past about a screen, keep the essential settings here and move the full list to `docs/`.

**Secrets:** never put real passwords, keys or tokens in a README, including "demo" ones that work. Use obvious placeholders and explain how users get their own. Prefer environment variables, config files or prompts to passwords typed as command arguments, which can end up in shell history and process lists.

### Security and privacy

Tell users what affects them: permissions the project needs, data it collects or sends, how to turn off telemetry and how to report a vulnerability privately (link to the project's security policy). Put full security, support and community policies in their own files and link them rather than inlining long policy text.

### Troubleshooting

For each entry, give the exact error message or symptom (so it can be searched), the cause and the fix.

### Getting help

Keep it concise: where to ask questions, where to report bugs, where to report security issues, and what to include in a report.

### Trust signals for company or procurement readers

When the audience includes company or procurement evaluators, add real, verifiable trust signals where they apply: support expectations, release cadence, security policy and vulnerability handling, supply-chain attestations, named adopters (only with approval), governance and maintainer depth, or foundation affiliation. Prefer low-cost factual signals such as support expectations and release cadence. Include only what is true and approved; omit anything blocked by legal or policy constraints rather than listing it as future work.

### License

Name the license and link to the project's license file; don't paste the full text. Without a license, others generally have no permission to reuse the code. If the project has none, tell the owner rather than picking one yourself.

## 4. Formatting

- Name the file `README.md` and put it at the repository root. Keep one rendered README: where a code host prefers a `.github/` copy, the root copy is what registries and mirrors publish, so two copies silently diverge.
- In a monorepo, keep the root README as a router to the per-package READMEs rather than covering every package inline.
- Use one top-level heading and don't skip heading levels.
- Keep paragraphs short. Use numbered lists for ordered steps and tables for settings.
- Tag code blocks with a language. Leave out `$` prompts so commands paste cleanly, and put output in a separate block.
- GitHub builds a table of contents from your headings automatically. Add your own only if the README is long or is mostly read somewhere without one.
- Use relative links for files in the same repository. If the README is also shown on a package registry or mirror, check the links and images there, and use full URLs where relative ones break. Do not rely on raw HTML that registry or mirror pages strip.
- Write about what the project is and does in the present tense. No changelog-speak ("now supports", "new in 3.2", "coming soon").

### Repository furniture around the README

The repository description, website link, topics and social preview are often the first text a reader sees before opening the page. Keep them aligned with the README's positioning and chosen one-liner.

## 5. How to generate a README

1. **Define the reader and their first task.** Done when you can finish the sentence "A ___ wants to ___." Also establish the adoption path (individual developer, company or procurement evaluation, or both) and identify the alternatives readers already know.
2. **If positioning is unclear, test candidate one-liners.** Draft three on different axes (what it does mechanically, what problem it removes, what it lets the reader stop using), present their trade-offs and a recommendation, and wait for the user's choice before drafting. Keep the chosen positioning consistent in the summary and repository furniture.
3. **Collect facts from the project.** Check the agent instructions, existing docs, package manifest, license file, command help output, config and example environment files, examples, tests, releases and common issues. Done when you have the facts for every planned section.
4. **Draft in the order above,** using the template in section 7.
5. **Hunt for jargon.** List every term a newcomer would not know, then replace or define each one.
6. **Verify claims and test it.** Check every command, flag, default, environment variable, config key, endpoint, symbol, path, version requirement and behavioral claim against its source. Follow the README on a clean machine or container, using only what is written. Done when you reach the quick start result without outside knowledge, code samples compile or typecheck, links and images work, and badges render. If credentials or hardware block execution, validate flags against real `--help` output and mark the command unverified; otherwise, if you cannot execute commands, say so and ask the user to run the sequence; never mark a check passed on inspection.
7. **Run the cold-reader test.** With a fresh person or agent that has no repository context, ask in about 60 seconds: what is the project, who is it for, what do I run first, where do I get help, and what license applies? Fix any wrong answer before publishing; if no fresh reader is available, note that the check was not run.
8. **Cut.** Move contributor material to its own file and delete empty sections and leftover placeholders. Remove or downgrade any claim you could not verify; never invent status, user counts, performance figures or compatibility.

### If an AI tool writes the draft

Generated READMEs can read well and still be wrong. Have the tool read this guide and follow the steps above, then review and test the result yourself. A short prompt works:

```text
Write README.md for this project by following the README best practices guide.
Use only commands, options, links and features found in the repository.
Mark missing facts with "TODO: <question>", list what you left out, and
find and open every linked document before linking it.
```

## 6. Keeping it accurate

- Update the README in the same change that alters behavior.
- Where practical, run the install and quick start commands in CI, and check links, images and badges automatically.
- Verify factual claims against source code, manifests, command help or the changelog before publishing and after behavior changes; remove or downgrade anything unverifiable.
- Don't copy what goes stale, such as every command option or the current version number. Link to it or let a badge show it.
- A short, correct README beats a long, outdated one. Start small and add what users ask about.
- After publishing, useful early signals are support questions per month and download or clone-to-visitor conversion rate. Compare full periods before and after a change and note confounders rather than claiming causality; avoid stars as a success metric because they are cumulative and noisy rather than a reliable quality signal.

## 7. Template

Replace everything in angle brackets and delete what doesn't apply.

````markdown
# <Project name>

<What it does, who it is for and what problem it solves, in 1-3 sentences.>

![<What the screenshot shows>](<path/to/screenshot.png>)

## Features

- <Something the user can do>
- <Something else the user can do>

Not supported: <important limits>.

## Requirements

- <Operating system>
- <Runtime and minimum version>
- <Account or service, if any>

## Installation

```bash
<install command>
```

Check that it worked:

```bash
<version or health check command>
```

```text
<expected output>
```

## Quick start

<One sentence on what this example does.>

```bash
<command>
```

```text
<expected output>
```

## Usage

### <Task the user wants to do>

```bash
<command>
```

<What happens.>

## Configuration

| Setting | Type | Default | What it does |
|---|---|---|---|
| `<NAME>` | <type> | `<default>` | <effect> |

## Troubleshooting

### <Exact error message or symptom>

<Cause and fix.>

## Getting help

- Questions: <link>
- Bugs: <link>
- Security issues: <private contact, or link to the security policy you found>

## Documentation

- [<Guide name>](<path to the document you found>)

## License

<License name>. See the [full license](<path to the license file>).
````

## 8. Checklist before publishing

- [ ] The first few lines say what it does and who it is for, and the reader and their first task are defined.
- [ ] Status is honest, with no unsupported "production ready", performance, compatibility or user-count claims.
- [ ] Every project-specific term is defined or removed.
- [ ] There is no project structure section and no contribution section; the README stays within a scannable length or moves overflow to docs.
- [ ] Requirements and versions are stated before installation.
- [ ] Every command, flag, default, environment variable, config key, endpoint, symbol, path, version requirement and behavioral claim was verified against its source.
- [ ] Every command has been run on a clean environment (or inability to execute was stated and the user asked to verify), and code samples compile or typecheck.
- [ ] Expected results are shown for install and quick start.
- [ ] No real secrets, private URLs or personal data appear.
- [ ] No placeholders, TODOs or empty headings remain.
- [ ] Every linked project document was found and opened, not assumed.
- [ ] Relative links resolve, external links are non-404, images have alt text, and badges render without an invalid card.
- [ ] Links, images and formatting work everywhere the README is shown, including package registry or mirror renders, and only one rendered README exists.
- [ ] A cold reader answered the five key questions, or no fresh reader was available and that is noted.
- [ ] There is a way to get help and a stated license.

## 9. Common pitfalls

Rules elsewhere cover most traps; these cross-cutting ones are worth a final check:

- Rewriting a README before finding what actually blocks a new reader, such as a broken install, unverified claims, missing status or unclear positioning.
- Describing motivation, challenges, lessons learned or future plans instead of the problem the project solves and its current status.
- Adding developer recipes so AI agents can find them; put recipes in contributor documentation or agent instructions.
