#!/usr/bin/env python3
"""Print the CHANGELOG.md body for a version (e.g. 1.0.6 or v1.0.6)."""

import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CHANGELOG = os.path.join(ROOT, "CHANGELOG.md")


def main():
    if len(sys.argv) != 2:
        print("Usage: release_notes.py <version>", file=sys.stderr)
        return 2
    version = sys.argv[1].strip().lstrip("v")
    with open(CHANGELOG, encoding="utf-8") as stream:
        text = stream.read()
    pattern = re.compile(
        r"^## \[v?" + re.escape(version) + r"\][^\n]*\n(.*?)(?=^## \[|\Z)",
        re.MULTILINE | re.DOTALL,
    )
    match = pattern.search(text)
    if not match or not match.group(1).strip():
        print("Error: no CHANGELOG.md section for version " + version, file=sys.stderr)
        return 1
    sys.stdout.write(match.group(1).strip() + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
