#!/usr/bin/env python3
"""
Git Commit and Push Script

This script automates the process of committing and pushing changes to a GitHub repository.

Usage:
    python push_commit.py --repo-path <path> --message <commit-message> [--branch <branch>] [--init] [--all]

Example:
    python push_commit.py --repo-path ./my-project --message "Initial commit" --branch main
"""

import argparse
import subprocess
import os
import sys

def run_command(command, cwd=None):
    """Run a shell command and return output.

    `command` may be a string (run through the shell) or a list of args
    (executed directly). Pass a list whenever arguments come from user
    input so they are not interpreted by the shell.
    """
    try:
        result = subprocess.run(
            command,
            shell=not isinstance(command, list),
            cwd=cwd,
            capture_output=True,
            text=True,
            check=True
        )
        return result.stdout.strip(), result.stderr.strip(), result.returncode
    except subprocess.CalledProcessError as e:
        return e.stdout.strip(), e.stderr.strip(), e.returncode

def check_git_installed():
    """Check if git is installed and available."""
    stdout, stderr, returncode = run_command("git --version")
    if returncode != 0:
        print("❌ Git is not installed or not in PATH")
        return False
    print(f"✅ Git version: {stdout}")
    return True

def is_git_repository(path):
    """Check if the given path is a git repository."""
    git_dir = os.path.join(path, ".git")
    return os.path.exists(git_dir)

def initialize_git_repo(path):
    """Initialize a new git repository."""
    print(f"Initializing git repository in {path}")
    
    # Initialize git
    stdout, stderr, returncode = run_command("git init", cwd=path)
    if returncode != 0:
        print(f"❌ Failed to initialize git: {stderr}")
        return False
    
    # Create initial README
    readme_path = os.path.join(path, "README.md")
    if not os.path.exists(readme_path):
        with open(readme_path, "w") as f:
            f.write(f"# {os.path.basename(path)}\n\nProject description goes here.\n")
    
    return True

def commit_and_push(path, commit_message, branch=None, stage_all=False, init=False):
    """Commit changes and push to remote."""
    
    # Check if repository exists
    initialized = False
    if not is_git_repository(path):
        if init:
            if not initialize_git_repo(path):
                return False
            initialized = True
        else:
            print(f"❌ Not a git repository: {path} (pass --init to initialize one)")
            return False
    
    # Stage changes (tracked files only unless --all is given)
    print("Adding files to git...")
    add_command = ["git", "add", "."] if stage_all else ["git", "add", "-u"]
    stdout, stderr, returncode = run_command(add_command, cwd=path)
    if returncode != 0:
        print(f"❌ Failed to add files: {stderr}")
        return False
    if initialized:
        readme_path = os.path.join(path, "README.md")
        if os.path.exists(readme_path):
            stdout, stderr, returncode = run_command(["git", "add", "README.md"], cwd=path)
            if returncode != 0:
                print(f"❌ Failed to add README: {stderr}")
                return False
    
    # Check if there are staged changes to commit
    stdout, stderr, returncode = run_command(["git", "diff", "--cached", "--quiet"], cwd=path)
    if returncode > 1:
        print(f"❌ Failed to check staged changes: {stderr}")
        return False
    if returncode == 0:
        print("⚠️ No staged changes to commit (use --all to include untracked files)")
        return True
    
    # Commit changes
    print(f"Committing changes with message: '{commit_message}'")
    stdout, stderr, returncode = run_command(["git", "commit", "-m", commit_message], cwd=path)
    if returncode != 0:
        print(f"❌ Failed to commit: {stderr}")
        return False
    print(f"✅ Committed: {stdout}")
    
    # Check if remote is set
    stdout, stderr, returncode = run_command("git remote -v", cwd=path)
    if not stdout:
        print("⚠️ No remote repository set. Commit was successful locally.")
        print("   To set a remote: git remote add origin <url>")
        print("   Then push: git push -u origin HEAD")
        return True
    
    # Determine branch to push
    if branch is None:
        stdout, stderr, returncode = run_command(["git", "rev-parse", "--abbrev-ref", "HEAD"], cwd=path)
        if returncode != 0:
            print(f"❌ Failed to determine current branch: {stderr}")
            return False
        branch = stdout.strip()
        if branch == "HEAD":
            print("❌ Detached HEAD; pass --branch <name> to specify the branch to push")
            return False
    
    # Push to remote
    print(f"Pushing to remote repository...")
    stdout, stderr, returncode = run_command(["git", "push", "-u", "origin", branch], cwd=path)
    if returncode != 0:
        print(f"❌ Failed to push: {stderr}")
        return False
    
    print(f"✅ Successfully pushed to {branch}")
    return True

def main():
    parser = argparse.ArgumentParser(description="Commit and push changes to git repository")
    parser.add_argument("--repo-path", required=True, help="Path to git repository")
    parser.add_argument("--message", required=True, help="Commit message")
    parser.add_argument("--branch", default=None, help="Branch to push (default: current branch)")
    parser.add_argument("--init", action="store_true", help="Initialize a git repository if the path is not one")
    parser.add_argument("--all", dest="stage_all", action="store_true", help="Stage untracked files as well as tracked changes")
    
    args = parser.parse_args()
    
    # Check if git is installed
    if not check_git_installed():
        return 1
    
    # Check if path exists
    if not os.path.exists(args.repo_path):
        print(f"❌ Path does not exist: {args.repo_path}")
        return 1
    
    # Commit and push
    success = commit_and_push(
        args.repo_path,
        args.message,
        branch=args.branch,
        stage_all=args.stage_all,
        init=args.init
    )
    
    if success:
        print("\n🎉 Successfully committed and pushed changes!")
        return 0
    else:
        print("\n❌ Failed to commit and push changes.")
        return 1

if __name__ == "__main__":
    sys.exit(main())