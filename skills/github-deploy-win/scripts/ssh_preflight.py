#!/usr/bin/env python3
# /// script
# requires-python = ">=3.9"
# dependencies = ["paramiko>=3.4"]
# ///
"""Preflight SSH probe and remote command runner for github-deploy-win.

Connects to a Windows host either directly (LAN or public IP) or through
`cloudflared access tcp`, authenticating by key first and password second.
Unknown host keys are rejected unless the caller explicitly opts in with
`--trust-new-host`, which records the SHA-256 fingerprint in known_hosts.
Success is decided by the remote process exit code only, so benign
PowerShell CLIXML noise on stderr never reads as failure.

Usage:
  uv run ssh_preflight.py probe --host ssh.example.com --user Admin
  uv run ssh_preflight.py probe --host ssh.example.com --user Admin --password-stdin
  uv run ssh_preflight.py probe --host ssh.example.com --tunnel --user Admin
  uv run ssh_preflight.py exec --host ssh.example.com --user Admin --command "Get-Service sshd"

Password input: prefer the SSH_PASSWORD environment variable or --password-stdin
over --password so the value stays out of shell history and process listings.

Exit codes: 0 success, 2 host unreachable, 3 remote command failed, 4 authentication failed.
"""

import argparse
import base64
import getpass
import hashlib
import json
import os
import shutil
import socket
import subprocess
import sys
import time

import paramiko

DEFAULT_KEY = os.path.join(os.path.expanduser("~"), ".ssh", "id_ed25519")
DEFAULT_KNOWN_HOSTS = os.path.join(os.path.expanduser("~"), ".ssh", "known_hosts")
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


def host_key_fingerprint(key):
    digest = hashlib.sha256(key.asbytes()).digest()
    return "SHA256:" + base64.b64encode(digest).decode("ascii").rstrip("=")


class ExplicitHostKeyPolicy(paramiko.MissingHostKeyPolicy):
    """Reject unknown host keys unless the caller explicitly trusts them."""

    def __init__(self, trust_new_host, known_hosts_path):
        self.trust_new_host = trust_new_host
        self.known_hosts_path = known_hosts_path

    def missing_host_key(self, client, hostname, key):
        fingerprint = host_key_fingerprint(key)
        if not self.trust_new_host:
            raise paramiko.SSHException(
                f"unknown host key for {hostname} ({key.get_name()} {fingerprint}); "
                "verify the fingerprint with the user and re-run with --trust-new-host to record it"
            )
        directory = os.path.dirname(self.known_hosts_path) or "."
        os.makedirs(directory, exist_ok=True)
        entry = f"{hostname} {key.get_name()} {base64.b64encode(key.asbytes()).decode('ascii')}\n"
        with open(self.known_hosts_path, "a", encoding="utf-8") as handle:
            handle.write(entry)
        client.get_host_keys().add(hostname, key.get_name(), key)
        print(
            json.dumps(
                {
                    "warning": "trusted new host key",
                    "host": hostname,
                    "fingerprint": fingerprint,
                }
            ),
            file=sys.stderr,
        )


def load_known_hosts(client, known_hosts_path):
    if known_hosts_path and os.path.exists(known_hosts_path):
        client.load_host_keys(known_hosts_path)
    else:
        client.load_system_host_keys()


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


def resolve_cloudflared():
    candidates = []
    env_path = os.environ.get("CLOUDFLARED_PATH")
    if env_path:
        candidates.append(env_path)
    candidates.extend(
        [
            r"C:\Program Files\cloudflared\cloudflared.exe",
            r"C:\Program Files (x86)\cloudflared\cloudflared.exe",
        ]
    )
    for candidate in candidates:
        if candidate and os.path.exists(candidate):
            return candidate
    return shutil.which("cloudflared")


def start_tunnel(host, local_port):
    exe = resolve_cloudflared()
    if not exe:
        fail("cloudflared executable not found; install it or set CLOUDFLARED_PATH")
    args = [exe, "access", "tcp", "--hostname", host, "--url", f"127.0.0.1:{local_port}"]
    try:
        process = subprocess.Popen(
            args, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=0
        )
    except OSError as exc:
        fail(f"failed to start cloudflared: {exc}")
    if not wait_for_port("127.0.0.1", local_port, timeout=45, process=process):
        exit_code = process.poll()
        if exit_code is not None:
            fail(f"cloudflared access tcp exited with code {exit_code} before opening 127.0.0.1:{local_port}")
        process.terminate()
        fail(f"cloudflared access tcp did not open 127.0.0.1:{local_port} for {host}")
    return process


def is_host_key_error(exc):
    return isinstance(exc, paramiko.BadHostKeyException) or "unknown host key" in str(exc)


def connect(host, port, user, password, key_path, trust_new_host, known_hosts_path):
    client = paramiko.SSHClient()
    load_known_hosts(client, known_hosts_path)
    client.set_missing_host_key_policy(ExplicitHostKeyPolicy(trust_new_host, known_hosts_path))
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
            if is_host_key_error(exc):
                fail(f"host key verification failed: {exc}", code=2)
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
            if is_host_key_error(exc):
                fail(f"host key verification failed: {exc}", code=2)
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
    in_clixml = False
    for line in text.splitlines():
        probe = line.strip()
        if in_clixml:
            if "</Objs>" in probe:
                in_clixml = False
            continue
        if probe.startswith("#< CLIXML"):
            if "</Objs>" not in probe:
                in_clixml = True
            continue
        if probe.startswith("<Objs") or "schemas.microsoft.com/powershell" in probe:
            if "</Objs>" not in probe:
                in_clixml = True
            continue
        kept.append(line)
    return "\n".join(kept)


def resolve_password(args):
    if args.password:
        return args.password
    if args.password_stdin:
        if sys.stdin.isatty():
            return getpass.getpass("SSH password: ")
        return sys.stdin.readline().rstrip("\r\n")
    return os.environ.get("SSH_PASSWORD")


def main():
    parser = argparse.ArgumentParser(description="SSH preflight for github-deploy-win")
    parser.add_argument("action", choices=["probe", "exec"])
    parser.add_argument("--host", required=True)
    parser.add_argument("--user", required=True)
    parser.add_argument("--password", help="password (fallback; prefer --password-stdin or SSH_PASSWORD)")
    parser.add_argument("--password-stdin", action="store_true", help="read the password from stdin")
    parser.add_argument("--key", default=DEFAULT_KEY)
    parser.add_argument("--known-hosts", default=DEFAULT_KNOWN_HOSTS)
    parser.add_argument(
        "--trust-new-host",
        action="store_true",
        help="record an unknown host key after verifying its fingerprint",
    )
    parser.add_argument("--port", type=int, default=22)
    parser.add_argument("--tunnel", action="store_true", help="route through cloudflared access tcp")
    parser.add_argument("--local-port", type=int, default=2222)
    parser.add_argument("--command", help="PowerShell to execute for the exec action")
    args = parser.parse_args()

    if args.action == "exec" and not args.command:
        parser.error("exec requires --command")

    password = resolve_password(args)

    tunnel = None
    target_host, target_port = args.host, args.port
    if args.tunnel:
        tunnel = start_tunnel(args.host, args.local_port)
        target_host, target_port = "127.0.0.1", args.local_port

    try:
        client, method = connect(
            target_host,
            target_port,
            args.user,
            password,
            args.key,
            args.trust_new_host,
            args.known_hosts,
        )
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
