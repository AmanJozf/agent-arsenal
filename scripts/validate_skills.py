#!/usr/bin/env python3
"""Read-only integrity checks for agent-arsenal root metadata and suite layout."""

from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILLS_DIR = ROOT / "skills"
README_PATH = ROOT / "README.md"


def get_disk_inventory() -> tuple[list[Path], list[Path]]:
    categories = sorted(p for p in SKILLS_DIR.iterdir() if p.is_dir())
    suites = sorted(
        suite
        for category in categories
        for suite in category.iterdir()
        if suite.is_dir()
    )
    return categories, suites


def check_what_this_does(suites: list[Path]) -> list[str]:
    issues: list[str] = []
    for suite in suites:
        doc = suite / "WHAT_THIS_DOES.txt"
        rel = suite.relative_to(ROOT).as_posix()
        if not doc.is_file():
            issues.append(f"MISSING WHAT_THIS_DOES.txt: {rel}")
        elif not doc.read_text(encoding="utf-8", errors="replace").strip():
            issues.append(f"EMPTY WHAT_THIS_DOES.txt: {rel}")
    return issues


def check_readme_links(readme_text: str) -> tuple[list[str], set[str]]:
    issues: list[str] = []
    linked_suites: set[str] = set()

    # Match markdown links [text](target) and HTML src/href attributes in README.
    md_targets = re.findall(r"\[[^\]]*\]\(([^)]+)\)", readme_text)
    html_targets = re.findall(r'(?:href|src)="([^"]+)"', readme_text)

    for raw in md_targets + html_targets:
        target = raw.strip().split("#", 1)[0]
        if not target or target.startswith(("http://", "https://", "mailto:")):
            continue

        resolved = (ROOT / target).resolve()
        if not resolved.exists():
            issues.append(f"BROKEN LINK in README.md: {raw}")
            continue

        try:
            rel = resolved.relative_to(SKILLS_DIR)
            if len(rel.parts) == 2:
                linked_suites.add(rel.as_posix())
        except ValueError:
            pass

    return issues, linked_suites


def check_readme_counts(
    readme_text: str, categories: list[Path], suites: list[Path]
) -> list[str]:
    issues: list[str] = []
    expected = {
        "suites": len(suites),
        "categories": len(categories),
    }

    for label, actual in expected.items():
        match = re.search(rf"img\.shields\.io/badge/{label}-(\d+)-", readme_text)
        if not match:
            issues.append(f"MISSING BADGE in README.md: {label}")
            continue
        badge_count = int(match.group(1))
        if badge_count != actual:
            issues.append(
                f"STALE BADGE COUNT in README.md: {label} says {badge_count}, disk has {actual}"
            )

    return issues


def check_readme_coverage(suites: list[Path], linked_suites: set[str]) -> list[str]:
    issues: list[str] = []
    disk_suites = {s.relative_to(SKILLS_DIR).as_posix() for s in suites}

    for missing in sorted(disk_suites - linked_suites):
        issues.append(f"UNLISTED SUITE in README.md: skills/{missing}")

    return issues


def main() -> int:
    if not SKILLS_DIR.is_dir():
        print(f"ERROR: skills directory not found at {SKILLS_DIR}")
        return 1
    if not README_PATH.is_file():
        print(f"ERROR: README.md not found at {README_PATH}")
        return 1

    categories, suites = get_disk_inventory()
    readme_text = README_PATH.read_text(encoding="utf-8")

    issues: list[str] = []
    issues.extend(check_what_this_does(suites))
    link_issues, linked_suites = check_readme_links(readme_text)
    issues.extend(link_issues)
    issues.extend(check_readme_counts(readme_text, categories, suites))
    issues.extend(check_readme_coverage(suites, linked_suites))

    print(
        f"Checked {len(categories)} categories, {len(suites)} suites, "
        f"{len(linked_suites)} README suite links."
    )

    if issues:
        print(f"\nFound {len(issues)} issue(s):")
        for issue in issues:
            print(f"  - {issue}")
        return 1

    print("All checks passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
