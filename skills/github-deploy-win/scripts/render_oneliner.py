#!/usr/bin/env python3
# /// script
# requires-python = ">=3.9"
# dependencies = []
# ///
"""Render the blank-host PowerShell bootstrap one-liner for github-deploy-win.

Prints a single elevated PowerShell command that installs OpenSSH Server,
starts sshd, opens TCP 22, installs cloudflared as a Windows service with the
tunnel token, and sets LocalMachine ExecutionPolicy to RemoteSigned.

The token is read from CLOUDFLARED_TUNNEL_TOKEN, stdin, or --cf-token (fallback)
and never written to disk. The cloudflared download verifies the GitHub release
asset SHA-256 digest when present; otherwise it warns and relies on HTTPS from
GitHub.

Usage:
  uv run render_oneliner.py
  Get-Content token.txt | uv run render_oneliner.py
"""

import argparse
import getpass
import os
import re
import sys

STEPS = [
    "Set-ExecutionPolicy RemoteSigned -Scope LocalMachine -Force",
    "Add-WindowsCapability -Online -Name OpenSSH.Server~~~~0.0.1.0",
    "Set-Service sshd -StartupType Automatic",
    "Start-Service sshd",
    "New-NetFirewallRule -Name 'OpenSSH-Server-In-TCP' -DisplayName 'OpenSSH Server (TCP 22)' -Enabled True -Direction Inbound -Protocol TCP -Action Allow -LocalPort 22 -ErrorAction SilentlyContinue",
    (
        "$cf='C:\\Program Files\\cloudflared\\cloudflared.exe'; "
        "if (-not (Test-Path $cf)) { "
        "New-Item -ItemType Directory -Force -Path (Split-Path $cf) | Out-Null; "
        "$rel = Invoke-RestMethod -Uri 'https://api.github.com/repos/cloudflare/cloudflared/releases/latest' -Headers @{ 'User-Agent' = 'github-deploy-win' }; "
        "$asset = $rel.assets | Where-Object { $_.name -eq 'cloudflared-windows-amd64.exe' } | Select-Object -First 1; "
        "if (-not $asset) { throw 'cloudflared release asset not found' }; "
        "Invoke-WebRequest -Uri $asset.browser_download_url -OutFile $cf; "
        "if ($asset.digest -like 'sha256:*') { "
        "$expected = $asset.digest.Substring(7).ToLower(); "
        "$actual = (Get-FileHash -Algorithm SHA256 -Path $cf).Hash.ToLower(); "
        "if ($actual -ne $expected) { Remove-Item -Force $cf; throw 'cloudflared SHA-256 mismatch' } "
        "} else { Write-Warning 'cloudflared asset has no SHA-256 digest; relying on HTTPS from GitHub' } "
        "}"
    ),
]


def build(token):
    steps = list(STEPS)
    executable = "C:\\Program Files\\cloudflared\\cloudflared.exe"
    steps.append(f"& '{executable}' service install '{token}'")
    steps.append("Set-Service cloudflared -StartupType Automatic; Start-Service cloudflared")
    steps.append(
        "\"BOOTSTRAP_COMPLETE sshd=$((Get-Service sshd).Status) "
        "cloudflared=$((Get-Service cloudflared).Status)\""
    )
    return "; ".join(steps)


def main():
    parser = argparse.ArgumentParser(description="Render the blank-host bootstrap one-liner")
    parser.add_argument(
        "--cf-token",
        help="Cloudflare Tunnel connector token (fallback; prefer CLOUDFLARED_TUNNEL_TOKEN or stdin)",
    )
    args = parser.parse_args()

    token = args.cf_token or os.environ.get("CLOUDFLARED_TUNNEL_TOKEN")
    if not token:
        if sys.stdin.isatty():
            token = getpass.getpass("Cloudflare Tunnel token: ").strip()
        else:
            token = sys.stdin.read().strip()
    if not token:
        parser.error("a Cloudflare Tunnel token is required via CLOUDFLARED_TUNNEL_TOKEN, stdin, or --cf-token")
    if not re.fullmatch(r"[A-Za-z0-9+/=_-]+", token):
        parser.error("token must contain only base64/token characters [A-Za-z0-9+/=_-]")

    print(build(token))


if __name__ == "__main__":
    main()
