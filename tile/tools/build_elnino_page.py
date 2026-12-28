#!/usr/bin/env python3
"""Stage the ElNino autoloader page directory.

Copies the self-contained ElNino frontend (frontend/elnino) into the build
directory that tools/gen_file_registry.py embeds into the installer ELF and
lists in the AppCache manifest. The staged page contains only the files the
ElNino chain actually loads offline:

  index.html, styles.css, project-logo.png, elfldr.elf
  src/core.js, src/main.js
  src/firmware/**, src/webkit/**
  src/native/boot.fast.min.js

The readable boot.fast.js and the retired native helper modules (rop.js,
call.js, arena.js, userland.js) stay in the source tree for development but
are not staged, because the boot helpers are inlined in src/core.js.

No Wobkot/remote-loader runtime is staged: ElNino carries its own WebKit and
kernel exploit for PS5 14.00-14.42 and starts its bundled elfldr itself.
"""

import argparse
import os
import shutil
import sys

from gen_version import get_version_info

REQUIRED_FILES = (
    "index.html",
    "styles.css",
    "project-logo.png",
    "elfldr.elf",
    "src/main.js",
    "src/core.js",
    "src/native/boot.fast.min.js",
    "src/webkit/arw.js",
    "src/webkit/fontranges-entry.js",
    "src/firmware/supported.js",
    "src/firmware/impl.js",
)

# Present in source for development/debugging but never staged into the
# installer: the page loads boot.fast.min.js and the boot helpers are inlined.
UNSTAGED_FILES = (
    "src/native/boot.fast.js",
    "src/native/boot.original.js",
    "src/native/rop.js",
    "src/native/call.js",
    "src/native/arena.js",
    "src/userland.js",
)


def main():
    parser = argparse.ArgumentParser(description="Stage ElNino autoloader page directory")
    parser.add_argument("--output-dir", required=True, help="Destination directory (e.g. build/autoloader)")
    parser.add_argument("--title", default=None, help="Page title (unused, kept for Makefile compatibility)")
    parser.add_argument("--version", default=None, help="Full version string")
    parser.add_argument("--build-time", default=None, help="Build time string")
    args = parser.parse_args()

    repo_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    source_dir = os.path.join(repo_root, "frontend", "elnino")
    output_dir = os.path.abspath(args.output_dir)

    if not os.path.isdir(source_dir):
        raise SystemExit(f"ElNino page source not found: {source_dir}")

    for relative in REQUIRED_FILES:
        if not os.path.isfile(os.path.join(source_dir, relative)):
            raise SystemExit(f"ElNino page is missing required file: {relative}")

    version_info = get_version_info()
    version = args.version or version_info["full"]
    build_time = args.build_time or version_info["build_time"]

    if os.path.isdir(output_dir):
        shutil.rmtree(output_dir)
    shutil.copytree(source_dir, output_dir)

    for relative in UNSTAGED_FILES:
        stale = os.path.join(output_dir, relative)
        if os.path.isfile(stale):
            os.remove(stale)

    # The ElNino page is static (no template placeholders), but stamp the
    # build version/time into the document title so the cached app shows it.
    index_path = os.path.join(output_dir, "index.html")
    with open(index_path, "r", encoding="utf-8") as f:
        html = f.read()
    html = html.replace("</title>", f" (v{version}, built {build_time})</title>", 1)

    count = 0
    total = 0
    with open(index_path, "w", encoding="utf-8") as f:
        f.write(html)
    for root, _dirs, names in os.walk(output_dir):
        for name in names:
            full = os.path.join(root, name)
            count += 1
            total += os.path.getsize(full)

    print(f"Staged ElNino autoloader page into {output_dir}")
    print(f"  files: {count} ({total} bytes)")
    print(f"  title: ElNino Autoloader {version}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
