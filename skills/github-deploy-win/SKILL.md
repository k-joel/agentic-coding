---
name: github-deploy-win
description: Deploy, redeploy, or uninstall a web repository on a remote Windows 11 host using a per-repo GitHub Actions self-hosted runner, Docker Desktop, Docker Compose named volumes, and a Cloudflare Tunnel. Use this skill when the user wants to deploy, redeploy, or tear down a web app on a remote Windows server, including natural-language requests such as deploying a repository to a Windows machine with a domain, SSH host, credentials, and Cloudflare tunnel token. It handles preflight SSH checks, blank-host bootstrap, runner registration, container scaffolding, secret setup, CI verification, and teardown while preserving shared host infrastructure.
---

# GitHub Deploy for Windows 11 (`github-deploy-win`)

Deploy any web repository to a remote Windows 11 server over Cloudflare Tunnel using a per-repo GitHub Actions self-hosted runner, Docker Compose with persistent named volumes, and automated remote host configuration. Includes a separate uninstall workflow that removes per-repo artifacts without breaking shared server infrastructure.

## Variables

- `<domain>` = Canonical public hostname served by the app, without `www.` or scheme (for example `example.com`).
- `<www-domain>` = Optional `www` hostname that redirects to `<domain>` (for example `www.example.com`); leave empty when no `www` redirect is configured.
- `<ssh-host>` = Public SSH hostname routed through Cloudflare Tunnel (for example `ssh.example.com`), or the direct IP when no tunnel hostname exists.
- `<user>` = Windows Administrator username on the remote host (for example `Admin`).
- `<pass>` = Password for `<user>`, used for initial SSH fallback and runner service logon.
- `<cf-token>` = Cloudflare Tunnel connector token (`eyJ...`).
- `<direct-ip>` = Optional LAN or public IP of the remote host used for first contact before `<ssh-host>` is reachable.
- `<owner-repo>` = GitHub repository in owner/name form (for example `octocat/hello-world`).
- `<default-branch>` = Default branch of `<owner-repo>` (for example `main`).
- `<project-name>` = Lowercase alphanumeric/hyphen slug derived from the repository name; used for the runner directory, Compose project name, image, and container name.
- `<host-port>` = Loopback host port published by Compose and targeted by the Cloudflare Tunnel public hostname (conventionally `3000`).
- `<container-port>` = Port the app listens on inside the container, from `EXPOSE` or the stack default.
- `<health-path>` = Lightweight unauthenticated GET path returning HTTP `200` (for example `/health`).
- `<run-id>` = GitHub Actions workflow run ID shown by `gh run list`.
- `<runner-id>` = Numeric GitHub Actions runner ID returned by the runners API.
- `<remove-token>` = Short-lived runner removal token from the runners API.
- `<reg-token>` = Short-lived runner registration token from the runners API.
- `<ver>` = Actions runner release version (for example `2.333.0`).
- `<service-name>` = Windows service name of the per-repo Actions runner (read from `.service` or `Get-Service 'actions.runner.*'`).
- `<compose-file>` = Path to `deploy/compose.deploy.yml` on the host or in the repository.
- `<local-port>` = Local loopback port used by `cloudflared access tcp` (default `2222`).
- `<path-to-cloudflared>` = Local path to the `cloudflared` executable used in `~/.ssh/config` `ProxyCommand`.
- `<vol-name>` = Short Compose volume key mapped to a persistent container directory (for example `todos`).
- `<container-abs-path>` = Absolute directory path inside the container that must persist (the parent directory of files the app writes).
- `<volume>` = Docker named volume selected for deletion after user confirmation (for example `<project-name>_todos`).
- `<app-user>` = Non-root user that runs the container process (`node` or `appuser`).
- `<app-group>` = Group of `<app-user>` (`node` or `appuser`).
- `<source-dir>` = Repository-relative source directory copied into the image (for example `.` or `app`).
- `<start-command>` = Container start command as a JSON array (for example `["node", "src/index.js"]`).
- `<dependency-install-command>` = Shell command that installs Python dependencies in the Dockerfile.
- `<build-command>` = Optional frontend or TypeScript build command (for example `npm run build`).
- `<volume-paths>` = Space-separated absolute container paths to create and `chown` before `USER`.
- `<context>` = Compose build context path relative to `deploy/` (usually `..`).
- `<dockerfile>` = Dockerfile path relative to the build context (for example `deploy/Dockerfile` or `Dockerfile`).
- `<volumes-service>` = Rendered service-level `volumes:` YAML block, omitted when the app is stateless.
- `<volumes-top>` = Rendered top-level `volumes:` YAML block, omitted when the app is stateless.
- `<base-images>` = Comma-separated list of every `FROM` base image used by the build, pulled before Compose builds.
- `<module>` = Python import path of the ASGI/WSGI app module (for example `app.main`).
- `<project>` = Django project package containing `wsgi.py` (for example `mysite`).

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

Parse these parameters from the user's request (example: `"Load github-deploy-win skill and make this repo deploy to my remote server at example.com, ssh: ssh.example.com, user: Admin, pass: <pass>, cf token: <cf-token>"`):

| Variable | Required | Purpose |
|---|---|---|
| `<domain>` | Yes | Canonical public web hostname without `www.` or scheme (`example.com`) |
| `<www-domain>` | Optional | `www` hostname that redirects to `<domain>` (`www.example.com`) |
| `<ssh-host>` | Yes | Public SSH hostname (`ssh.example.com`) or direct IP |
| `<user>` | Yes | Windows Administrator username on the remote (`Admin`) |
| `<pass>` | Yes | Password for `<user>` (initial SSH fallback and runner service logon) |
| `<cf-token>` | Yes (Install) | Cloudflare Tunnel connector token (`eyJ...`) |
| `<direct-ip>` | Conditional | LAN or direct IP used if `<ssh-host>` is unreachable on a blank host |

Follow these gating rules before making any changes:

1. **Off-server handoff:** If the user asks how to set up the domain/Cloudflare side, or does not have `<cf-token>`, tell the user to follow `references/off-server-setup.md` in this skill directory (show its path or contents) and stop until they return with `<cf-token>`. Copy it into the workspace only if the user asks.
2. **Missing inputs:** If any required parameter (`<domain>`, `<ssh-host>`, `<user>`, `<pass>`, or `<cf-token>` for install) is missing, prompt the user for the exact missing values before proceeding.
3. **Secret hygiene:** Never write `<pass>`, `<cf-token>`, or private keys into `./deploy/`, `.github/workflows/deploy.yml`, or any markdown file. Upload `CLOUDFLARED_TUNNEL_TOKEN` and `SSH_PUBLIC_KEY` strictly via `gh secret set` from stdin, never on the command line. Prefer stdin or environment input for script secrets; note that `sc.exe config ... password=` and `cloudflared service install <cf-token>` briefly expose their arguments in the remote process list.
4. **Public repository warning:** Inspect the repo with `gh repo view --json nameWithOwner,defaultBranchRef,isPrivate`. If `isPrivate` is `false`, warn the user before proceeding that running an Administrator-privileged self-hosted runner on a public repo introduces remote code execution risk from external workflows or fork PRs, and recommend making the repo private.

---

## Install workflow

Execute Phases 1 through 5 in order. Log each major check and remote exit code clearly so failures can be traced immediately against `references/troubleshooting.md`.

### Phase 1: Client preflight and remote reachability

1. Verify local tooling in the current workspace:
   - Confirm `git rev-parse --is-inside-work-tree` succeeds and `gh auth status` is authenticated.
   - Confirm `uv --version` succeeds; if `uv` is missing, install it first. The Python scripts carry PEP 723 inline metadata, so invoke them with `uv run scripts/ssh_preflight.py` and `uv run scripts/render_oneliner.py`. As a fallback, a Python 3.9+ interpreter with `paramiko` installed can run `python scripts/ssh_preflight.py`; `render_oneliner.py` has no dependencies.
   - Record `<owner-repo>`, `<default-branch>`, and derive `<project-name>` (lowercase alphanumeric/hyphen slug of the repo name, used for `C:\deploy\runners\<project-name>`, Compose `name:`, and `container_name:`).
   - Confirm an Ed25519 SSH key exists locally (default `~/.ssh/id_ed25519` and `~/.ssh/id_ed25519.pub`); if absent, generate one with `ssh-keygen -t ed25519 -N "" -f "$HOME/.ssh/id_ed25519"`.
2. Verify local `cloudflared` when connecting through a Cloudflare Tunnel hostname (`<ssh-host>` is not a raw IP):
   - Check `cloudflared --version`. If missing on Windows, install via `winget install --id Cloudflare.cloudflared -e` or download `cloudflared-windows-amd64.exe` into a durable user folder (such as `$HOME\cloudflared\cloudflared.exe`) and set `CLOUDFLARED_PATH` to it.
   - Ensure `~/.ssh/config` contains a `Host <ssh-host>` entry with a properly quoted `ProxyCommand "<path-to-cloudflared>" access ssh --hostname %h`.
3. Establish SSH connectivity to the remote host:
   - Probe in this order with `uv run scripts/ssh_preflight.py` (set `SSH_PASSWORD` or pass `--password-stdin` when password auth is needed; key auth is tried first, then password):
     1. If `<direct-ip>` was supplied, probe `<direct-ip>`: `uv run scripts/ssh_preflight.py probe --host <direct-ip> --user <user> --key ~/.ssh/id_ed25519`.
     2. Then probe `<ssh-host>` through the tunnel: `uv run scripts/ssh_preflight.py probe --host <ssh-host> --tunnel --user <user> --key ~/.ssh/id_ed25519`. On Windows Python clients, `--tunnel` uses `cloudflared access tcp` + `127.0.0.1:<local-port>` rather than Paramiko `ProxyCommand` to avoid `WinError 10038` (see `references/troubleshooting.md` §2).
   - Use the same connection flags with `exec` to run remote PowerShell, for example `uv run scripts/ssh_preflight.py exec --host <ssh-host> --tunnel --user <user> --key ~/.ssh/id_ed25519 --command "Get-Service sshd"`.
   - On a first connection to a host absent from `known_hosts`, `ssh_preflight.py` rejects the unknown key and prints its SHA-256 fingerprint; confirm it with the user, then re-run with `--trust-new-host` to record it.
   - If both `<direct-ip>` and `<ssh-host>` are unreachable (timeout, `1033`/`530`, or connection refused) and `<direct-ip>` was not given, ask the user for `<direct-ip>`.
   - **Blank-host fallback:** If neither `<ssh-host>` nor `<direct-ip>` is reachable because `sshd` and `cloudflared` are not installed on the Windows 11 host yet, run `uv run scripts/render_oneliner.py` with `CLOUDFLARED_TUNNEL_TOKEN` set (or pipe `<cf-token>` on stdin) and ask the user to run the generated PowerShell command once in an elevated PowerShell window on the remote server. That one-liner installs `OpenSSH.Server~~~~0.0.1.0`, starts `sshd`, opens TCP 22, installs `cloudflared` with `<cf-token>` (verifying the GitHub release asset SHA-256 digest when present, otherwise warning that it relies on HTTPS), and sets `ExecutionPolicy RemoteSigned`. Once the user confirms it succeeded, reconnect over SSH.

### Phase 2: Pre-CI remote bootstrap (agent over SSH)

Run remote PowerShell steps directly over the verified SSH session as `<user>` (ignoring benign PowerShell CLIXML stderr wrapper noise when exit code is `0`). Run `gh api ...` calls locally on the client where `gh` is authenticated, and pass short-lived tokens to the remote step only as needed without writing them to files or logs.

1. **Set PowerShell execution policy as Administrator:**
   ```powershell
   Set-ExecutionPolicy RemoteSigned -Scope LocalMachine -Force
   ```
   Confirm `Get-ExecutionPolicy -Scope LocalMachine` is `RemoteSigned` or `Unrestricted` so GitHub Actions `.ps1` steps do not fail with `PSSecurityException`.
2. **Check and install latest `cloudflared` on the remote host:**
   - Query the installed version (`cloudflared --version` across PATH and `C:\Program Files\cloudflared\cloudflared.exe`) and compare with the latest release tag from `https://api.github.com/repos/cloudflare/cloudflared/releases/latest`.
   - If missing or outdated, install/upgrade via `winget install --id Cloudflare.cloudflared -e --accept-package-agreements --accept-source-agreements` (falling back to downloading `cloudflared-windows-amd64.exe`; verify the release asset's `digest` (SHA-256) when present and log when the download relies on HTTPS from GitHub).
   - Do not stop or uninstall an active `cloudflared` Windows service during this step if the current SSH connection rides over it; CI reconciles service registration in Phase 4.
3. **Check and install latest per-repo `actions-runner` at `C:\deploy\runners\<project-name>`:**
   - Locally, query `https://api.github.com/repos/actions/runner/releases/latest` for the latest Windows x64 version `<ver>`, and check whether `gh api repos/<owner-repo>/actions/runners` reports a matching `online` runner for `<project-name>`. On the remote host, check whether `C:\deploy\runners\<project-name>\.runner` exists.
   - If missing, outdated, or stale/deleted on GitHub:
     - If `.runner` exists on the remote host, obtain a removal token locally (`gh api -X POST repos/<owner-repo>/actions/runners/remove-token --jq .token`) and run `.\config.cmd remove --token <remove-token>` inside `C:\deploy\runners\<project-name>` over SSH (stopping/removing any orphaned service first if the old registration is already gone).
     - Download `https://github.com/actions/runner/releases/download/v<ver>/actions-runner-win-x64-<ver>.zip` and extract into `C:\deploy\runners\<project-name>`. Compare the zip's SHA-256 with the release asset `digest` (`sha256:...`) from the release API when present; fail on mismatch and log when only HTTPS trust applies.
     - Locally, request a registration token (`gh api -X POST repos/<owner-repo>/actions/runners/registration-token --jq .token`) and configure unattended on the remote host with the service install flag:
       ```powershell
       .\config.cmd --url https://github.com/<owner-repo> `
         --token <reg-token> `
         --name "$env:COMPUTERNAME-<project-name>" `
         --labels "windows,self-hosted,<project-name>" `
         --work _work `
         --unattended --replace --runasservice
       ```
       The Windows package ships only `config.cmd` and `run.cmd`; there is no `svc.cmd`. `--runasservice` registers the service and starts it as `NT AUTHORITY\NETWORK SERVICE`.
     - Read the installed service name from `Get-Service 'actions.runner.*' | Where-Object { $_.Name -like "*<project-name>*" }` (the package also writes it to `.service`), switch its logon account to `.\<user>` with `<pass>` (`sc.exe config "<service-name>" obj= ".\<user>" password= "<pass>"`; the password is briefly visible in the remote process list, so run it only in the verified SSH session), then **stop and start** the service. A `sc.exe config` change while the service is running applies to the stored configuration but not to the live process, and any job it runs still sees the machine account `COMPUTERNAME$` until it restarts.
   - Locally, confirm `gh api repos/<owner-repo>/actions/runners` shows the new runner with `"status": "online"`.

### Phase 3: Codebase inspection and repository scaffolding

Follow `references/stack-detection.md` completely for stack detection, existing Dockerfile handling, ports, healthchecks, volumes, and `.dockerignore` placement; the steps below keep only gating rules and order.

1. **Inspect the stack and decide what to preserve:**
   - If `deploy/compose.deploy.yml` already exists, preserve its user customizations (ports, volumes, project name) unless it is broken or the user asks to regenerate.
   - Otherwise inspect the repository per `references/stack-detection.md`: reuse a valid app `Dockerfile` without overwriting it, or generate `deploy/Dockerfile` from the matching template in `assets/deploy/`.
2. **Detect and map persistent output folders (mandatory):**
   - Map every persistent directory found by the reference scan to a named Docker volume (`<vol-name>:<container-abs-path>`) in `deploy/compose.deploy.yml` (see `references/stack-detection.md` §4 for why host bind mounts are not used).
   - For a generated `deploy/Dockerfile`, run `mkdir -p <container-abs-path> && chown -R <app-user>:<app-group> <container-abs-path>` **before** `USER` so the non-root process can write to the initialized volume. When reusing an existing Dockerfile, verify its `USER` and volume-path permissions and add a small derived `deploy/Dockerfile` wrapper with the same `mkdir`/`chown` fix before `USER` only if that check fails.
   - If the app is stateless, omit `volumes:` and log that no output folder was detected.
3. **Create `./deploy/` and `.github/workflows/deploy.yml`:**
   - Ask for confirmation before removing any pre-existing root-level `compose.deploy.yml` or `docker-compose.deploy.yml`; duplicate Compose files describing the same app produce a second project, a second volume, and a container-name collision, so `deploy/compose.deploy.yml` is the single source of truth.
   - Render `assets/deploy/compose.deploy.yml.tmpl` to `deploy/compose.deploy.yml` per the reference (pinned `<project-name>` project/image/container names, loopback `<host-port>`:`<container-port>` binding, logging, volumes); leave an existing preserved file alone.
   - Copy/render into `deploy/`: `Dockerfile` when generated (and any derived wrapper), `.dockerignore` at the build-context root (repository root by default; preserve and merge an existing root `.dockerignore` instead of overwriting it; `deploy/Dockerfile.dockerignore` is a BuildKit-only alternative; the template's `deploy` entry covers `deploy/scripts`), and all four scripts `setup-docker-and-config.ps1`, `setup-tunnel-and-ssh.ps1`, `smoke-test.ps1`, and `uninstall.ps1` from `assets/deploy/scripts/`.
   - Render `assets/workflow/deploy.yml.tmpl` to `.github/workflows/deploy.yml` with the detected `<project-name>`, `<host-port>`, `<health-path>`, `<base-images>`, `<default-branch>`, and secret references, keeping the template's trigger, concurrency, runner labels, and `shell: powershell` settings.
4. **Upload GitHub Secrets, commit, and push:**
   - Set `CLOUDFLARED_TUNNEL_TOKEN` and `SSH_PUBLIC_KEY` per the secret-hygiene rule (`gh secret set` reading each value from stdin only).
   - Stage `.github/workflows/deploy.yml`, `deploy/`, and root `.dockerignore` (if created), commit (`chore(deploy): add Windows self-hosted CI/CD deployment`), and `git push` to trigger the workflow immediately.

### Phase 4: In-CI remote setup and container deploy

Verify that the pushed `.github/workflows/deploy.yml` completes its three script steps and the build step cleanly on the remote runner, emitting timestamped logs and checking exit codes; map any failure against `references/troubleshooting.md`.

1. `deploy/scripts/setup-docker-and-config.ps1`: resolves the real service account with `whoami`, installs Docker Desktop if missing (winget, then direct download with Authenticode signature verification), registers the `DockerDesktop-Headless` boot task (non-fatal warning on failure), starts the daemon, and writes the credential-free `C:\deploy\docker-config` config. If the daemon does not start within 90s, the script emits `::error::Docker Desktop daemon did not start within 90s. A fresh WSL 2 install can require a server reboot to finish initialization.` and exits `1`.
2. Workflow build step: pulls every `FROM` base image under `$env:DOCKER_CONFIG`, runs `docker compose -f deploy/compose.deploy.yml up -d --build`, prunes old images, and logs `docker compose ps` / `docker inspect` health and mounts.
3. `deploy/scripts/setup-tunnel-and-ssh.ps1`: reconciles the `cloudflared` service (installing with `CLOUDFLARED_TUNNEL_TOKEN` only when absent) and `sshd`, ensures the inbound TCP 22 firewall rule, and merges the SSH public key into `C:\ProgramData\ssh\administrators_authorized_keys` with strict ACLs.
4. `deploy/scripts/smoke-test.ps1`: polls `http://127.0.0.1:<host-port><health-path>` for HTTP `200`; on failure it dumps compose logs, `docker ps -a`, `docker inspect`, and `cloudflared`/`sshd` status, then exits `1`.

### Phase 5: Live domain verification and completion gate

Do not stop when `git push` finishes. Complete these checks and the closing summary before declaring success:

1. Find the pushed run with `gh run list --repo <owner-repo> --limit 1` and monitor it with `gh run watch <run-id> --repo <owner-repo> --exit-status`. If it fails, inspect `gh run view <run-id> --log-failed` and `references/troubleshooting.md`, fix the cause, and re-run.
2. Probe the public site externally (`Invoke-WebRequest "https://<domain>" -UseBasicParsing` or `curl -I`) and confirm HTTP `200` (and expected `301` redirect from `<www-domain>` to `<domain>` when a `www` redirect is configured). If Cloudflare returns `502`/`504` or `1033`/`530`, diagnose using `references/troubleshooting.md`.
3. Confirm passwordless SSH works from the client PC (`ssh -o BatchMode=yes <user>@<ssh-host> "whoami"`).
4. Summarize the live URL, container health status, mounted volume(s), runner service name (`C:\deploy\runners\<project-name>`), and remaining security follow-ups (disabling `PasswordAuthentication` in `sshd_config` after testing key auth, rotating the Administrator password shared during setup if it was temporary, and confirming repo privacy).

---

## Uninstall workflow

Run this workflow only when the user asks to uninstall, remove, or tear down a repository's deployment from the remote Windows 11 server.

### Fixed teardown actions

1. Identify `<owner-repo>`, `<project-name>`, and the runner directory `C:\deploy\runners\<project-name>` (plus `deploy/compose.deploy.yml` if present in the repo).
2. Connect to the remote over SSH as `<user>` and remove the app container and its local project image **without deleting volumes**. Run the bundled teardown script from the repository's `deploy/scripts/` directory (copy it to the remote host if it is not already present in the SSH working directory), which unregisters the runner from GitHub, deletes its service and directory, and keeps volumes:
   - Locally, obtain a short-lived removal token: `gh api -X POST repos/<owner-repo>/actions/runners/remove-token --jq .token`.
   - On the remote host over SSH (from the uploaded repository checkout, or after copying `deploy/scripts/uninstall.ps1` there), run:
     ```powershell
     $env:DOCKER_CONFIG = 'C:\deploy\docker-config'
     powershell -NoProfile -File deploy\scripts\uninstall.ps1 -ProjectName <project-name> `
       -ComposeFile <compose-file> -RunnerDir C:\deploy\runners\<project-name> -RemoveToken <remove-token>
     ```
   When the script is not available, run `docker compose -f <compose-file> -p <project-name> down --rmi local` from a shell that can read the file. A bare `docker compose -p <project-name> down` outside the project directory fails because Compose resolves the file from the current directory. If no Compose file exists on the server, run `docker rm -f <project-name>` and `docker rmi <project-name>:local`. Never pass `-v` automatically.
3. **When the bundled script cannot run**, select the matching case:
   - **Runner folder and `config.cmd` exist on the remote:** request a removal token locally (`gh api -X POST repos/<owner-repo>/actions/runners/remove-token --jq .token`) and run `.\config.cmd remove --token <remove-token>` inside `C:\deploy\runners\<project-name>` over SSH to unregister from GitHub. It removes `.runner`, `.credentials`, and the Windows service. Do not pass `--unattended`; `remove` rejects it.
   - **Runner folder exists but `config.cmd` is gone:** if GitHub still lists the runner, find its id from `gh api repos/<owner-repo>/actions/runners` (for example filter `.runners[]` on a name containing `<project-name>`) and unregister it with `gh api -X DELETE repos/<owner-repo>/actions/runners/<runner-id>`. Read the service name from `.service` (or `Get-Service 'actions.runner.*'`), run `Stop-Service` and `sc.exe delete "<service-name>"`, then delete `C:\deploy\runners\<project-name>`. Deleting the folder alone leaves the runner listed as offline in repository settings.
   - **Runner folder is already gone:** if GitHub still lists the runner, resolve its `<runner-id>` from `gh api repos/<owner-repo>/actions/runners` and remove it with `gh api -X DELETE repos/<owner-repo>/actions/runners/<runner-id>`; no local service or folder commands are possible.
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
