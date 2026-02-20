#!/usr/bin/env python3
"""Check git status of all 5 Blastoff-Labs repositories and display a summary."""

import subprocess
import os
from pathlib import Path
from datetime import datetime

REPOS = [
    "Blastoff-Labs",
    "Blue-Sage",
    "Coast-Guard",
    "Kingsway",
    "Tersiocity",
    "techpastorsolutions",
]

BASE_DIR = Path.home() / "Documents" / "GitHub"

# ANSI colors
GREEN  = "\033[92m"
YELLOW = "\033[93m"
RED    = "\033[91m"
CYAN   = "\033[96m"
BOLD   = "\033[1m"
DIM    = "\033[2m"
RESET  = "\033[0m"


def run(cmd, cwd):
    result = subprocess.run(
        cmd, cwd=cwd, capture_output=True, text=True
    )
    return result.stdout.strip(), result.stderr.strip()


def get_repo_info(name):
    path = BASE_DIR / name
    if not path.exists():
        return {"name": name, "error": "Directory not found"}

    info = {"name": name, "path": str(path)}

    # Current branch
    branch, err = run(["git", "branch", "--show-current"], path)
    info["branch"] = branch or "(detached HEAD)"

    # Ahead/behind remote
    tracking, _ = run(
        ["git", "rev-parse", "--abbrev-ref", "--symbolic-full-name", "@{u}"],
        path,
    )
    if tracking:
        ahead_behind, _ = run(
            ["git", "rev-list", "--left-right", "--count", "HEAD...@{u}"],
            path,
        )
        if ahead_behind:
            parts = ahead_behind.split()
            info["ahead"]  = int(parts[0]) if len(parts) > 0 else 0
            info["behind"] = int(parts[1]) if len(parts) > 1 else 0
        else:
            info["ahead"] = info["behind"] = 0
        info["remote"] = tracking
    else:
        info["ahead"] = info["behind"] = 0
        info["remote"] = None

    # Working tree status
    status_out, _ = run(["git", "status", "--porcelain"], path)
    lines = [l for l in status_out.splitlines() if l.strip()]

    staged     = sum(1 for l in lines if l[0] not in (" ", "?", "!"))
    unstaged   = sum(1 for l in lines if l[1] not in (" ", "?", "!") and l[0] == " ")
    untracked  = sum(1 for l in lines if l[:2] == "??")

    info["staged"]    = staged
    info["unstaged"]  = unstaged
    info["untracked"] = untracked
    info["clean"]     = len(lines) == 0

    # Last commit
    log, _ = run(
        ["git", "log", "-1", "--format=%h|%s|%cr", "--no-walk"],
        path,
    )
    if log:
        parts = log.split("|", 2)
        info["last_hash"]    = parts[0] if len(parts) > 0 else ""
        info["last_msg"]     = parts[1] if len(parts) > 1 else ""
        info["last_when"]    = parts[2] if len(parts) > 2 else ""
    else:
        info["last_hash"] = info["last_msg"] = info["last_when"] = ""

    # Stash count
    stash_out, _ = run(["git", "stash", "list"], path)
    info["stashes"] = len([l for l in stash_out.splitlines() if l.strip()])

    return info


def status_icon(info):
    if info.get("error"):
        return f"{RED}✗{RESET}"
    if info["clean"] and info["ahead"] == 0 and info["behind"] == 0:
        return f"{GREEN}✓{RESET}"
    if info["behind"] > 0:
        return f"{RED}↓{RESET}"
    return f"{YELLOW}~{RESET}"


def print_summary(repos_info):
    width = 72
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    print()
    print(f"{BOLD}{'─' * width}{RESET}")
    print(f"{BOLD}  Git Repository Status Summary{RESET}   {DIM}{now}{RESET}")
    print(f"{BOLD}{'─' * width}{RESET}")

    for info in repos_info:
        icon = status_icon(info)
        name = f"{BOLD}{CYAN}{info['name']:<18}{RESET}"

        if info.get("error"):
            print(f"  {icon}  {name}  {RED}{info['error']}{RESET}")
            continue

        branch_str = f"{info['branch']}"
        remote_str = ""
        if info["ahead"]:
            remote_str += f" {GREEN}↑{info['ahead']}{RESET}"
        if info["behind"]:
            remote_str += f" {RED}↓{info['behind']}{RESET}"
        if not info["remote"]:
            remote_str = f" {DIM}(no remote){RESET}"

        changes = []
        if info["staged"]:
            changes.append(f"{GREEN}{info['staged']} staged{RESET}")
        if info["unstaged"]:
            changes.append(f"{YELLOW}{info['unstaged']} modified{RESET}")
        if info["untracked"]:
            changes.append(f"{DIM}{info['untracked']} untracked{RESET}")
        if info["stashes"]:
            changes.append(f"{YELLOW}{info['stashes']} stashed{RESET}")
        if info["clean"]:
            changes.append(f"{GREEN}clean{RESET}")

        changes_str = ", ".join(changes)

        print(f"  {icon}  {name}  {CYAN}[{branch_str}]{RESET}{remote_str}")
        print(f"           {DIM}Last:{RESET} {info['last_hash']} {info['last_msg'][:45]:<45} {DIM}{info['last_when']}{RESET}")
        print(f"           {DIM}Work:{RESET} {changes_str}")
        print()

    # Totals
    clean   = sum(1 for i in repos_info if not i.get("error") and i.get("clean") and i.get("ahead", 0) == 0 and i.get("behind", 0) == 0)
    dirty   = sum(1 for i in repos_info if not i.get("error") and not i.get("clean"))
    behind  = sum(1 for i in repos_info if not i.get("error") and i.get("behind", 0) > 0)
    errors  = sum(1 for i in repos_info if i.get("error"))

    print(f"{'─' * width}")
    print(
        f"  {BOLD}Totals:{RESET}  "
        f"{GREEN}{clean} clean{RESET}  "
        f"{YELLOW}{dirty} dirty{RESET}  "
        f"{RED}{behind} behind remote{RESET}  "
        + (f"{RED}{errors} errors{RESET}" if errors else "")
    )
    print(f"{'─' * width}")
    print()


if __name__ == "__main__":
    print(f"{DIM}Checking repositories...{RESET}", end="\r")
    repos_info = [get_repo_info(name) for name in REPOS]
    print_summary(repos_info)
