#!/usr/bin/env python3
"""Publish an approved romance book from drafts/<slug>/ to books/<slug>/ for BookBird sync.

Usage:
    python3 scripts/publish_to_bookbird.py <slug> [--push]
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path


def run(cmd: list[str], cwd: Path) -> None:
    res = subprocess.run(cmd, cwd=cwd, text=True, capture_output=True)
    if res.returncode != 0:
        print(res.stdout)
        print(res.stderr, file=sys.stderr)
        raise SystemExit(res.returncode)
    if res.stdout.strip():
        print(res.stdout.strip())


def main() -> int:
    parser = argparse.ArgumentParser(description="Publish finished book to books/<slug>/ for BookBird.")
    parser.add_argument("slug", help="Book folder slug under drafts/")
    parser.add_argument("--push", action="store_true", help="Commit and push to GitHub")
    args = parser.parse_args()

    repo_root = Path(__file__).resolve().parent.parent
    draft_dir = repo_root / "drafts" / args.slug
    if not draft_dir.exists():
        print(f"Error: {draft_dir} not found", file=sys.stderr)
        return 1

    lint_report_path = draft_dir / "qa" / "lint_report.json"
    if not lint_report_path.exists():
        print("Error: qa/lint_report.json missing. Run prose_linter.py first.", file=sys.stderr)
        return 1
    lint_data = json.loads(lint_report_path.read_text(encoding="utf-8"))
    if not lint_data.get("passed"):
        print("Error: prose linter has unresolved critical flags.", file=sys.stderr)
        return 1

    pub_dir = repo_root / "books" / args.slug
    pub_chapters = pub_dir / "chapters"
    if pub_dir.exists():
        shutil.rmtree(pub_dir)
    pub_chapters.mkdir(parents=True, exist_ok=True)

    # Copy README.md and all chapter files
    shutil.copy2(draft_dir / "README.md", pub_dir / "README.md")
    chapters = sorted((draft_dir / "chapters").glob("ch_*.md"))
    for ch in chapters:
        shutil.copy2(ch, pub_chapters / ch.name)

    title_line = (pub_dir / "README.md").read_text(encoding="utf-8").splitlines()[0].lstrip("# ").strip()
    print(f"Published '{title_line}' ({len(chapters)} chapters) to books/{args.slug}/")

    if args.push:
        run(["git", "add", f"books/{args.slug}", "scripts"], cwd=repo_root)
        status = subprocess.run(["git", "status", "--porcelain"], cwd=repo_root, text=True, capture_output=True)
        if status.stdout.strip():
            run(["git", "commit", "-m", f"Publish {title_line} ({args.slug}) for BookBird sync"], cwd=repo_root)
        run(["git", "push", "origin", "HEAD"], cwd=repo_root)
        print(f"Pushed books/{args.slug}/ to GitHub.")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
