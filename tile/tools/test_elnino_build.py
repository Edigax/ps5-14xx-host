#!/usr/bin/env python3
"""Local checks for the ElNino page staging, firmware data and embedded payload.

No PS5, SDK or network access is required.
"""

import os
import re
import shutil
import subprocess
import sys
import tempfile
import zlib

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

SUPPORTED_FIRMWARES = ["14.00", "14.10", "14.20", "14.22", "14.23", "14.40", "14.42"]


def require(condition, message):
    if not condition:
        raise AssertionError(message)


def read(relative):
    with open(os.path.join(ROOT, relative), encoding="utf-8") as stream:
        return stream.read()


def check_supported_list():
    source = read("frontend/elnino/src/firmware/supported.js")
    match = re.search(r"const\s+SUPPORTED_FIRMWARES\s*=\s*\[([^\]]*)\]", source)
    require(match is not None, "supported.js does not define SUPPORTED_FIRMWARES")
    firmwares = re.findall(r"'([0-9]+\.[0-9]+)'", match.group(1))
    require(firmwares == SUPPORTED_FIRMWARES,
            "supported.js list changed: " + repr(firmwares))

    for directory, symbol in (("offsets", "OFFSETS"), ("calibration", "GEOMETRY")):
        base = os.path.join(ROOT, "frontend", "elnino", "src", "firmware", directory)
        names = sorted(name[:-3] for name in os.listdir(base) if name.endswith(".js"))
        require(names == SUPPORTED_FIRMWARES,
                directory + " files do not match SUPPORTED_FIRMWARES: " + repr(names))
        for firmware in firmwares:
            text = read("frontend/elnino/src/firmware/%s/%s.js" % (directory, firmware))
            require(("firmware: '%s'" % firmware) in text,
                    "%s/%s.js does not declare firmware '%s'" % (directory, firmware, firmware))
            require(("const %s = {" % symbol) in text,
                    "%s/%s.js does not define %s" % (directory, firmware, symbol))

    server = read("src/http_server.c")
    match = re.search(r"fw\s*>=\s*([0-9.]+)f\s*&&\s*fw\s*<=\s*([0-9.]+)f", server)
    require(match is not None, "http_server.c firmware range not found")
    low, high = float(match.group(1)), float(match.group(2))
    require((low, high) == (float(firmwares[0]), float(firmwares[-1])),
            "http_server.c firmware range %s-%s does not match supported list %s-%s"
            % (match.group(1), match.group(2), firmwares[0], firmwares[-1]))


def check_page_staging():
    with tempfile.TemporaryDirectory() as temporary:
        output = os.path.join(temporary, "autoloader")
        subprocess.run([
            sys.executable,
            os.path.join(ROOT, "tools", "build_elnino_page.py"),
            "--output-dir", output,
            "--version", "test-1.0.6",
            "--build-time", "2026-01-01 00:00:00 UTC",
        ], cwd=ROOT, check=True)

        def present(relative):
            return os.path.isfile(os.path.join(output, relative))

        for relative in (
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
        ):
            require(present(relative), "staged page is missing " + relative)

        for firmware in SUPPORTED_FIRMWARES:
            for subdir in ("offsets", "calibration"):
                relative = "src/firmware/%s/%s.js" % (subdir, firmware)
                require(present(relative), "staged page is missing " + relative)

        for retired in (
            "vendor/wobkot",
            "payloads/relapse.js",
            "payloads/autoloader.js",
            "payloads/autoload.js",
            "src/firmware.js",
            "src/rop.js",
            "src/webkit.js",
            "src/native/boot.original.js",
            "src/native/boot.js",
            "src/native/boot.fast.js",
            "src/native/rop.js",
            "src/native/call.js",
            "src/native/arena.js",
            "src/userland.js",
        ):
            require(not os.path.exists(os.path.join(output, retired)),
                    "legacy Wobkot file was staged: " + retired)

        with open(os.path.join(output, "elfldr.elf"), "rb") as stream:
            require(stream.read(4) == b"\x7fELF", "staged elfldr.elf is not an ELF")

        with open(os.path.join(output, "index.html"), encoding="utf-8") as stream:
            index_html = stream.read()
        require("(vtest-1.0.6, built 2026-01-01 00:00:00 UTC)" in index_html,
                "index.html title was not stamped with version and build time")
        require("script.src = 'src/main.js'" in index_html,
                "index.html must load src/main.js through a fixed relative URL")
        require("raw.githubusercontent.com" not in index_html
                and "breadjs.github.io" not in index_html,
                "index.html must not reference remote fallbacks")

        with open(os.path.join(output, "src", "main.js"), encoding="utf-8") as stream:
            main_js = stream.read()
        for expected in (
            "file:/data/elnino_autoloader/autoload.elf",
            "'http://127.0.0.1:9021/?uri=' + encodeURIComponent(payloadUrl)",
            "params.get('noautoload')",
            "params.get('nopld')",
            "params.get('autoloaddelay') || params.get('plddelay')",
            "Math.max(0, Math.min(60000, Number(delayMatch[1]))) : 500",
            "params.get('autoload') || defaultUrl",
            "window.location.href = dest",
            "'src/native/boot.fast.min.js'",
            "params.get('readypoll')",
            "waitForElfldr(5000)",
        ):
            require(expected in main_js, "main.js handoff is missing: " + expected)
        require("load_script('src/native/rop.js')" not in main_js and
                "load_script('src/userland.js')" not in main_js,
                "main.js must not load retired native helper modules")


def check_embedded_payload():
    with tempfile.TemporaryDirectory() as temporary:
        os.makedirs(os.path.join(temporary, "tools"))
        os.makedirs(os.path.join(temporary, "payloads"))
        os.makedirs(os.path.join(temporary, "include"))
        shutil.copy(os.path.join(ROOT, "tools", "gen_embedded_autoload.py"),
                    os.path.join(temporary, "tools"))
        payload = os.path.join(ROOT, "payloads", "autoload.elf")
        shutil.copy(payload, os.path.join(temporary, "payloads"))
        subprocess.run([
            sys.executable,
            os.path.join(temporary, "tools", "gen_embedded_autoload.py"),
        ], cwd=temporary, check=True)

        with open(payload, "rb") as stream:
            original = stream.read()
        with open(os.path.join(temporary, "include", "embedded_autoload.h"), encoding="utf-8") as stream:
            header = stream.read()
        with open(os.path.join(temporary, "include", "embedded_autoload.c"), encoding="utf-8") as stream:
            source = stream.read()

        for name in ("embedded_autoload_data", "embedded_autoload_size",
                     "embedded_autoload_orig_size", "embedded_autoload_compressed"):
            require("extern const" in header and name in header,
                    "embedded header is missing " + name)

        def integer(name):
            match = re.search(r"const\s+(?:unsigned\s+)?int\s+%s\s*=\s*(\d+)U?;" % name, source)
            require(match is not None, "embedded source is missing " + name)
            return int(match.group(1))

        match = re.search(r"embedded_autoload_data\[\]\s*=\s*\{([^}]*)\}", source)
        require(match is not None, "embedded byte array not found")
        packed = bytes(int(value, 16) for value in re.findall(r"0x([0-9a-fA-F]{2})", match.group(1)))

        require(integer("embedded_autoload_orig_size") == len(original),
                "embedded_autoload_orig_size does not match payloads/autoload.elf")
        require(integer("embedded_autoload_size") == len(packed),
                "embedded_autoload_size does not match the packed byte array")
        compressed = integer("embedded_autoload_compressed")
        if compressed:
            require(zlib.decompress(packed, -15) == original,
                    "raw-DEFLATE embedded payload does not inflate to the original ELF")
        else:
            require(packed == original, "stored embedded payload does not match the original ELF")


def check_release_notes():
    wkali = read("include/wkali.h")
    match = re.search(r'#define\s+WKAL_VERSION\s+"([^"]+)"', wkali)
    require(match is not None, "include/wkali.h does not define WKAL_VERSION")
    version = match.group(1)
    script = os.path.join(ROOT, "tools", "release_notes.py")
    result = subprocess.run([sys.executable, script, version],
                            cwd=ROOT, capture_output=True, text=True)
    require(result.returncode == 0,
            "release_notes.py failed for WKAL_VERSION %s: %s" % (version, result.stderr.strip()))
    notes = result.stdout.strip()
    require(len(notes) > 20, "release notes for %s are unexpectedly short" % version)
    require(not notes.startswith("## ["), "release_notes.py must strip the section heading")
    missing = subprocess.run([sys.executable, script, "0.0.0-does-not-exist"],
                             cwd=ROOT, capture_output=True, text=True)
    require(missing.returncode != 0, "release_notes.py must fail for a missing version")


def main():
    check_supported_list()
    check_page_staging()
    check_embedded_payload()
    check_release_notes()
    print("ElNino build checks passed: page staging, firmware data, handoff, embedded payload and release notes.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
