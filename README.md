<p align="center">
  <img src="./tile/assets/icon.svg" width="116" alt="PS5 14.xx WebKit AutoLoader Icon" />
</p>

<h1 align="center">PS5 14.xx Host</h1>
<p align="center">
  Offline-capable WebKit &amp; kernel exploit host and standalone <b>PS5 14.xx WebKit AutoLoader</b> for <b>PS5 14.00 &ndash; 14.40</b> &mdash; powered by <b>ElNino</b> + <b>elfldr</b> + <b>Payload Manager</b>.<br>
  Created by <b><a href="https://github.com/Edigax">Edigax</a></b>.
</p>

> [!WARNING]
> **Testing Disclaimer (WIP / v1.0.5):** `14.xx` exploitation (`14.00 – 14.40`) and the standalone WebKit AutoLoader tile are still early and experimental. Payloads interact directly with low-level PS5 kernel and system services and may cause **system instability, unexpected reboots, or kernel panics**. (*Note: ElNino bundles `elfldr.elf` and `pldmgr_v0.6.6.elf`; `kstuff` is not bundled yet.*)

<p align="center">
  <a href="https://edigax.github.io/ps5-14xx-host/"><img src="https://img.shields.io/badge/Live_Host-edigax.github.io%2Fps5--14xx--host-0A63E8?style=flat-square" alt="Live Host" /></a>
  <img src="https://img.shields.io/badge/Firmware-14.00_--_14.40-22C55E?style=flat-square" alt="Supported Firmware" />
  <img src="https://img.shields.io/badge/Cache-AppCache_Offline-00A4FF?style=flat-square" alt="AppCache" />
  <a href="https://github.com/Edigax/ps5-14xx-host/releases/latest"><img src="https://img.shields.io/github/v/release/Edigax/ps5-14xx-host?style=flat-square&color=3B82F6" alt="Latest Release" /></a>
</p>

<p align="center">
  <b>Host UI/UX Preview</b><br>
  <img src="./.github/media/preview.gif" width="760" alt="PS5 14.xx Host UI Preview" />
</p>

## Live Host

- **GitHub Pages:** <https://edigax.github.io/ps5-14xx-host/>
- **Supported Firmwares:** `14.00`, `14.10`, `14.20`, `14.22`, `14.23`, `14.40`

---

## Setup Instructions

### 1. Run the Host (User's Guide)
1. On your PS5 (`14.00 – 14.40`), open **Settings &rarr; Network &rarr; Set Up Internet Connection**, edit your connection, and point **Primary DNS** to a PS5 browser redirect DNS (such as `45.56.67.85`, or your own local PC/ESP DNS host).
2. Open **Settings &rarr; User's Guide** and open **`https://edigax.github.io/ps5-14xx-host/`**.
3. Wait until the **Cache** badge updates to **`Ready offline`** so AppCache caches the host locally.
4. Disconnect from the internet if desired, then press **Jailbreak** to run the WebKit + kernel chain, start `elfldr`, and auto-launch **Payload Manager** (`http://127.0.0.1:8084/`).
   - *Tip: If a run fails, reboot cleanly and reload the page. Passing `?full=1` on PC enables extra blurred background layers.*

### 2. Install PS5 14.xx WebKit AutoLoader (Standalone Tile ELF)
Once your PS5 is jailbroken and **Payload Manager** (or `elfldr` on port `9021`) is up, install the standalone Home Screen WebKit AutoLoader:

1. Download **`ps5-14xx-webkit-autoloader-v1.0.5.elf`** from [**Releases**](https://github.com/Edigax/ps5-14xx-host/releases/latest).
2. Send or launch **`ps5-14xx-webkit-autoloader-v1.0.5.elf`** via Payload Manager or `elfldr` (`port 9021`).
3. Wait for the local installer page (`http://127.0.0.1:18184`) to cache ElNino offline (`100%`), stage `pldmgr_v0.6.6.elf` to `/data/ps5-14xx-autoloader/`, and register **`PS5 14.xx WebKit AutoLoader`** (`HOST00014`) on your Home Screen.
4. **Reboot once**, disconnect internet, and launch **`PS5 14.xx WebKit AutoLoader`** from **Games** or **Media &rarr; All Apps**.
5. Choose **Start ElNino + Payload Manager** — after ElNino completes and starts `elfldr`, it navigates directly to `http://127.0.0.1:9021/?uri=...` so `elfldr` spawns `pldmgr_v0.6.6.elf` cleanly outside WebKit memory. If already jailbroken, use the quick **Open Payload Manager** banner on the tile card.

---

## What It Includes

| Path | Role |
| :--- | :--- |
| `index.html` | Ultra-minimal (`~3 KB`, solid flat colors) landing page with firmware check, AppCache status, and **Jailbreak** (`elnino.html?auto=pldmgr`) |
| `elnino.html` | Lightweight execution log page (`elfldr` + Payload Manager handoff) |
| `cache.appcache` | HTML5 AppCache manifest covering pages, `src/` scripts, `elfldr.elf`, and `payloads/` for offline launches |
| `src/` | Upstream `BreadJS/elnino` WebKit FontRanges + native kernel exploit runtime |
| `elfldr.elf` | ELF loader binary executed after kernel exploitation |
| `payloads/pldmgr_v0.6.6.elf` | Upstream payload manager ELF included alongside the host |
| `tile/` | Standalone PS5 offline WebKit AutoLoader installer (`ps5-14xx-webkit-autoloader-v1.0.5.elf`) embedding ElNino + `pldmgr_v0.6.6.elf` |

---

## Credits

Code references and exploit work used by this host:

- **[BreadJS](https://github.com/BreadJS)**, **Ascend** &amp; **GK1899** &mdash; Original [**ElNino**](https://github.com/BreadJS/elnino) `14.00 – 14.40` WebKit &amp; kernel exploit chain (`sidharthify` `14.40` support)
- **SSN (Jaden Miller)** &mdash; FontRanges userland arbitrary read/write
- **[john-tornblom](https://github.com/john-tornblom)** &mdash; [`elfldr`](https://github.com/ps5-payload-dev/elfldr) &amp; `ps5-payload-sdk`
- **[itsPLK](https://github.com/itsPLK)** &mdash; [`ps5-payload-manager`](https://github.com/itsPLK/ps5-payload-manager) (`pldmgr_v0.6.6.elf`) &amp; offline tile installer architecture
- **[amrly02](https://github.com/amrly02)** &mdash; [`ps5-webkit-autoloader`](https://github.com/amrly02/ps5-webkit-autoloader) AutoLoader launcher UI/UX reference
- **n13ldo** &amp; **UnknownLabs community** &mdash; `14.00` fixes &amp; research
- **[Edigax](https://github.com/Edigax)** &mdash; Host UI redesign, AppCache offline integration, `14.xx` tile packaging &amp; release automation

---

## Disclaimer

This project is provided as-is for research and educational use only on hardware you own. The developers are not responsible for any damage, data loss, or consequences resulting from the use of this software.
