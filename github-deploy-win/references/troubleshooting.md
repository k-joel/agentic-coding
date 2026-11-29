# Troubleshooting and diagnostic reference

Every failure mode below was observed during live Windows 11 + Docker Desktop + Cloudflare Tunnel + GitHub Actions self-hosted deployments. Use this guide to locate logs quickly and map symptoms to deterministic fixes.

## 1. Where to read logs first

| Layer | Command / path | What it tells you |
|---|---|---|
| Public edge | `Invoke-WebRequest https://<domain> -UseBasicParsing` | Distinguishes Cloudflare connector errors (`1033`/`530`) from origin errors (`502`/`504`) |
| GitHub Actions CI | `gh run list --repo <owner>/<repo> --limit 5` then `gh run view <run-id> --log-failed` | Exact failing step, PowerShell exit code, and `smoke-test.ps1` container log dump |
| Runner agent | `C:\deploy\runners\<project-name>\_diag\Runner_*.log` and `Worker_*.log` | Runner registration, self-update, service logon, and job pickup errors |
| Runner service | `Get-Service "actions.runner.*" \| Format-Table Name,Status,StartType` and `sc.exe qc <service-name>` | Verifies service is `Running` and `SERVICE_START_NAME` is `.\<user>` (not `NETWORK SERVICE`) |
| Container runtime | `docker ps -a --filter name=<project-slug>` and `docker logs --tail 100 <project-slug>` | App startup, DB path, uncaught exceptions, listen port |
| Container health & volume | `docker inspect -f "{{.State.Health.Status}}" <project-slug>` and `docker inspect -f "{{json .Mounts}}" <project-slug>` | `HEALTHCHECK` probe output and verified named-volume mount |
| Docker daemon (SSH/CI) | `$env:DOCKER_CONFIG='C:\deploy\docker-config'; docker version; docker system df` | Engine reachability, context resolution, and disk headroom |
| Cloudflare Tunnel | `Get-Service cloudflared; sc.exe qfailure cloudflared` | Service status and crash-recovery configuration |
| OpenSSH server | `Get-Service sshd` and `icacls C:\ProgramData\ssh\administrators_authorized_keys` | SSH daemon state and ACL compliance |

**Important note on `cloudflared` CLI on the server:** Running `cloudflared tunnel list` interactively fails with `Cannot determine default origin certificate path` because the Windows service stores its config under the SYSTEM profile. When inspecting a local config-managed tunnel from an admin shell, pass `--config C:\Windows\System32\config\systemprofile\.cloudflared\config.yml` (token-managed tunnels are inspected in the Zero Trust dashboard).

---

## 2. SSH and Cloudflare Access failures

| Symptom | Root cause | Fix |
|---|---|---|
| `Permission denied (publickey,password,keyboard-interactive)` when key exists locally | On Windows OpenSSH, Administrator accounts do **not** use `C:\Users\<user>\.ssh\authorized_keys`; `sshd` reads `C:\ProgramData\ssh\administrators_authorized_keys` and rejects the file if ACLs are loose | Append the public key to `C:\ProgramData\ssh\administrators_authorized_keys`, run `icacls.exe C:\ProgramData\ssh\administrators_authorized_keys /inheritance:r /grant "Administrators:F" "SYSTEM:F" /setowner "Administrators"`, then `Restart-Service sshd` |
| Key is in `administrators_authorized_keys` with valid ACLs, still asks for password | A key line is wrapped in literal single or double quotes (`'ssh-ed25519 ...'`), which `sshd` silently ignores, or trailing CRLF/BOM corruption | Rewrite the file with UTF-8 (no BOM) and unquoted `ssh-ed25519 <key> <comment>` lines; restart `sshd` |
| `CreateProcessW failed error:2` or `cloudflared` not found on client | `~/.ssh/config` `ProxyCommand` points to an empty path (such as `C:\Program Files (x86)\...`), or path has spaces without quotes | Install `cloudflared` locally, check real path with `Get-Command cloudflared`, and quote the path in `~/.ssh/config` |
| Python `paramiko` fails with `WinError 10038` when using `ProxyCommand` | `paramiko` `ProxyCommand` socket wrapping is unreliable on Windows | Launch `cloudflared access tcp --hostname <ssh> --url 127.0.0.1:2222` in a background process, wait briefly, and connect `paramiko` to `127.0.0.1:2222` |
| `403 Forbidden` or browser login fails during `cloudflared access ssh` | Cloudflare Access policy on `ssh.<domain>` does not include the user's email or Service Token | Add an **Allow** policy matching the user's email (or **Service Auth** policy for service tokens) in Zero Trust -> Access -> Applications |
| PowerShell over SSH prints `Cannot process the XML from the Error stream` | Benign local PowerShell CLIXML stderr parsing noise from `ssh.exe` | Ignore CLIXML wrapper noise on stderr and validate command success strictly by process exit code |

---

## 3. GitHub Actions runner and PowerShell CI failures

| Symptom | Root cause | Fix |
|---|---|---|
| CI fails immediately with `Windows Subsystem for Linux has no installed distributions` | Workflow step used `shell: bash`, which on Windows resolves to `C:\Windows\System32\bash.exe` (WSL launcher), not Git Bash | Pin `shell: powershell` on every `run:` step in `.github/workflows/deploy.yml` |
| Every PowerShell CI step fails with `PSSecurityException` | Windows `ExecutionPolicy` is `Restricted`, blocking the runner's temporary `.ps1` scripts | Run `Set-ExecutionPolicy RemoteSigned -Scope LocalMachine -Force` as Administrator on the host |
| CI fails with `error getting credentials - err: exit status 1, out: A specified logon session does not exist` | Docker Desktop's `C:\Users\<user>\.docker\config.json` uses `"credsStore": "desktop"`, which requires an interactive desktop logon session unavailable to SSH and Windows Services | Point `$env:DOCKER_CONFIG = 'C:\deploy\docker-config'` containing `{"auths":{},"currentContext":"desktop-linux"}` and a copy of `.docker\contexts` |
| Runner service starts, then `docker` commands fail with access denied or pipe errors | `config.cmd --runasservice` defaults the service account to `NT AUTHORITY\NETWORK SERVICE`, which cannot access Docker Desktop or admin resources | Run `sc.exe config "<service-name>" obj= ".\<user>" password= "<pass>"`, then **stop and start** the service. Changing the account on a running service updates the stored configuration only; the live process keeps the old identity until restarted, so jobs still report `COMPUTERNAME$` as the user |
| `Register-ScheduledTask` fails with `No mapping between account names and security IDs was done` | The script passed `$env:USERNAME`, which resolves to the machine account (`COMPUTERNAME$`) inside a service session | Resolve the account with `whoami` and build `"$env:COMPUTERNAME\<identity>"`, or make the boot task non-fatal |
| `Cannot configure the runner because it is already configured` | Stale `.runner` / `.credentials` left in `C:\deploy\runners\<project-name>` after server-side deletion or timeout | Obtain a removal token (`gh api -X POST repos/<owner>/<repo>/actions/runners/remove-token --jq .token`), run `.\config.cmd remove --token <remove-token>`, then reconfigure |
| `The runner registration has been deleted from the server` | Runner was offline long enough for GitHub to expire its registration | Remove local config (`config.cmd remove`) and re-register with a new registration token |
| Push to repo never triggers CI | `on.push.branches` lists `master` while repo default is `main` (or vice versa), or only `.md`/`docs/**` changed | Align `branches:` in `.github/workflows/deploy.yml` with `gh repo view --json defaultBranchRef` |
| CI job stays queued while `gh api repos/<owner>/<repo>/actions/runners` reports the runner `online` and `busy: false` | GitHub still holds a broker session from a previous registration of the same runner name; the new service connected but cannot claim the job | Restart the runner service (`Stop-Service <service-name>; Start-Service <service-name>`). Check `C:\deploy\runners\<project-name>\_diag\Runner_*.log` for `A session for this runner already exists`. Reusing a runner name while an old registration is still present is the usual cause, so delete the stale GitHub runner entry before re-registering |
| `actions/checkout@v4` prints Node 20 deprecation warning | Informational GitHub Actions runtime annotation on runner 2.337+ | Non-fatal; workflow still succeeds |

---

## 4. Docker Desktop, Compose, and build failures

| Symptom | Root cause | Fix |
|---|---|---|
| `docker compose up -d --build` fails before building when base image is not cached | Compose's bake path attempts remote metadata lookup through credential helper when the base image is missing locally | Always run `docker pull <base-image>` under `$env:DOCKER_CONFIG = 'C:\deploy\docker-config'` immediately before `docker compose ... up -d --build` |
| Container name collision or database suddenly empty after CI deploy | `name:` was omitted in `compose.deploy.yml`, so Compose derived different project names from manual vs runner `_work` folders | Pin `name: <project-slug>` at the top of `deploy/compose.deploy.yml` |
| `sqlite3` / native addon install fails during image build on Alpine | Missing musl prebuild or missing C++ toolchain | Use `node:24-bookworm-slim` (glibc) and install `python3 make g++` in the `deps` build stage |
| `yarn: command not found` or Corepack failure in Node 24+ | Yarn/Corepack is being phased out of upstream Node base images | Use `npm ci --omit=dev` (if `package-lock.json` exists) or `npm install --omit=dev --no-audit --no-fund` |
| `EACCES` or `SQLITE_CANTOPEN` at container startup | Non-root `USER` lacks write permission on the mounted named volume | Add `RUN mkdir -p <path> && chown -R <uid>:<gid> <path>` in `Dockerfile` **before** `USER` |
| Docker daemon unreachable after Windows reboot or cold install | Docker Desktop is session-bound (`com.docker.service` stopped / manual), or fresh WSL 2 install needs a reboot | Register `DockerDesktop-Headless` `AtStartup` scheduled task (`LogonType S4U`, `docker.exe desktop start --detach`); if a brand-new WSL 2 install is pending reboot, reboot the Windows 11 host once |
| `C:` drive runs low on disk space | Accumulated dangling images, old runner caches, or unbounded container logs | Keep `max-size: "10m"`, `max-file: "3"` in Compose logging; run `docker image prune -f --filter "until=168h"` in CI; inspect with `docker system df` |

---

## 5. Cloudflare Tunnel and public HTTP errors

| Symptom | Root cause | Fix |
|---|---|---|
| Public site returns **502** or **504** from Cloudflare | Tunnel connector is online, but nothing answers at `127.0.0.1:<port>` (container stopped, Docker Desktop down, app bound to `127.0.0.1` inside container instead of `0.0.0.0`, or tunnel URL uses `localhost` resolving to `::1`) | Check `docker ps -a`, `docker logs`, and `curl.exe -fsS http://127.0.0.1:<port><health_path>` on the server; confirm tunnel Public Hostname targets `HTTP 127.0.0.1:<port>` |
| Public site returns **530** | No healthy `cloudflared` connector is connected to Cloudflare, typically because the service is not installed or not running on the host | Run `Get-Service cloudflared` on the server; if absent, install it with the tunnel token (`cloudflared.exe service install <token>`); if present but stopped, `Start-Service cloudflared` and verify tunnel status in Zero Trust; if ISP blocks QUIC/UDP, set `protocol: http2` in tunnel configuration |
| Public site returns **1033** | The tunnel has no connected connector after a crash or restart, or the connector registered but never came online | `Restart-Service cloudflared`, then `sc.exe qfailure cloudflared` to confirm the restart policy; check the tunnel is Healthy in Zero Trust |
| Public site returns **404** (Cloudflare branded page) | Tunnel Public Hostname does not match the requested domain, or DNS zone is not Active | Verify Public Hostname matches `<domain>` and `Resolve-DnsName <domain> -Type NS` shows Cloudflare nameservers |
| Public site returns **Error 1016** | Stale `A` or `CNAME` record in Cloudflare DNS instead of the tunnel route | Delete the conflicting DNS record and re-save the Public Hostname in Zero Trust |
| `www.<domain>` enters a redirect loop | `www` is configured in both Tunnel Public Hostnames and Cloudflare Redirect Rules | Keep only the proxied `www -> @` CNAME plus the `301` Redirect Rule; remove `www` from Tunnel Public Hostnames |
| `cloudflared service install` errors with `service is already installed` | Two tunnels were installed on the same Windows host; the service name `cloudflared` is hardcoded | Consolidate all public hostnames onto a single tunnel and remove any duplicate tunnel in Zero Trust |
