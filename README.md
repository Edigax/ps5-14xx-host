<p align="center">
  <img src="./tile/assets/icon.svg" width="116" alt="PS5 14.xx JB Icon" />
</p>

<h1 align="center">PS5 14.xx Host</h1>
<p align="center">
  AutoStart WebKit &amp; kernel exploit host and standalone offline <b>PS5 14.xx WebKit AutoLoader</b> for <b>PS5 14.00 &ndash; 14.42</b>.<br>
  Created by <b><a href="https://github.com/Edigax">Edigax</a></b> &mdash; synced directly with upstream <b><a href="https://github.com/BreadJS/elnino">BreadJS/elnino</a></b>, <b><a href="https://github.com/eymenhuda/elnino-autoloader">eymenhuda/elnino-autoloader</a></b> &amp; <b><a href="https://github.com/Fenix46/kstuff-ng-14.xx">Fenix46/kstuff-ng-14.xx</a></b>.
</p>

> [!WARNING]
> **Testing Disclaimer (v1.0.9):** `14.xx` exploitation (`14.00 – 14.42`) is experimental and may cause **system instability, unexpected reboots, or kernel panics**. This release also includes **`kstuff-14xx-v0.1.7.elf`** (`Fenix46/kstuff-ng-14.xx v0.1.7`) as a separate downloadable payload on the Releases page.

<p align="center">
  <a href="https://edigax.github.io/ps5-14xx-host/"><img src="https://img.shields.io/badge/Live_Host-edigax.github.io%2Fps5--14xx--host-155DFC?style=flat-square" alt="Live Host" /></a>
  <img src="https://img.shields.io/badge/Firmware-14.00_--_14.42-22C55E?style=flat-square" alt="Supported Firmware" />
  <img src="https://img.shields.io/badge/Tile_ID-HOST00014-38BDF8?style=flat-square" alt="Title ID" />
  <a href="https://github.com/Edigax/ps5-14xx-host/releases/latest"><img src="https://img.shields.io/github/v/release/Edigax/ps5-14xx-host?style=flat-square&color=155DFC" alt="Latest Release" /></a>
</p>

<p align="center">
  <b>Host &amp; WebKit AutoLoader UI/UX Preview</b><br>
  <img src="./.github/media/preview.gif" width="760" alt="PS5 14.xx Host UI Preview" />
</p>

## Live Host

- **GitHub Pages (AutoStart):** <https://edigax.github.io/ps5-14xx-host/>
- **Supported Firmwares:** `14.00`, `14.10`, `14.20`, `14.22`, `14.23`, `14.40`, `14.42`

---

## Setup Instructions

### 1. Run the Host (Two Options)

#### Option A: Public DNS + Live URL (User's Guide)
1. On your PS5 (`14.00 – 14.42`), open **Settings &rarr; Network &rarr; Set Up Internet Connection**, edit your connection, set **DNS Settings** to **Manual**, and set **Primary DNS** to **`45.56.67.85`** (leave **Secondary DNS** as `0.0.0.0`).
2. Open **Settings &rarr; User's Guide** (`etawen.dev`), type **`edigax.github.io/ps5-14xx-host/`** into the URL input box, and press **Go**:

<p align="center">
  <img src="./.github/media/dns-setup.png" width="760" alt="Enter edigax.github.io/ps5-14xx-host/ in User's Guide via DNS 45.56.67.85" />
</p>

3. The host automatically detects your firmware, runs **ElNino** immediately on load, starts **`elfldr`**, and navigates to **`http://127.0.0.1:9021/?uri=...`** to launch **Payload Manager** (`pldmgr_v0.6.6.elf`).
   - *Tip: If a run fails, restart your PS5 cleanly and reload the page.*

#### Option B: Self-Hosted Local DNS (100% Offline PC Host — Windows `.exe` / Python `.py`)
1. Download **`ps5-14xx-host-v1.0.9.exe`** (Windows) or **`ps5-14xx-host-v1.0.9.py`** (macOS / Linux / Python 3) from [**Releases**](https://github.com/Edigax/ps5-14xx-host/releases/latest).
2. Run **`ps5-14xx-host-v1.0.9.exe`** as Administrator (or run `sudo python3 ps5-14xx-host-v1.0.9.py` on macOS/Linux) and note the LAN IP printed in the console.
3. On your PS5 (`14.00 – 14.42`), set **Primary DNS** to your PC's LAN IP (Secondary DNS `0.0.0.0`).
4. Open **Settings &rarr; User's Guide** — it opens **PS5 14.xx Host** directly from your PC, runs ElNino + `elfldr`, and serves **Payload Manager** locally (`port 8080`) with zero internet required.

### 2. Install PS5 14.xx WebKit AutoLoader (Offline Home Screen Tile)
Once **Payload Manager** or **`elfldr` (`port 9021`)** is running on your PS5, install the standalone Home Screen AutoLoader:

1. Download **`ps5-14xx-webkit-autoloader-v1.0.9.elf`** from [**Releases**](https://github.com/Edigax/ps5-14xx-host/releases/latest).
2. Send or launch **`ps5-14xx-webkit-autoloader-v1.0.9.elf`** via Payload Manager (USB) or `elfldr` (`port 9021`).
3. Wait for the local installer page (`http://127.0.0.1:18184/`) to cache ElNino offline (`100%`), write `/data/elnino_autoloader/autoload.elf`, and register **`PS5 14.xx JB`** (`HOST00014`) on your Home Screen.
4. **Reboot once**, disconnect from the internet, and launch **`PS5 14.xx JB`** from the Home Screen to run ElNino + `autoload.elf` (`elfldr` + `autoload.txt` on USB/`/data` or Payload Manager fallback) completely offline.

### 3. `kstuff` (`14.00 – 14.42`)
- Download **`kstuff-14xx-v0.1.7.elf`** from [**Releases**](https://github.com/Edigax/ps5-14xx-host/releases/latest) (sourced from [`Fenix46/kstuff-ng-14.xx` `v0.1.7`](https://github.com/Fenix46/kstuff-ng-14.xx/releases/tag/v0.1.7)) and load it via **Payload Manager** or `ps5_autoloader/autoload.txt`.

---

## What It Includes

| Path | Role |
| :--- | :--- |
| `index.html`, `styles.css` | AutoStart URL host using upstream [`BreadJS/elnino`](https://github.com/BreadJS/elnino) (`c8f63be` stability + batched telemetry) |
| `src/` | Clean upstream `BreadJS/elnino` FontRanges WebKit &amp; native kernel chain (`14.00 – 14.42`) |
| `elfldr.elf` | ELF loader binary executed after native bootstrap |
| `payloads/pldmgr_v0.6.6.elf` | Upstream [`itsPLK/ps5-payload-manager`](https://github.com/itsPLK/ps5-payload-manager) payload (`v0.6.6`) |
| `payloads/kstuff-14xx-v0.1.7.elf` | Upstream [`Fenix46/kstuff-ng-14.xx`](https://github.com/Fenix46/kstuff-ng-14.xx) `v0.1.7` ELF (`14.00 – 14.42`) |
| `tools/build_pc_host.py` | Bundles the root AutoStart host + DNS/HTTPS/HTTP server into standalone `.py` &amp; Windows `.exe` releases |
| `tile/` | Synced cleanly with [`eymenhuda/elnino-autoloader`](https://github.com/eymenhuda/elnino-autoloader) `v1.0.7` (`boot.fast.min.js`, parallel loader, `HOST00014`, port `18184`) |

---

## Credits

- **[BreadJS](https://github.com/BreadJS)**, **Ascend** &amp; **GK1899** &mdash; Upstream [**ElNino**](https://github.com/BreadJS/elnino) (`14.00 – 14.42`)
- **[eymenhuda](https://github.com/eymenhuda)** &mdash; Upstream [**elnino-autoloader**](https://github.com/eymenhuda/elnino-autoloader) (`v1.0.7` offline tile &amp; `boot.fast.min.js` optimizations)
- **[Fenix46](https://github.com/Fenix46)** &amp; contributors &mdash; [**`kstuff-ng-14.xx`**](https://github.com/Fenix46/kstuff-ng-14.xx) (`v0.1.7`)
- **[itsPLK](https://github.com/itsPLK)** &mdash; [`ps5-webkit-autoloader`](https://github.com/itsPLK/ps5-webkit-autoloader), [`ps5-webkit-remote-loader`](https://github.com/itsPLK/ps5-webkit-remote-loader), [`ps5-unified-autoloader`](https://github.com/itsPLK/ps5-unified-autoloader), and [`ps5-payload-manager`](https://github.com/itsPLK/ps5-payload-manager) (`v0.6.6`)
- **SSN (Jaden Miller)** &mdash; FontRanges userland arbitrary read/write
- **[john-tornblom](https://github.com/john-tornblom)** &mdash; [`elfldr`](https://github.com/ps5-payload-dev/elfldr) &amp; `ps5-payload-sdk`
- **n13ldo**, **sidharthify** &amp; **UnknownLabs community** &mdash; `14.xx` research &amp; firmware support
- **[Edigax](https://github.com/Edigax)** &mdash; `<14>` branding, `HOST00014` packaging &amp; release automation

---

## Support My Work

If this project helped you or saved you time, you can support ongoing development and hardware testing:

| 🇮🇳 India | 🌍 International |
| :---: | :---: |
| <a href="https://buymeachai.ezee.li/Edigax"><img src="https://buymeachai.ezee.li/assets/images/buymeachai-button.png" height="44" alt="Buy Me A Chai (India)" /></a> | <a href="https://buymeacoffee.com/amithedigax"><img src="https://cdn.buymeacoffee.com/buttons/v2/default-yellow.png" height="44" alt="Buy Me A Coffee (International)" /></a> |
| **[Buy Me A Chai](https://buymeachai.ezee.li/Edigax)** &mdash; For Indian users | **[Buy Me A Coffee](https://buymeacoffee.com/amithedigax)** &mdash; For International users |

---

## Disclaimer

This project is provided as-is for research and educational use only on hardware you own. The developers are not responsible for any damage, data loss, or consequences resulting from the use of this software.
