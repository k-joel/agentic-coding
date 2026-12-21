#!/usr/bin/env python3
"""
GitHub Repository Creator

This script creates a new GitHub repository using the GitHub API.
Requires a GitHub token in the GH_TOKEN or GITHUB_TOKEN environment variable.

Usage:
    python create_repo.py --name <repo-name> [--description <description>] [--private] [--add-readme] [--gitignore <template>]

Example:
    export GH_TOKEN=<token>
    python create_repo.py --name my-test-repo --description "Test repository"
"""

import argparse
import requests
import os
import sys
import json

def create_github_repository(token, repo_name, description="", private=False, add_readme=False, gitignore_template=None):
    """
    Create a new GitHub repository.
    
    Args:
        token (str): GitHub Personal Access Token
        repo_name (str): Name of the repository to create
        description (str): Repository description
        private (bool): Whether the repository should be private
        add_readme (bool): Initialize the repository with a README
        gitignore_template (str): Optional .gitignore template name (implies an initial commit)
    
    Returns:
        dict: Repository information if successful, None if failed
    """
    url = "https://api.github.com/user/repos"
    
    headers = {
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2026-03-10",
        "User-Agent": "github-skill-create-repo",
        "Content-Type": "application/json"
    }
    
    data = {
        "name": repo_name,
        "description": description,
        "private": private
    }
    if add_readme or gitignore_template:
        data["auto_init"] = True
    if gitignore_template:
        data["gitignore_template"] = gitignore_template
    
    try:
        response = requests.post(url, headers=headers, json=data)
        response.raise_for_status()
        
        repo_info = response.json()
        print(f"✅ Repository created successfully!")
        print(f"   Name: {repo_info['name']}")
        print(f"   URL: {repo_info['html_url']}")
        print(f"   SSH URL: {repo_info['ssh_url']}")
        print(f"   Clone URL: {repo_info['clone_url']}")
        print(f"   Private: {repo_info['private']}")
        
        return repo_info
        
    except requests.exceptions.HTTPError as e:
        print(f"❌ HTTP Error: {e}")
        if response.status_code == 401:
            print("   Authentication failed. Check your PAT token.")
        elif response.status_code == 422:
            print("   Repository might already exist or name is invalid.")
            error_data = response.json()
            if 'errors' in error_data:
                for error in error_data['errors']:
                    print(f"   - {error.get('message', 'Unknown error')}")
        else:
            print(f"   Status code: {response.status_code}")
            print(f"   Response: {response.text}")
        return None
    except Exception as e:
        print(f"❌ Error: {e}")
        return None

def main():
    parser = argparse.ArgumentParser(description="Create a GitHub repository")
    parser.add_argument("--name", required=True, help="Repository name")
    parser.add_argument("--description", default="", help="Repository description")
    parser.add_argument("--private", action="store_true", help="Make repository private (default: public)")
    parser.add_argument("--add-readme", action="store_true", help="Initialize the repository with a README")
    parser.add_argument("--gitignore", default=None, help="Add a .gitignore template by name (e.g. Python); implies an initial commit")
    
    args = parser.parse_args()
    
    token = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
    if not token:
        print("❌ No GitHub token found. Set GH_TOKEN or GITHUB_TOKEN in the environment.")
        return 1
    
    print(f"Creating repository: {args.name}")
    print(f"Description: {args.description}")
    print(f"Visibility: {'Private' if args.private else 'Public'}")
    
    result = create_github_repository(
        token=token,
        repo_name=args.name,
        description=args.description,
        private=args.private,
        add_readme=args.add_readme,
        gitignore_template=args.gitignore
    )
    
    if result:
        print("\n🎉 Repository created successfully!")
        print(f"🔗 Browse: {result['html_url']}")
        print(f"📋 Clone: git clone {result['clone_url']}")
        return 0
    else:
        print("\n❌ Failed to create repository.")
        return 1

if __name__ == "__main__":
    sys.exit(main())