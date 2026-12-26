#!/usr/bin/env python3
"""Build standalone ps5-14xx-host-v<version>.py (DNS + HTTPS + offline HTTP) and icon.ico."""
import argparse
import base64
import datetime
import io
import json
import os
import pathlib
import re
import struct
import subprocess
import sys
import tempfile
import zipfile

REPO = pathlib.Path(__file__).resolve().parent.parent
REMOTE_TOOLS = REPO / "tile" / "third_party" / "ps5-webkit-remote-loader" / "tools"
HOST_TEMPLATE = REPO / "tile" / "third_party" / "ps5-webkit-remote-loader" / "host.py"
WKALI_H = REPO / "tile" / "include" / "wkali.h"
ICON0_PNG = REPO / "tile" / "assets" / "icon0.png"
ICON_ICO = REPO / "tile" / "assets" / "icon.ico"

CHUNK = 76
CERT_TARGET = "manuals.playstation.net"

MARKER = "# [[EMBEDDED_ZIP]]"
PLACEHOLDER = MARKER + '\nEMBEDDED_ZIP_B64 = ""'
VERSION_MARKER = "# [[VERSION_PLACEHOLDER]]"
VERSION_RE = re.compile(re.escape(VERSION_MARKER) + r'\s*\nVERSION\s*=\s*"[^"]*"')
BUILD_TIME_MARKER = "# [[BUILD_TIME_PLACEHOLDER]]"
BUILD_TIME_PLACEHOLDER = BUILD_TIME_MARKER + '\nBUILD_TIME = "dev"'
CERT_MARKER = "# [[SSL_CERT_PLACEHOLDER]]"
CERT_PLACEHOLDER = CERT_MARKER + '\nSSL_CERT_PEM = ""'
KEY_MARKER = "# [[SSL_KEY_PLACEHOLDER]]"
KEY_PLACEHOLDER = KEY_MARKER + '\nSSL_KEY_PEM = ""'


def read_default_version() -> str:
    txt = WKALI_H.read_text(encoding="utf-8")
    m = re.search(r'#define\s+WKAL_VERSION\s+"([^"]+)"', txt)
    return m.group(1) if m else "1.0.8"


def generate_server_cert():
    with tempfile.TemporaryDirectory(prefix="ps5-14xx-cert-") as tmp:
        cert = os.path.join(tmp, "cert.pem")
        key = os.path.join(tmp, "key.pem")
        conf = os.path.join(tmp, "openssl.cnf")
        with open(conf, "w", encoding="utf-8") as f:
            f.write(
                "[req]\n"
                "distinguished_name = dn\n"
                "x509_extensions = ext\n"
                "prompt = no\n"
                "[dn]\n"
                f"CN = {CERT_TARGET}\n"
                "[ext]\n"
                f"subjectAltName = DNS:{CERT_TARGET},DNS:*.playstation.net\n"
                "basicConstraints = critical, CA:FALSE\n"
            )
        proc = subprocess.run(
            [
                "openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes",
                "-days", "3650", "-sha256", "-keyout", key, "-out", cert,
                "-config", conf,
            ],
            capture_output=True,
            text=True,
        )
        if proc.returncode != 0:
            raise RuntimeError(f"openssl failed ({proc.returncode}): {proc.stderr or proc.stdout}")
        return pathlib.Path(cert).read_text(encoding="ascii"), pathlib.Path(key).read_text(encoding="ascii")


def build_ico_from_png(png_path: pathlib.Path, ico_path: pathlib.Path):
    """Wrap a 256px/512px PNG cleanly in a Vista+ ICO container (accepted by PyInstaller)."""
    png_bytes = png_path.read_bytes()
    # 0 = 256px in ICO header; Windows & PyInstaller decode embedded PNG cleanly
    header = struct.pack("<HHH", 0, 1, 1)
    entry = struct.pack("<BBBBHHII", 0, 0, 0, 0, 1, 32, len(png_bytes), 6 + 16)
    ico_path.parent.mkdir(parents=True, exist_ok=True)
    ico_path.write_bytes(header + entry + png_bytes)


def collect_root_bundle() -> tuple[bytes, list[str]]:
    """Package the root AutoStart ElNino web host and rewrite pmUrl for offline self-hosting."""
    archive = io.BytesIO()
    included = []

    files: list[pathlib.Path] = [
        REPO / "index.html",
        REPO / "styles.css",
        REPO / "project-logo.png",
        REPO / "elfldr.elf",
        REPO / "payloads" / "pldmgr_v0.6.6.elf",
    ]
    for p in sorted((REPO / "src").rglob("*")):
        if p.is_file() and not p.name.startswith("."):
            files.append(p)

    with zipfile.ZipFile(archive, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        for path in files:
            if not path.is_file():
                raise SystemExit(f"Missing required host asset: {path}")
            rel = path.relative_to(REPO).as_posix()
            data = path.read_bytes()
            if rel == "src/main.js":
                text = data.decode("utf-8")
                target_line = "const pmUrl = 'https://raw.githubusercontent.com/Edigax/ps5-14xx-host/main/payloads/pldmgr_v0.6.6.elf';"
                offline_line = (
                    "const pmUrl = (location.hostname && location.hostname !== 'edigax.github.io') "
                    "? `http://${location.hostname}:__SELFHOST_HTTP_PORT__/payloads/pldmgr_v0.6.6.elf` "
                    ": 'https://raw.githubusercontent.com/Edigax/ps5-14xx-host/main/payloads/pldmgr_v0.6.6.elf';"
                )
                if target_line not in text:
                    raise SystemExit("Expected pmUrl line not found in src/main.js")
                text = text.replace(target_line, offline_line, 1)
                data = text.encode("utf-8")
            zi = zipfile.ZipInfo(rel, date_time=(2026, 12, 25, 0, 0, 0))
            zi.compress_type = zipfile.ZIP_DEFLATED
            zf.writestr(zi, data)
            included.append(rel)

    return archive.getvalue(), included


def patch_host_source(source: str, payload_b64: str, version: str, build_time: str,
                      cert_pem: str, key_pem: str) -> str:
    # 1. Embed base64 zip archive
    chunks = "\n".join(
        f'    "{payload_b64[i : i + CHUNK]}"'
        for i in range(0, len(payload_b64), CHUNK)
    )
    if PLACEHOLDER not in source:
        raise SystemExit("Missing EMBEDDED_ZIP placeholder in host.py")
    source = source.replace(PLACEHOLDER, MARKER + "\nEMBEDDED_ZIP_B64 = (\n" + chunks + "\n)", 1)

    # 2. Brand banner & version
    source = source.replace(
        'HOST_NAME = "PS5 WEBKIT REMOTE LOADER"',
        'HOST_NAME = "PS5 14.XX HOST"',
        1,
    )
    if not VERSION_RE.search(source):
        raise SystemExit("Missing VERSION placeholder in host.py")
    source = VERSION_RE.sub(VERSION_MARKER + f'\nVERSION = "{version}"', source, count=1)
    source = source.replace(
        BUILD_TIME_PLACEHOLDER,
        BUILD_TIME_MARKER + f'\nBUILD_TIME = "{build_time}"',
        1,
    )

    # 3. Embed pre-generated TLS cert so Windows .exe runs with zero openssl dependency
    source = source.replace(CERT_PLACEHOLDER, CERT_MARKER + '\nSSL_CERT_PEM = """' + cert_pem + '"""', 1)
    source = source.replace(KEY_PLACEHOLDER, KEY_MARKER + '\nSSL_KEY_PEM = """' + key_pem + '"""', 1)

    # 4. Enable plain HTTP (default port 8080) automatically for offline elfldr -> pldmgr fetch
    source = source.replace(
        "DEFAULT_TTL = 300",
        "DEFAULT_TTL = 300\nACTIVE_HTTP_PORT = 8080",
        1,
    )
    source = source.replace(
        'p.add_argument("--http-port", type=int, default=None,\n'
        '                   help="Also serve plain HTTP on this port, e.g. 8080 for "\n'
        '                        "testing in a desktop browser.")',
        'p.add_argument("--http-port", type=int, default=8080,\n'
        '                   help="Serve plain HTTP for local payload handoff (default: 8080, 0 to disable).")',
        1,
    )
    source = source.replace(
        "if args.no_dns and args.no_https and args.http_port is None:",
        "if args.no_dns and args.no_https and not args.http_port:",
        1,
    )
    source = source.replace(
        "if args.http_port is not None:",
        "if args.http_port:",
        1,
    )
    source = source.replace(
        'threading.Thread(target=httpd.serve_forever, daemon=True).start()\n'
        '            good(f"HTTP on TCP {args.http_port} (plain, for desktop testing)")',
        'global ACTIVE_HTTP_PORT\n'
        '            ACTIVE_HTTP_PORT = args.http_port\n'
        '            threading.Thread(target=httpd.serve_forever, daemon=True).start()\n'
        '            good(f"HTTP on TCP {args.http_port} (plain, for offline Payload Manager)")',
        1,
    )
    source = source.replace(
        'data = data.replace(b"[[BUILD_TIME_PLACEHOLDER]]", BUILD_TIME.encode("utf-8"))',
        'data = data.replace(b"[[BUILD_TIME_PLACEHOLDER]]", BUILD_TIME.encode("utf-8"))\n'
        '        if data and b"__SELFHOST_HTTP_PORT__" in data:\n'
        '            data = data.replace(b"__SELFHOST_HTTP_PORT__", str(ACTIVE_HTTP_PORT).encode("utf-8"))',
        1,
    )
    # 5. Pause before closing when launched via Windows .exe double-click
    source = source.replace(
        'if __name__ == "__main__":\n    sys.exit(main())',
        'if __name__ == "__main__":\n'
        '    rc = main()\n'
        '    if os.name == "nt" and getattr(sys, "frozen", False):\n'
        '        try:\n'
        '            input("\\nPress Enter to close...")\n'
        '        except EOFError:\n'
        '            pass\n'
        '    sys.exit(rc)',
        1,
    )

    return source


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Build standalone PS5 14.xx PC DNS+HTTPS host.")
    parser.add_argument("--version", default=read_default_version(), help="Release version string.")
    parser.add_argument("--output", default=None, help="Output .py path.")
    args = parser.parse_args(argv)

    version = args.version
    output_path = pathlib.Path(args.output) if args.output else (REPO / f"ps5-14xx-host-v{version}.py")
    build_time = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")

    zip_data, files = collect_root_bundle()
    payload_b64 = base64.b64encode(zip_data).decode("ascii")
    cert_pem, key_pem = generate_server_cert()
    source = HOST_TEMPLATE.read_text(encoding="utf-8")
    built = patch_host_source(source, payload_b64, version, build_time, cert_pem, key_pem)

    compile(built, str(output_path), "exec")
    output_path.write_text(built, encoding="utf-8")
    os.chmod(output_path, 0o755)
    build_ico_from_png(ICON0_PNG, ICON_ICO)

    print(f"Built {output_path.name} ({output_path.stat().st_size} bytes)")
    print(f"  Embedded {len(files)} root host files (zip: {len(zip_data)} bytes)")
    print(f"Built {ICON_ICO.relative_to(REPO)} ({ICON_ICO.stat().st_size} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
