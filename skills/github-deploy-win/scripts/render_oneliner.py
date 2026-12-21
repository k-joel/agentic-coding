#!/usr/bin/env python3
# /// script
# requires-python = ">=3.9"
# dependencies = []
# ///
"""Render the blank-host PowerShell bootstrap one-liner for github-deploy-win.

Prints a single elevated PowerShell command that installs OpenSSH Server,
starts sshd, opens TCP 22, installs cloudflared as a Windows service with the
tunnel token, and sets LocalMachine ExecutionPolicy to RemoteSigned.

The token is read from --cf-token or stdin and never written to disk.

Usage:
  uv run render_oneliner.py --cf-token "<eyJ...>"
  Get-Content token.txt | uv run render_oneliner.py
"""

import argparse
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
        "if (-not (Test-Path $cf)) { New-Item -ItemType Directory -Force -Path (Split-Path $cf) | Out-Null; "
        "Invoke-WebRequest -Uri 'https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-windows-amd64.exe' -OutFile $cf }"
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
    parser.add_argument("--cf-token", help="Cloudflare Tunnel connector token (or pass on stdin)")
    args = parser.parse_args()

    token = args.cf_token
    if not token:
        if sys.stdin.isatty():
            token = input("Cloudflare Tunnel token: ").strip()
        else:
            token = sys.stdin.read().strip()
    if not token:
        parser.error("a Cloudflare Tunnel token is required via --cf-token or stdin")
    if not re.fullmatch(r"[A-Za-z0-9+/=_-]+", token):
        parser.error("token must contain only base64/token characters [A-Za-z0-9+/=_-]")

    print(build(token))


if __name__ == "__main__":
    main()
