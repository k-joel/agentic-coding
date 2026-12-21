#!/usr/bin/env python3
# /// script
# requires-python = ">=3.9"
# dependencies = ["paramiko>=3.4"]
# ///
"""Preflight SSH probe and remote command runner for github-deploy-win.

Connects to a Windows host either directly (LAN or public IP) or through
`cloudflared access tcp`, authenticating by key first and password second.
Success is decided by the remote process exit code only, so benign
PowerShell CLIXML noise on stderr never reads as failure.

Usage:
  uv run ssh_preflight.py probe --host <host> --user <user> [--password <pass>] [--key <path>]
  uv run ssh_preflight.py exec --host <host> --user <user> --command "<powershell>"
  uv run ssh_preflight.py probe --host <ssh-host> --tunnel --user <user> --password <pass>

Exit codes: 0 success, 2 host unreachable, 3 remote command failed, 4 authentication failed.
"""

import argparse
import base64
import json
import os
import socket
import subprocess
import sys
import time

import paramiko

DEFAULT_KEY = os.path.join(os.path.expanduser("~"), ".ssh", "id_ed25519")
CONNECT_TIMEOUT = 25
PROBE_COMMAND = (
    "Write-Output ('HOST=' + (hostname)); "
    "Write-Output ('USER=' + (whoami)); "
    "Write-Output ('SSHD=' + [string](Get-Service sshd -ErrorAction SilentlyContinue).Status); "
    "Write-Output ('CLOUDFLARED=' + [string](Get-Service cloudflared -ErrorAction SilentlyContinue).Status); "
    "Write-Output ('POLICY=' + (Get-ExecutionPolicy -Scope LocalMachine)); "
    "$d = 'C:\\Program Files\\Docker\\Docker\\resources\\bin\\docker.exe'; "
    "Write-Output ('DOCKER=' + [string](Test-Path $d))"
)


def fail(message, code=2):
    print(json.dumps({"ok": False, "error": message}), file=sys.stderr)
    sys.exit(code)


def wait_for_port(host, port, timeout=30, process=None):
    deadline = time.time() + timeout
    while time.time() < deadline:
        if process is not None and process.poll() is not None:
            return False
        try:
            with socket.create_connection((host, port), timeout=2):
                return True
        except OSError:
            time.sleep(0.5)
    return False


def encode_powershell(command):
    payload = command.encode("utf-16-le")
    return base64.b64encode(payload).decode("ascii")


def start_tunnel(host, local_port):
    exe = os.path.expandvars(
        os.environ.get("CLOUDFLARED_PATH", r"C:\Program Files (x86)\cloudflared\cloudflared.exe")
    )
    if not os.path.exists(exe):
        exe = "cloudflared"
    args = [exe, "access", "tcp", "--hostname", host, "--url", f"127.0.0.1:{local_port}"]
    process = subprocess.Popen(
        args, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=0
    )
    if not wait_for_port("127.0.0.1", local_port, timeout=45, process=process):
        exit_code = process.poll()
        if exit_code is not None:
            fail(f"cloudflared access tcp exited with code {exit_code} before opening 127.0.0.1:{local_port}")
        process.terminate()
        fail(f"cloudflared access tcp did not open 127.0.0.1:{local_port} for {host}")
    return process


def connect(host, port, user, password, key_path):
    client = paramiko.SSHClient()
    client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    errors = []
    auth_failures = 0
    conn_failures = 0

    if key_path and os.path.exists(key_path):
        try:
            client.connect(
                hostname=host,
                port=port,
                username=user,
                key_filename=key_path,
                timeout=CONNECT_TIMEOUT,
                allow_agent=False,
                look_for_keys=False,
            )
            return client, "key"
        except paramiko.AuthenticationException:
            errors.append("key rejected")
            auth_failures += 1
        except Exception as exc:  # noqa: BLE001
            errors.append(f"key error: {exc}")
            conn_failures += 1

    if password:
        try:
            client.connect(
                hostname=host,
                port=port,
                username=user,
                password=password,
                timeout=CONNECT_TIMEOUT,
                allow_agent=False,
                look_for_keys=False,
            )
            return client, "password"
        except paramiko.AuthenticationException:
            errors.append("password rejected")
            auth_failures += 1
        except Exception as exc:  # noqa: BLE001
            errors.append(f"password error: {exc}")
            conn_failures += 1

    detail = "; ".join(errors) if errors else "no credential supplied"
    if auth_failures and not conn_failures:
        fail(f"authentication failed: {detail}", code=4)
    if conn_failures and not auth_failures:
        fail(f"host unreachable: {detail}", code=2)
    if errors:
        fail(f"connection and authentication failed: {detail}", code=2)
    fail(f"authentication failed: {detail}", code=4)


def run(client, command):
    wrapped = f"powershell -NoProfile -EncodedCommand {encode_powershell(command)}"
    _, stdout, stderr = client.exec_command(wrapped, timeout=180)
    out = stdout.read().decode("utf-8", "replace")
    err = stderr.read().decode("utf-8", "replace")
    code = stdout.channel.recv_exit_status()
    return code, out, err


def strip_clixml(text):
    kept = []
    for line in text.splitlines():
        probe = line.strip()
        if not probe:
            continue
        if probe.startswith("#< CLIXML") or probe.startswith("<Objs"):
            continue
        if probe.startswith("<") or probe.startswith("</"):
            continue
        if "schemas.microsoft.com/powershell" in probe:
            continue
        kept.append(line)
    return "\n".join(kept)


def main():
    parser = argparse.ArgumentParser(description="SSH preflight for github-deploy-win")
    parser.add_argument("action", choices=["probe", "exec"])
    parser.add_argument("--host", required=True)
    parser.add_argument("--user", required=True)
    parser.add_argument("--password")
    parser.add_argument("--key", default=DEFAULT_KEY)
    parser.add_argument("--port", type=int, default=22)
    parser.add_argument("--tunnel", action="store_true", help="route through cloudflared access tcp")
    parser.add_argument("--local-port", type=int, default=2222)
    parser.add_argument("--command", help="PowerShell to execute for the exec action")
    args = parser.parse_args()

    if args.action == "exec" and not args.command:
        parser.error("exec requires --command")

    tunnel = None
    target_host, target_port = args.host, args.port
    if args.tunnel:
        tunnel = start_tunnel(args.host, args.local_port)
        target_host, target_port = "127.0.0.1", args.local_port

    try:
        client, method = connect(target_host, target_port, args.user, args.password, args.key)
        command = PROBE_COMMAND if args.action == "probe" else args.command
        code, out, err = run(client, command)
        client.close()

        clean_out = strip_clixml(out)
        clean_err = strip_clixml(err)

        if args.action == "probe":
            facts = {}
            for line in clean_out.splitlines():
                if "=" in line:
                    key, value = line.split("=", 1)
                    facts[key.strip()] = value.strip()
            print(
                json.dumps(
                    {
                        "ok": code == 0,
                        "auth": method,
                        "exit_code": code,
                        "facts": facts,
                        "stderr": clean_err,
                    },
                    indent=2,
                )
            )
        else:
            if clean_out:
                print(clean_out)
            if clean_err:
                print(clean_err, file=sys.stderr)

        sys.exit(0 if code == 0 else 3)
    finally:
        if tunnel is not None:
            tunnel.terminate()


if __name__ == "__main__":
    main()
