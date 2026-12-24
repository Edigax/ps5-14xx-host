<h1 align="center">PS5 14.xx Host</h1>
<p align="center">
  Offline-capable WebKit &amp; kernel exploit host for <b>PS5 14.00 &ndash; 14.23</b> &mdash; powered by <b>ElNino</b> with built-in <b>AppCache offline caching</b> and an experimental <b>Home Screen Tile Installer ELF</b>.<br>
  Created by <b><a href="https://github.com/Edigax">Edigax</a></b>.
</p>

> [!WARNING]
> **Testing Disclaimer (WIP / v1):** `14.xx` exploitation and the offline Home Screen tile installer are still early and experimental. Payloads interact directly with low-level PS5 kernel and system services and may cause **system instability, unexpected reboots, or kernel panics**.

<p align="center">
  <a href="https://edigax.github.io/ps5-14xx-host/"><img src="https://img.shields.io/badge/Live_Host-edigax.github.io%2Fps5--14xx--host-0A63E8?style=flat-square" alt="Live Host" /></a>
  <img src="https://img.shields.io/badge/Firmware-14.00_--_14.23-22C55E?style=flat-square" alt="Supported Firmware" />
  <img src="https://img.shields.io/badge/Cache-AppCache_Offline-00A4FF?style=flat-square" alt="AppCache" />
  <a href="https://github.com/Edigax/ps5-14xx-host/releases/latest"><img src="https://img.shields.io/github/v/release/Edigax/ps5-14xx-host?style=flat-square&color=3B82F6" alt="Latest Release" /></a>
</p>

<p align="center">
  <b>Host UI/UX Preview</b><br>
  <img src="./.github/media/preview.gif" width="760" alt="PS5 14.xx Host UI Preview" />
</p>

## Live Host

- **GitHub Pages:** <https://edigax.github.io/ps5-14xx-host/>
- **Supported Firmwares:** `14.00`, `14.10`, `14.20`, `14.22`, `14.23`

---

## Setup Instructions

### 1. Run the Host (User's Guide)
1. On your PS5 (`14.00 – 14.23`), open **Settings &rarr; Network &rarr; Set Up Internet Connection**, edit your connection, and point **Primary DNS** to a PS5 browser redirect DNS (such as `45.56.67.85`, or your own local PC/ESP DNS host).
2. Open **Settings &rarr; User's Guide** and open **`https://edigax.github.io/ps5-14xx-host/`**.
3. Wait until the **Cache** badge updates to **`Ready offline`** so AppCache caches the host locally.
4. Disconnect from the internet if desired, then press **Jailbreak** (`elnino.html`) to run the WebKit + kernel chain and start `elfldr` / Payload Manager.
   - *Tip: If a run fails, reboot cleanly and reload the page. Passing `?full=1` on PC enables extra blurred background layers.*

### 2. Test the Offline Home Tile ELF (Experimental)
Once your PS5 is jailbroken and **Payload Manager** (or `elfldr` on port `9021`) is up, help test the standalone Home Screen shortcut installer:

1. Download **`ps5-14xx-tile-v1.0.1.elf`** from [**Releases**](https://github.com/Edigax/ps5-14xx-host/releases/latest).
2. Send or launch **`ps5-14xx-tile-v1.0.1.elf`** via Payload Manager or `elfldr` (`port 9021`).
3. Wait for the local installer page (`http://127.0.0.1:18184`) to cache all offline host files (`100%`) and install **`PS5 14.xx Host`** (`HOST00014`) on your Home Screen.
4. **Reboot once**, disconnect internet, and look under **Media &rarr; All Apps** (or **Games**) to test launching **`PS5 14.xx Host`** completely offline without User's Guide.
5. **Please report results:** Let us know in [**Issues**](https://github.com/Edigax/ps5-14xx-host/issues) whether the offline tile installs and launches cleanly on your `14.xx` firmware (or paste any error logs). Once confirmed stable, automatic tile installation will be integrated directly into the host flow.

---

## What It Includes

| Path | Role |
| :--- | :--- |
| `index.html` | Landing page with firmware autodetection (`14.00 – 14.23`), AppCache status pill, and **Jailbreak** launcher |
| `elnino.html` | Execution screen displaying live exploit progress logs and `elfldr` status |
| `cache.appcache` | HTML5 AppCache manifest covering pages, `src/` scripts, `elfldr.elf`, and `payloads/` for offline launches |
| `src/` | Upstream `BreadJS/elnino` WebKit FontRanges + native kernel exploit runtime |
| `elfldr.elf` | ELF loader binary executed after kernel exploitation |
| `payloads/pldmgr_v0.6.6.elf` | Upstream payload manager ELF included alongside the host |
| `tile/` | Native PS5 offline Home Screen tile installer (`ps5-14xx-tile-v1.0.1.elf`) embedding the host AppCache bundle |

---

## Credits

Code references and exploit work used by this host:

- **[BreadJS](https://github.com/BreadJS)**, **Ascend** &amp; **GK1899** &mdash; Original [**ElNino**](https://github.com/BreadJS/elnino) `14.00 – 14.23` WebKit &amp; kernel exploit chain
- **SSN (Jaden Miller)** &mdash; FontRanges userland arbitrary read/write
- **[john-tornblom](https://github.com/john-tornblom)** &mdash; [`elfldr`](https://github.com/ps5-payload-dev/elfldr) &amp; `ps5-payload-sdk`
- **[itsPLK](https://github.com/itsPLK)** &mdash; [`ps5-payload-manager`](https://github.com/itsPLK/ps5-payload-manager) (`pldmgr_v0.6.6.elf`) &amp; offline tile installer architecture
- **n13ldo** &amp; **UnknownLabs community** &mdash; `14.00` fixes &amp; research
- **[Edigax](https://github.com/Edigax)** &mdash; Host UI redesign, AppCache offline integration, `14.xx` tile packaging &amp; release automation

---

## Disclaimer

This project is provided as-is for research and educational use only on hardware you own. The developers are not responsible for any damage, data loss, or consequences resulting from the use of this software.
