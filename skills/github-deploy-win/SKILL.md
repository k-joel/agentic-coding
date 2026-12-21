---
name: github-deploy-win
description: Deploy, redeploy, or uninstall a web repository on a remote Windows 11 host using a per-repo GitHub Actions self-hosted runner, Docker Desktop, Docker Compose named volumes, and a Cloudflare Tunnel. Use this skill when the user wants to deploy, redeploy, or tear down a web app on a remote Windows server, including natural-language requests such as deploying a repository to a Windows machine with a domain, SSH host, credentials, and Cloudflare tunnel token. It handles preflight SSH checks, blank-host bootstrap, runner registration, container scaffolding, secret setup, CI verification, and teardown while preserving shared host infrastructure.
---

# GitHub Deploy for Windows 11 (`github-deploy-win`)

Deploy any web repository to a remote Windows 11 server over Cloudflare Tunnel using a per-repo GitHub Actions self-hosted runner, Docker Compose with persistent named volumes, and automated remote host configuration. Includes a separate uninstall workflow that removes per-repo artifacts without breaking shared server infrastructure.

## Bundled resources

Load these files on demand rather than keeping full tables in memory:

- `references/off-server-setup.md`: Standalone registrar, Cloudflare DNS, Tunnel, Access, and GitHub setup guide (handed off per the off-server gating rule below).
- `references/stack-detection.md`: Rules for inspecting existing Dockerfiles, selecting base images, detecting ports and healthchecks, and mapping persistent output volumes.
- `references/troubleshooting.md`: Log locations and verified fixes for SSH, Windows runner, Docker Desktop, and Cloudflare errors.
- `scripts/ssh_preflight.py`: Pre-CI SSH probe and command runner (supports direct IP, `cloudflared` ProxyCommand, and `cloudflared access tcp` + Paramiko fallback).
- `scripts/render_oneliner.py`: Renders the one-command elevated PowerShell bootstrap fallback for blank Windows 11 hosts.
- `assets/workflow/deploy.yml.tmpl`: Workflow template copied to `.github/workflows/deploy.yml`.
- `assets/deploy/`: Compose, Dockerfile, `.dockerignore`, and PowerShell runtime scripts copied into `./deploy/` in the target repository. `assets/deploy/scripts/uninstall.ps1` performs the host-side teardown for the Uninstall workflow.

---

## Inputs and pre-flight rules

Parse these parameters from the user's request (example: `"Load github-deploy-win skill and make this repo deploy to my remote server at www.domain.com, ssh: ssh.domain.com, user: Admin, pass: 123, cf token: <token>"`):

| Parameter | Required | Purpose |
|---|---|---|
| `domain` | Yes | Public web hostname (`www.domain.com` or `domain.com`) |
| `ssh` | Yes | SSH tunnel hostname (`ssh.domain.com`) or direct IP |
| `user` | Yes | Windows Administrator username on the remote (`Admin`) |
| `pass` | Yes | Password for `user` (initial SSH fallback and runner service logon) |
| `cf_token` | Yes (Install) | Cloudflare Tunnel connector token (`eyJ...`) |
| `direct_ip` | Conditional | LAN or direct IP used if `ssh` is unreachable on a blank host |

Follow these gating rules before making any changes:

1. **Off-server handoff:** If the user asks how to set up the domain/Cloudflare side, or does not have `cf_token`, copy `references/off-server-setup.md` to `./off-server-setup.md` in the current workspace root, tell the user to follow it, and stop until they return with `cf_token`.
2. **Missing inputs:** If any required parameter (`domain`, `ssh`, `user`, `pass`, or `cf_token` for install) is missing, prompt the user for the exact missing values before proceeding.
3. **Secret hygiene:** Never write `pass`, `cf_token`, or private keys into `./deploy/`, `.github/workflows/deploy.yml`, or any markdown file. Upload `CLOUDFLARED_TUNNEL_TOKEN` and `SSH_PUBLIC_KEY` strictly via `gh secret set` from stdin, never on the command line.
4. **Public repository warning:** Inspect the repo with `gh repo view --json nameWithOwner,defaultBranchRef,isPrivate`. If `isPrivate` is `false`, warn the user before proceeding that running an Administrator-privileged self-hosted runner on a public repo introduces remote code execution risk from external workflows or fork PRs, and recommend making the repo private.

---

## Install workflow

Execute Phases 1 through 5 in order. Log each major check and remote exit code clearly so failures can be traced immediately against `references/troubleshooting.md`.

### Phase 1: Client preflight and remote reachability

1. Verify local tooling in the current workspace:
   - Confirm `git rev-parse --is-inside-work-tree` succeeds and `gh auth status` is authenticated.
   - Confirm `uv --version` succeeds (or a Python 3.9+ interpreter with `paramiko` is available), since `scripts/*.py` are invoked with `uv run`; install `uv` first if it is missing.
   - Record `<owner>/<repo>`, `<default-branch>`, and derive `<project-name>` (lowercase alphanumeric/hyphen slug of the repo name, used for `C:\deploy\runners\<project-name>`, Compose `name:`, and `container_name:`).
   - Confirm an Ed25519 SSH key exists locally (default `~/.ssh/id_ed25519` and `~/.ssh/id_ed25519.pub`); if absent, generate one with `ssh-keygen -t ed25519 -N "" -f "$HOME/.ssh/id_ed25519"`.
2. Verify local `cloudflared` when connecting through a Cloudflare Tunnel hostname (`ssh` is not a raw IP):
   - Check `cloudflared --version`. If missing on Windows, install via `winget install --id Cloudflare.cloudflared -e` or download `cloudflared-windows-amd64.exe` into a durable user folder (such as `$HOME\cloudflared\cloudflared.exe`).
   - Ensure `~/.ssh/config` contains a `Host <ssh>` entry with a properly quoted `ProxyCommand "<path-to-cloudflared>" access ssh --hostname %h`.
3. Establish SSH connectivity to the remote host:
   - Try connecting in this order using `uv run scripts/ssh_preflight.py`:
     1. If `direct_ip` was supplied, connect to `<user>@<direct_ip>` (trying key auth, then `pass`).
     2. Otherwise try `<user>@<ssh>` (trying key auth, then `pass`; on Windows Python clients, use `cloudflared access tcp` + `127.0.0.1:<local_port>` rather than Paramiko `ProxyCommand` to avoid `WinError 10038`).
   - If `ssh` is unreachable (timeout, `1033`/`530`, or connection refused) and `direct_ip` was not given, ask the user for `direct_ip`.
   - **Blank-host fallback:** If neither `ssh` nor `direct_ip` is reachable because `sshd` and `cloudflared` are not installed on the Windows 11 host yet, run `uv run scripts/render_oneliner.py` with `cf_token` and ask the user to run the generated PowerShell command once in an elevated PowerShell window on the remote server. That one-liner installs `OpenSSH.Server~~~~0.0.1.0`, starts `sshd`, opens TCP 22, installs `cloudflared` with `cf_token`, and sets `ExecutionPolicy RemoteSigned`. Once the user confirms it succeeded, reconnect over SSH.

### Phase 2: Pre-CI remote bootstrap (agent over SSH)

Run these steps directly over the verified SSH session as `user` (ignoring benign PowerShell CLIXML stderr wrapper noise when exit code is `0`):

1. **Set PowerShell execution policy as Administrator:**
   ```powershell
   Set-ExecutionPolicy RemoteSigned -Scope LocalMachine -Force
   ```
   Confirm `Get-ExecutionPolicy -Scope LocalMachine` is `RemoteSigned` or `Unrestricted` so GitHub Actions `.ps1` steps do not fail with `PSSecurityException`.
2. **Check and install latest `cloudflared` on the remote host:**
   - Query the installed version (`cloudflared --version` across PATH and `C:\Program Files\cloudflared\cloudflared.exe`) and compare with the latest release tag from `https://api.github.com/repos/cloudflare/cloudflared/releases/latest`.
   - If missing or outdated, install/upgrade via `winget install --id Cloudflare.cloudflared -e --accept-package-agreements --accept-source-agreements` (falling back to downloading `cloudflared-windows-amd64.exe`).
   - Do not stop or uninstall an active `cloudflared` Windows service during this step if the current SSH connection rides over it; CI reconciles service registration in Phase 4.
3. **Check and install latest per-repo `actions-runner` at `C:\deploy\runners\<project-name>`:**
   - Query `https://api.github.com/repos/actions/runner/releases/latest` for the latest Windows x64 version `<ver>`.
   - Check whether `C:\deploy\runners\<project-name>\.runner` exists and whether `gh api repos/<owner>/<repo>/actions/runners` reports a matching `online` runner for `<project-name>`.
   - If missing, outdated, or stale/deleted on GitHub:
     - If `.runner` exists, obtain a removal token (`gh api -X POST repos/<owner>/<repo>/actions/runners/remove-token --jq .token`) and run `.\config.cmd remove --token <remove-token>` inside `C:\deploy\runners\<project-name>` (stopping/removing any orphaned service first if the old registration is already gone).
     - Download `https://github.com/actions/runner/releases/download/v<ver>/actions-runner-win-x64-<ver>.zip` and extract into `C:\deploy\runners\<project-name>`.
     - Request a registration token (`gh api -X POST repos/<owner>/<repo>/actions/runners/registration-token --jq .token`) and configure unattended with the service install flag:
       ```powershell
       .\config.cmd --url https://github.com/<owner>/<repo> `
         --token <reg-token> `
         --name "$env:COMPUTERNAME-<project-name>" `
         --labels "windows,self-hosted,<project-name>" `
         --work _work `
         --unattended --replace --runasservice
       ```
       The Windows package ships only `config.cmd` and `run.cmd`; there is no `svc.cmd`. `--runasservice` registers the service and starts it as `NT AUTHORITY\NETWORK SERVICE`.
     - Read the installed service name from `Get-Service 'actions.runner.*' | Where-Object { $_.Name -like "*<project-name>*" }` (the package also writes it to `.service`), switch its logon account to `.\<user>` with `<pass>` (`sc.exe config "<service-name>" obj= ".\<user>" password= "<pass>"`), then **stop and start** the service. A `sc.exe config` change while the service is running applies to the stored configuration but not to the live process, and any job it runs still sees the machine account `COMPUTERNAME$` until it restarts.
   - Confirm `gh api repos/<owner>/<repo>/actions/runners` shows the new runner with `"status": "online"`.

### Phase 3: Codebase inspection and repository scaffolding

Follow `references/stack-detection.md` completely for stack detection, existing Dockerfile handling, ports, healthchecks, volumes, and `.dockerignore` placement; the steps below keep only gating rules and order.

1. **Inspect the stack and decide what to preserve:**
   - If `deploy/compose.deploy.yml` already exists, preserve its user customizations (ports, volumes, project name) unless it is broken or the user asks to regenerate.
   - Otherwise inspect the repository per `references/stack-detection.md`: reuse a valid app `Dockerfile` without overwriting it, or generate `deploy/Dockerfile` from the matching template in `assets/deploy/`.
2. **Detect and map persistent output folders (mandatory):**
   - Map every persistent directory found by the reference scan to a named Docker volume (`<vol-name>:<container-abs-path>`) in `deploy/compose.deploy.yml`; never use a Windows `C:\...` bind mount.
   - For a generated `deploy/Dockerfile`, run `mkdir -p <container-abs-path> && chown -R <uid>:<gid> <container-abs-path>` **before** `USER` so the non-root process can write to the initialized volume. When reusing an existing Dockerfile, verify its `USER` and volume-path permissions and add a small derived `deploy/Dockerfile` wrapper with the same `mkdir`/`chown` fix before `USER` only if that check fails.
   - If the app is stateless, omit `volumes:` and log that no output folder was detected.
3. **Create `./deploy/` and `.github/workflows/deploy.yml`:**
   - Ask for confirmation before removing any pre-existing root-level `compose.deploy.yml` or `docker-compose.deploy.yml`; duplicate Compose files describing the same app produce a second project, a second volume, and a container-name collision, so `deploy/compose.deploy.yml` is the single source of truth.
   - Render `assets/deploy/compose.deploy.yml.tmpl` to `deploy/compose.deploy.yml` per the reference (pinned project/image/container names, loopback port binding, logging, volumes); leave an existing preserved file alone.
   - Copy/render into `deploy/`: `Dockerfile` when generated (and any derived wrapper), `.dockerignore` at the build-context root (repository root by default; `deploy/Dockerfile.dockerignore` is a BuildKit-only alternative; the template's `deploy` entry covers `deploy/scripts`), and all four scripts `setup-docker-and-config.ps1`, `setup-tunnel-and-ssh.ps1`, `smoke-test.ps1`, and `uninstall.ps1` from `assets/deploy/scripts/`.
   - Render `assets/workflow/deploy.yml.tmpl` to `.github/workflows/deploy.yml` with the detected `<project-name>`, `<port>`, `<health-path>`, base image(s), default branch, and secret references, keeping the template's trigger, concurrency, runner labels, and `shell: powershell` settings.
4. **Upload GitHub Secrets, commit, and push:**
   - Set `CLOUDFLARED_TUNNEL_TOKEN` and `SSH_PUBLIC_KEY` with `gh secret set` reading each value from stdin (or stdin redirection) instead of `--body`, so values stay out of command lines and shell history.
   - Stage `.github/workflows/deploy.yml`, `deploy/`, and root `.dockerignore` (if created), commit (`chore(deploy): add Windows self-hosted CI/CD deployment`), and `git push` to trigger the workflow immediately.

### Phase 4: In-CI remote setup and container deploy

Verify that the pushed `.github/workflows/deploy.yml` completes its four script steps cleanly on the remote runner, emitting timestamped logs and checking exit codes; map any failure against `references/troubleshooting.md`.

1. `deploy/scripts/setup-docker-and-config.ps1`: resolves the real service account with `whoami`, installs Docker Desktop if missing, registers the `DockerDesktop-Headless` boot task (non-fatal warning on failure), starts the daemon, and writes the credential-free `C:\deploy\docker-config` config. If the daemon does not start within 90s, the script emits `::error::Docker Desktop daemon did not start within 90s. A fresh WSL 2 install can require a server reboot to finish initialization.` and exits `1`.
2. Workflow build step: pulls every `FROM` base image under `$env:DOCKER_CONFIG`, runs `docker compose -f deploy/compose.deploy.yml up -d --build`, prunes old images, and logs `docker compose ps` / `docker inspect` health and mounts.
3. `deploy/scripts/setup-tunnel-and-ssh.ps1`: reconciles the `cloudflared` service (installing with `CLOUDFLARED_TUNNEL_TOKEN` only when absent) and `sshd`, ensures the inbound TCP 22 firewall rule, and merges the SSH public key into `C:\ProgramData\ssh\administrators_authorized_keys` with strict ACLs.
4. `deploy/scripts/smoke-test.ps1`: polls `http://127.0.0.1:<port><health-path>` for HTTP `200`; on failure it dumps compose logs, `docker ps -a`, `docker inspect`, and `cloudflared`/`sshd` status, then exits `1`.

### Phase 5: Live domain verification and completion gate

Do not stop when `git push` finishes. Complete these checks and the closing summary before declaring success:

1. Monitor the workflow run (`gh run watch <run-id> --repo <owner>/<repo> --exit-status`). If it fails, inspect `gh run view <run-id> --log-failed` and `references/troubleshooting.md`, fix the cause, and re-run.
2. Probe the public site externally (`Invoke-WebRequest "https://<domain>" -UseBasicParsing` or `curl -I`) and confirm HTTP `200` (and expected `301` redirect if `www.<domain>` redirects to root). If Cloudflare returns `502`/`504` or `1033`/`530`, diagnose using `references/troubleshooting.md`.
3. Confirm passwordless SSH works from the client PC (`ssh -o BatchMode=yes <user>@<ssh> "whoami"`).
4. Summarize the live URL, container health status, mounted volume(s), runner service name (`C:\deploy\runners\<project-name>`), and remaining security follow-ups (disabling `PasswordAuthentication` in `sshd_config` after testing key auth, rotating any temporary password, and confirming repo privacy).

---

## Uninstall workflow

Run this workflow only when the user asks to uninstall, remove, or tear down a repository's deployment from the remote Windows 11 server.

### Fixed teardown actions

1. Identify `<owner>/<repo>`, `<project-name>`, and the runner directory `C:\deploy\runners\<project-name>` (plus `deploy/compose.deploy.yml` if present in the repo).
2. Connect to the remote over SSH as `user` and remove the app container and its local project image **without deleting volumes**. Run the bundled teardown script, which unregisters the runner from GitHub, deletes its service and directory, and keeps volumes:
   ```powershell
   $env:DOCKER_CONFIG = 'C:\deploy\docker-config'
   $token = gh api -X POST repos/<owner>/<repo>/actions/runners/remove-token --jq .token
   powershell -NoProfile -File deploy\scripts\uninstall.ps1 -ProjectName <project-name> `
     -ComposeFile <path-to-compose.deploy.yml> -RunnerDir C:\deploy\runners\<project-name> -RemoveToken $token
   ```
   When the script is not available, run `docker compose -f <path-to-compose.deploy.yml> -p <project-name> down --rmi local` from a shell that can read the file. A bare `docker compose -p <project-name> down` outside the project directory fails because Compose resolves the file from the current directory. If no Compose file exists on the server, run `docker rm -f <project-name>` and `docker rmi <project-name>:local`. Never pass `-v` automatically.
3. **When the bundled script cannot run**, select the matching case:
   - **Runner folder and `config.cmd` exist on the remote:** request a removal token (`gh api -X POST repos/<owner>/<repo>/actions/runners/remove-token --jq .token`) and run `.\config.cmd remove --token <remove-token>` inside `C:\deploy\runners\<project-name>` to unregister from GitHub. It removes `.runner`, `.credentials`, and the Windows service. Do not pass `--unattended`; `remove` rejects it.
   - **Runner folder exists but `config.cmd` is gone:** if GitHub still lists the runner, find its id from `gh api repos/<owner>/<repo>/actions/runners` (for example filter `.runners[]` on a name containing `<project-name>`) and unregister it with `gh api -X DELETE repos/<owner>/<repo>/actions/runners/<runner-id>`. Read the service name from `.service` (or `Get-Service 'actions.runner.*'`), run `Stop-Service` and `sc.exe delete "<service-name>"`, then delete `C:\deploy\runners\<project-name>`. Deleting the folder alone leaves the runner listed as offline in repository settings.
   - **Runner folder is already gone:** if GitHub still lists the runner, resolve its `<runner-id>` from `gh api repos/<owner>/<repo>/actions/runners` and remove it with `gh api -X DELETE repos/<owner>/<repo>/actions/runners/<runner-id>`; no local service or folder commands are possible.
4. **Preserve shared host infrastructure (do not modify or delete):**
   - Docker Desktop and `DockerDesktop-Headless` scheduled task
   - `C:\deploy\docker-config`
   - `cloudflared` binary and `cloudflared` Windows service
   - `sshd` service and `C:\ProgramData\ssh\administrators_authorized_keys`
   - Any other repository runners under `C:\deploy\runners\`

### Confirmation prompts before destructive cleanup

After completing steps 1 through 4, explicitly ask the user before deleting any of these:

1. **Persistent Docker volumes:** Inspect `docker volume ls --filter "name=<project-name>_" -q`. List any matching volumes (such as `<project-name>_todos` or `<project-name>_data`) and ask whether to keep them (safe default) or delete them (`docker volume rm <volume>`).
2. **Repository deployment files:** Ask whether to keep or remove `.github/workflows/deploy.yml`, `./deploy/`, and `.dockerignore` from the repository (and commit/push the removal if requested).
3. **GitHub secrets:** Ask whether to remove `CLOUDFLARED_TUNNEL_TOKEN` and `SSH_PUBLIC_KEY` from the repository secrets (`gh secret delete`).
