---
name: github
description: "Perform GitHub operations end to end: create, clone, and configure repositories; commit, branch, push, and open, review, and merge pull requests; create and triage issues; and work with the GitHub REST and GraphQL APIs and GitHub Actions. Use this skill whenever the user wants to do something with GitHub — authenticating the GitHub CLI or a token, publishing local code to a repository, managing branches or pull requests, filing or closing issues, authoring or fixing Actions workflows, or diagnosing permissions, rate limits, and API errors. Covers both `gh`/git command-line workflows and direct API calls, and is preferred over ad-hoc curl or guesswork for any substantive GitHub task. For purely local git operations with no GitHub remote, use standard git commands without loading this skill."
---

# GitHub Operations Skill

## Quick Start

### Authentication

Prefer the GitHub CLI (`gh`) — it handles auth, pagination, and formatting, avoiding manual token and raw HTTP management.

1. **GitHub CLI (`gh`)** — preferred for interactive and scripted use
2. **Personal Access Token (PAT)** — for direct REST/GraphQL calls and headless automation
3. **SSH Keys** — for git-only operations over SSH

Set up and verify `gh` auth:

```bash
gh auth login                 # interactive login (browser or token)
gh auth status                # confirm the active account and scopes
gh auth token                 # print the token gh is using (for use with curl)
```

For headless/CI use, skip the interactive login and provide a token through the environment instead — `gh` reads `GH_TOKEN` (preferred) or `GITHUB_TOKEN`:

```bash
export GH_TOKEN=ghp_your_token
gh api user                   # works without any interactive step
```

### Token choice

- **Fine-grained PAT** is the recommended default. It has a 30-day default expiry, scoped repository/organization permissions, and is authorized for SAML SSO at creation time. Use it unless a needed capability is not yet covered.
- **Classic PAT** is the fallback (e.g. write access to public repos not owned by the authenticated user, or the few endpoints fine-grained tokens do not cover). Classic tokens left unused for a year are auto-revoked.
- In GitHub Actions, use the built-in `GITHUB_TOKEN` — never a long-lived PAT — and grant it least privilege via the `permissions:` key.

See `references/permissions.md` for the full scope/permission reference.

## Repository Operations

### Creating a Repository

**Using GitHub CLI (preferred):**
```bash
gh repo create my-test-repo --public --description "My test repository"
# useful flags: --add-readme, --gitignore <name>, --license <spdx>, --clone, --source <dir>
```

**Using GitHub API (curl):**
```bash
curl -X POST \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Accept: application/vnd.github+json" \
  -H "X-GitHub-Api-Version: 2026-03-10" \
  https://api.github.com/user/repos \
  -d '{"name":"my-test-repo","description":"My test repository","private":false}'
```

### Cloning a Repository
```bash
git clone https://github.com/username/repository.git
# or with SSH
git clone git@github.com:username/repository.git
```

## Git Operations

### Initializing and Committing
```bash
# Initialize repository
git init

# Add files
git add .

# Commit changes
git commit -m "Initial commit"

# Set remote origin
git remote add origin https://github.com/username/repository.git

# Push to GitHub
git push -u origin main
```

### Branch Management
```bash
# Create and switch to a new branch
git switch -c feature-branch

# Switch branches
git switch main

# Merge branches
git merge feature-branch

# Delete branch
git branch -d feature-branch
```

## Pull Requests

### Creating a Pull Request
```bash
# Using GitHub CLI
gh pr create --title "Feature implementation" --body "Description of changes"

# List pull requests
gh pr list

# View specific PR
gh pr view 123
```

### Reviewing and Merging
```bash
# Review PR
gh pr review 123 --approve --body "Looks good!"

# Merge PR (--merge, --squash, or --rebase; --delete-branch cleans up)
gh pr merge 123 --squash
```

## Issues Management

### Creating Issues
```bash
gh issue create --title "Bug report" --body "Description of the bug"
```

### Listing and Managing Issues
```bash
# List issues
gh issue list

# View issue
gh issue view 456

# Close issue
gh issue close 456 --comment "Fixed in PR #123"
```

## GitHub API Operations

### Request headers

Send `User-Agent` (required), `Authorization: Bearer <token>` (a JWT must use `Bearer`), `Accept: application/vnd.github+json`, and `X-GitHub-Api-Version: 2026-03-10`. See `references/api-reference.md` for header details, token forms, and version fallback behavior.

### Using `gh api` instead of raw curl

`gh api` attaches auth and headers and handles pagination:

```bash
gh api repos/{owner}/{repo}                       # REST
gh api --paginate /user/repos                     # auto-paginate
gh api graphql -f query='query { viewer { login } }'   # GraphQL
```

### Common API Endpoints

- **User repos**: `GET /user/repos`
- **Create repo**: `POST /user/repos` (org: `POST /orgs/{org}/repos`)
- **Get repo**: `GET /repos/{owner}/{repo}`
- **Create issue**: `POST /repos/{owner}/{repo}/issues`
- **Create PR**: `POST /repos/{owner}/{repo}/pulls`
- **Merge PR**: `PUT /repos/{owner}/{repo}/pulls/{pull_number}/merge`
- **Branch protection**: `PUT /repos/{owner}/{repo}/branches/{branch}/protection`

See `references/api-reference.md` for payloads, rate limits, and pagination.

## GitHub Actions

### Basic Workflow File

Pin third-party actions to a full commit SHA in security-sensitive repos. Current majors run on the Node 24 runtime.

```yaml
name: CI

on: [push, pull_request]

permissions:
  contents: read

jobs:
  build:
    runs-on: ubuntu-latest

    steps:
    - uses: actions/checkout@v7

    - name: Setup Node.js
      uses: actions/setup-node@v7
      with:
        node-version: '24'

    - name: Install dependencies
      run: npm ci

    - name: Run tests
      run: npm test
```

### Current major versions of common official actions

| Action | Current major |
|---|---|
| `actions/checkout` | `v7` |
| `actions/setup-node` | `v7` |
| `actions/setup-python` | `v7` |
| `actions/github-script` | `v9` |
| `actions/upload-artifact` | `v7` |
| `actions/download-artifact` | `v8` |

Verify before pinning — majors move. `actions/github-script@v9` removed `require('@actions/github')`; use the injected `getOctokit` for extra clients.

### Workflow security

- **Grant least privilege** with `permissions:` at workflow or job level (e.g. `contents: read` by default, `issues: write` only where needed).
- **Use OIDC for cloud deploys** instead of long-lived secrets: add `permissions: id-token: write` and use the provider's official login action.
- **Never interpolate untrusted input into `run:` blocks** — `${{ github.event.* }}` fields like `title` and `body` are attacker-controlled. Pass them through `env:` and reference the shell variable instead.
- **Avoid `pull_request_target`** (and checking out fork code in it) — it runs with elevated privileges and enables "pwn request" attacks. GitHub blocks `pull_request_target` by default in public repositories.

See `references/workflows.md` for full PR and CI workflow steps, PR/issue templates, deployment examples, and branch-protection checklists.

## Security Best Practices

1. **Never commit secrets** - Use GitHub Secrets / OIDC for sensitive data
2. **Use .gitignore** - Exclude sensitive files and build artifacts (starter template: `assets/.gitignore`)
3. **Branch protection** - Enable branch protection rules (or rulesets) for the main branch
4. **Code scanning** - Enable GitHub Code Scanning for security analysis
5. **Dependabot** - Enable Dependabot for dependency updates
6. **Least-privilege tokens** - Prefer fine-grained PATs and scope them down

## Troubleshooting

### Common Issues

1. **Authentication failed** - Verify the token is valid and has the required scopes/permissions (`gh auth status`)
2. **Permission denied (403)** - Check repository access rights and whether a rate limit was hit
3. **Resource not accessible by integration** - The token's permissions are insufficient (common with `GITHUB_TOKEN`)
4. **Merge conflicts** - Resolve conflicts before merging
5. **Large files** - Use Git LFS for large files

### Debugging Commands
```bash
# Check git status
git status

# View git log
git log --oneline

# Check remote URLs
git remote -v

# Test GitHub CLI authentication
gh auth status

# Check rate limit (does not consume the primary quota)
gh api /rate_limit
```

## Scripts

Both scripts require Python 3. `create_repo.py` also needs the `requests` package and reads its token from `GH_TOKEN` or `GITHUB_TOKEN`.

- `scripts/create_repo.py` - Create a user repository through the REST API. Set `GH_TOKEN` or `GITHUB_TOKEN`, then run `python scripts/create_repo.py --help` for options (`--name`, `--description`, `--private`, `--add-readme`, `--gitignore <template>`). Example: `python scripts/create_repo.py --name my-repo --description "My repo" --private`
- `scripts/push_commit.py` - Commit and push local changes. Use `--init` to initialize a non-repo directory first, `--all` to include untracked files, and `--branch <name>` to push a specific branch (defaults to the current branch).

## References

Read these when you need details beyond the quick reference above:

- `references/api-reference.md` - Endpoints, payloads, auth headers, rate limits, pagination, response codes, and branch-protection fields.
- `references/permissions.md` - PAT types, classic scopes, fine-grained permissions, and permission error fixes.
- `references/workflows.md` - PR and issue templates, CI/deployment examples, branch-protection checklists, and automation patterns.
