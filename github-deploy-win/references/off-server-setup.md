# Off-server setup guide (Registrar, Cloudflare, Tunnel, and GitHub)

Complete these off-server steps before deploying your repository to a remote Windows 11 host with `github-deploy-win`. At the end of this guide, you will have a delegated domain, a Cloudflare Tunnel connector token (`cf_token`), optional Cloudflare Access protection on SSH, a configured SSH client, and a ready GitHub repository.

## Required accounts and links

- Domain registrar: [Spaceship](https://www.spaceship.com) (any registrar that allows custom nameservers works equivalently)
- DNS and edge proxy: [Cloudflare Dashboard](https://dash.cloudflare.com) (free plan)
- Tunnels and Access: [Cloudflare Zero Trust](https://one.dash.cloudflare.com) (reachable from the **Zero Trust** sidebar in Cloudflare Dashboard)
- Source repository: GitHub (`https://github.com`)

---

## 1. Register a root domain and delegate DNS to Cloudflare

Cloudflare requires a root domain you control. Free dynamic-DNS subdomains (such as No-IP hostnames) fail at Cloudflare onboarding because you cannot change nameservers on a subdomain.

1. Register your domain (for example `example.com`) at Spaceship or another registrar.
2. Open [Cloudflare Dashboard](https://dash.cloudflare.com) and select **+ Add** -> **Connect a domain** (older UI: **Add a site**).
3. Enter your root domain, choose the **Free** plan, and accept or skip the initial DNS scan.
4. Copy the two assigned Cloudflare nameservers (for example `austin.ns.cloudflare.com` and `vera.ns.cloudflare.com`; use the exact pair Cloudflare shows for your account).
5. In **Spaceship** -> **Domain Management** -> **Nameservers / DNS servers**, switch to **Custom nameservers**, remove the default registrar nameservers (such as `launch1.spaceship.net` and `launch2.spaceship.net`), and paste the two Cloudflare nameservers.
6. Wait for Cloudflare to mark the zone **Active** (typically under 30 minutes). Verify from any terminal:

```powershell
Resolve-DnsName example.com -Type NS
```

**Important rule:** Never edit or delete `NS` rows shown inside Cloudflare's DNS page. Those rows are an informational cache of what Cloudflare last detected, not a control. Nameservers are controlled solely at the registrar.

---

## 2. Create one Cloudflare Tunnel for web and SSH

One Cloudflare Tunnel connector can publish multiple applications across different protocols (HTTP and SSH). Do **not** create two separate tunnels on the same Windows host: the `cloudflared` Windows installer hardcodes the service name `cloudflared`, so a second `service install` fails or collides with the first.

1. Open [Cloudflare Zero Trust](https://one.dash.cloudflare.com).
2. Go to **Networks** -> **Tunnels** -> **Create a tunnel** -> select **Cloudflared**.
3. Name the tunnel (for example `windows-server`) and save.
4. On the environment screen, choose **Windows** and copy the token from the install command shown by Cloudflare:

```text
cloudflared.exe service install eyJhIjoi...<token>...
```

Save that long `eyJ...` string as your **`cf_token`**. You will pass it to `github-deploy-win`, which stores it in GitHub Actions Secrets (`CLOUDFLARED_TUNNEL_TOKEN`) and configures the server automatically.

---

## 3. Add public hostnames to the tunnel

In the same tunnel, open the **Public Hostname** tab and add two routes:

| Subdomain | Domain | Service type | URL | Purpose |
|---|---|---|---|---|
| *(blank)* | `example.com` | `HTTP` | `127.0.0.1:3000` | Web app (adjust port if your app uses a different port) |
| `ssh` | `example.com` | `SSH` | `127.0.0.1:22` | Remote SSH administration |

Keep these three rules in mind:

- **Use `HTTP`, not `HTTPS`, for the web app.** TLS terminates at Cloudflare's edge; the local hop from `cloudflared` to your container speaks plain HTTP.
- **Use `127.0.0.1`, not `localhost`.** Containers bind to IPv4 loopback (`127.0.0.1:<port>`). Using `localhost` can resolve to IPv6 `::1` first and cause intermittent `502` errors.
- **Delete conflicting DNS records first.** A hostname cannot have both a standard `A`/`AAAA`/`CNAME` record and a tunnel route. If saving fails with *"An A, AAAA, or CNAME record with that host already exists"*, delete the stale record in **DNS -> Records** and retry.

Cloudflare creates the proxied `<tunnel-uuid>.cfargotunnel.com` CNAME records for both hostnames automatically.

---

## 4. Configure canonical `www` to root redirect

Use one redirect mechanism only. Do **not** add `www` as a second Public Hostname on the tunnel, or you risk a redirect loop later.

1. In [Cloudflare Dashboard](https://dash.cloudflare.com) -> select your domain -> **DNS** -> **Records** -> **Add record**:
   - Type: `CNAME`
   - Name: `www`
   - Target: `@`
   - Proxy status: **Proxied**
2. Go to **Rules** -> **Redirect Rules** -> **Create rule**:
   - Rule name: `Redirect www to root`
   - When incoming requests match: **Hostname** `equals` `www.example.com`
   - Then: **Static** redirect to `https://example.com`, status **301**
   - Deploy the rule.

*(If you want `www.example.com` to be the primary URL instead of the bare domain, invert the rule so the bare domain redirects to `https://www.example.com` and publish `www` on the tunnel.)*

---

## 5. Harden Cloudflare SSL/TLS and DNS

In [Cloudflare Dashboard](https://dash.cloudflare.com) for your zone:

1. **SSL/TLS -> Overview:** set encryption mode to **Full** (or **Flexible**; **Full** works even when the local tunnel target is plain HTTP over loopback, while ensuring edge TLS is enforced).
2. **SSL/TLS -> Edge Certificates:**
   - **Always Use HTTPS:** On
   - **Minimum TLS Version:** `1.2`
   - **HTTP Strict Transport Security (HSTS):** On, Max Age `6 months`, keep **Preload** off until you are certain
   - **Automatic HTTPS Rewrites:** On
3. **DNS -> Settings:** enable **DNSSEC** (and add the DS record at your registrar if your TLD supports it).
4. **Security -> Bots:** leave **Bot Fight Mode** off if your app exposes JSON APIs called by scripts or health checks.

---

## 6. Protect `ssh.example.com` with Cloudflare Access (recommended)

Without an Access policy, anyone on the internet who discovers `ssh.example.com` can attempt SSH handshakes against your home server. Cloudflare Access Free covers up to 50 users.

1. In [Cloudflare Zero Trust](https://one.dash.cloudflare.com), go to **Access** -> **Applications** -> **Add an application** -> **Self-hosted**.
2. Set **Application name** (for example `SSH - example.com`), **Session duration** (`8 hours`), and **Public hostname** (`ssh.example.com`).
3. Add an **Allow** policy:
   - Policy name: `Owner Allow`
   - Action: **Allow**
   - Include rule: **Emails** -> your login email address
4. *(Optional for headless scripts)* Create a token under **Access** -> **Service Auth** -> **Service Tokens**, and add a second **Service Auth** policy to the SSH application including that token.

---

## 7. Prepare your local client PC for SSH

On the Windows/macOS/Linux machine where you run the agent and SSH:

1. Install `cloudflared` locally:
   - Windows: `winget install --id Cloudflare.cloudflared -e` (or download `cloudflared-windows-amd64.exe` from [Cloudflare releases](https://github.com/cloudflare/cloudflared/releases/latest))
   - macOS: `brew install cloudflared`
2. Ensure an Ed25519 SSH keypair exists:
   ```powershell
   ssh-keygen -t ed25519 -C "server-key"
   ```
3. Add a `ProxyCommand` entry in `~/.ssh/config` (on Windows, `C:\Users\<you>\.ssh\config`, quoting the path if it contains spaces):
   ```text
   Host ssh.example.com
     ProxyCommand "C:\Program Files\cloudflared\cloudflared.exe" access ssh --hostname %h
     ServerAliveInterval 30
     ServerAliveCountMax 3
   ```

---

## 8. Prepare your GitHub repository

1. Ensure `git` and `gh` CLI are installed and authenticated locally (`gh auth login`).
2. **Make the repository Private** before using a self-hosted Windows runner with Administrator privileges. Public repositories with self-hosted runners allow pull-request or workflow triggers from external contributors to risk code execution on your host.
3. Have these five values ready to pass to `github-deploy-win`:
   - `domain`: for example `www.example.com` (or `example.com`)
   - `ssh`: for example `ssh.example.com` (plus a direct LAN/public IP if the blank server does not have `sshd` and `cloudflared` running yet)
   - `user`: Windows Administrator username (for example `Admin`)
   - `pass`: Windows Administrator password (never committed to git)
   - `cf_token`: the `eyJ...` Cloudflare Tunnel token from step 2

---

## 9. Optional: domain email forwarding and sending

If you also want `contact@example.com` email support:

- **Receiving (Cloudflare Email Routing):** In Cloudflare Dashboard -> **Email** -> **Email Routing**, add and verify your destination Gmail address, create a **catch-all** rule forwarding `*@example.com` to Gmail, and let Cloudflare insert its MX and SPF records. Add a Gmail filter (`To: @example.com` -> *Never send it to Spam*).
- **Sending (SMTP relay):** Cloudflare Email Sending on Workers Free only delivers to verified destination addresses inside your own account, so use a free SMTP relay such as [Brevo](https://www.brevo.com) or [Resend](https://resend.com) for sending to external recipients. Add the relay's DKIM TXT record, merge its SPF include into a **single** `@` TXT SPF record (for example `v=spf1 include:_spf.mx.cloudflare.net include:spf.brevo.com ~all`), add a `_dmarc` TXT record (`v=DMARC1; p=none; rua=mailto:<your-gmail>`, upgrading to `p=quarantine` after clean reports), and configure **Send mail as** in Gmail over port `587` TLS.

---

## Pre-deploy checklist

Before invoking `github-deploy-win`, confirm:

- [ ] `Resolve-DnsName <domain> -Type NS` returns your Cloudflare nameservers
- [ ] Tunnel `Public Hostname` includes both `<domain>` -> `HTTP 127.0.0.1:<port>` and `ssh.<domain>` -> `SSH 127.0.0.1:22`
- [ ] You have the tunnel `cf_token` (`eyJ...`)
- [ ] GitHub repository is Private and `gh auth status` succeeds locally
- [ ] If the Windows 11 remote is completely blank (no `sshd` or `cloudflared` yet), you either have its direct IP or are ready to paste the generated PowerShell bootstrap one-liner once on the remote
