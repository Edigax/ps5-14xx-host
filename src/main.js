//#region Errors
window.onerror = function (message, source, line, column, error) {
  let msg = message;

  if (error && error.stack) {
    msg += `\n${error.stack}`;
  } else {
    msg += `\n@${source}:${line}:${column}`;
  }

  logger.error(msg);
  return true;
};

window.onunhandledrejection = function (event) {
  const err = event.reason;

  let msg = err && err.message ? err.message : String(err);

  if (err && err.stack) {
    msg += `\n${err.stack}`;
  }

  logger.error(msg);
};
//#endregion

//#region Loader
const LOAD_TIMEOUT_MS = 15000;

// Base URL for the rest of the src/ chain. Derived from where main.js itself
// was loaded from, so if index.html fell back to the GitHub Pages copy of
// main.js, its dependencies are pulled from the same origin rather than from
// the (possibly broken) host the page is served on.
const CHAIN_BASE = (function () {
  const self = document.currentScript && document.currentScript.src;
  // Strip the trailing "src/main.js" (and any query string) to get the root
  // that contains the src/ directory.
  const m = self && self.match(/^(.*\/)src\/main\.js(?:\?.*)?$/);
  return m ? m[1] : '';
})();

function load_script(src) {
  if (CHAIN_BASE && src.indexOf('://') === -1) {
    src = CHAIN_BASE + src;
  }
  return new Promise((resolve, reject) => {
    const script = document.createElement('script');
    const timer = setTimeout(() => {
      cleanup();
      reject(new Error(`Timeout loading script: ${src}`));
    }, LOAD_TIMEOUT_MS);

    function cleanup() {
      clearTimeout(timer);
      script.onload = null;
      script.onerror = null;
      script.remove();
    }

    script.src = src;
    script.onload = () => {
      cleanup();
      resolve();
    };
    script.onerror = () => {
      cleanup();
      reject(new Error(`Failed to load script: ${src}`));
    };

    document.head.appendChild(script);
  });
}
//#endregion

const AUTO_PLDMGR = /(?:\?|&)auto=pldmgr\b/.test(window.location.search);
const PLDMGR_PATH = 'payloads/pldmgr_v0.6.6.elf';
const ELFLDR_PORT = 9021;
const PLDMGR_UI_URL = 'http://127.0.0.1:8084/';

function configure_navigation_links() {
  try {
    const inTile = window.location.pathname.indexOf('/app/') === 0;
    const backHref = inTile ? '/app/index.html' : 'index.html';
    const restartBack = document.getElementById('restart-back-btn');
    if (restartBack) restartBack.href = backHref;
    if (AUTO_PLDMGR) {
      const topBack = document.querySelector('.top-actions .back-btn');
      if (topBack) topBack.href = backHref;
    }
  } catch (ignore) {}
}

function send_elf_chunked(ipAddress, port, bytes) {
  const parts = String(ipAddress).split('.');
  if (parts.length !== 4) throw new Error('Invalid IPv4: ' + ipAddress);
  const octets = parts.map((p) => Number(p));
  const CHUNK_SIZE = 0x4000;

  const mark = arena_mark();
  try {
    const sockaddr = malloc(16);
    write64(sockaddr, 0);
    write64(sockaddr + 8, 0);
    write8(sockaddr, 16);
    write8(sockaddr + 1, AF_INET);
    write16(sockaddr + 2, ((port & 0xff) << 8) | ((port >> 8) & 0xff));
    write32(sockaddr + 4, (octets[0] | (octets[1] << 8) | (octets[2] << 16) | (octets[3] << 24)) >>> 0);

    const chunkBuf = malloc(CHUNK_SIZE);
    const fd = native_syscall(SYSCALL.socket, [AF_INET, SOCK_STREAM, 0]);
    if (fd < 0n) throw new Error('socket failed: ' + to_hex(fd));

    try {
      const enable = malloc(4);
      write32(enable, 1);
      native_syscall(SYSCALL.setsockopt, [fd, SOL_SOCKET, SO_NOSIGPIPE, enable, 4]);

      const conn = native_syscall(SYSCALL.connect, [fd, sockaddr, 16]);
      if (conn < 0n) throw new Error('connect failed: ' + to_hex(conn));

      let offset = 0;
      while (offset < bytes.length) {
        const len = Math.min(CHUNK_SIZE, bytes.length - offset);
        write_buffer(chunkBuf, bytes.subarray(offset, offset + len));
        let sentChunk = 0;
        while (sentChunk < len) {
          const w = native_syscall(SYSCALL.write, [fd, chunkBuf + sentChunk, len - sentChunk]);
          if (w <= 0n) throw new Error('write failed: ' + to_hex(w));
          sentChunk += Number(w);
        }
        offset += len;
      }
    } finally {
      native_syscall(SYSCALL.close, [fd]);
    }
  } finally {
    arena_release(mark);
  }
}

async function handoff_payload_manager() {
  const el = document.getElementById('success-banner');
  try {
    const url = (CHAIN_BASE && PLDMGR_PATH.indexOf('://') === -1) ? (CHAIN_BASE + PLDMGR_PATH) : PLDMGR_PATH;
    logger.info('Fetching ' + PLDMGR_PATH + '...');
    const resp = await fetch(url);
    if (!resp.ok) throw new Error('Failed to fetch ' + PLDMGR_PATH + ' (' + resp.status + ')');
    const raw = new Uint8Array(await resp.arrayBuffer());
    if (raw.length < 0x1000 || raw[0] !== 0x7f || raw[1] !== 0x45 || raw[2] !== 0x4c || raw[3] !== 0x46) {
      throw new Error('Invalid ELF header in ' + PLDMGR_PATH);
    }

    let sent = false;
    let lastErr = null;
    for (let attempt = 0; attempt < 6; attempt++) {
      try {
        await new Promise((r) => setTimeout(r, attempt === 0 ? 450 : 350));
        send_elf_chunked('127.0.0.1', ELFLDR_PORT, raw);
        sent = true;
        break;
      } catch (e) {
        lastErr = e;
      }
    }
    if (!sent) throw lastErr || new Error('Failed to reach elfldr on port ' + ELFLDR_PORT);

    logger.info('Payload Manager sent to 127.0.0.1:' + ELFLDR_PORT + ' (' + raw.length + ' bytes).');
    for (let sec = 3; sec >= 1; sec--) {
      if (el) {
        el.innerHTML = '<strong>Jailbreak complete!</strong> Loading Payload Manager in ' + sec + '...';
        el.hidden = false;
      }
      await new Promise((r) => setTimeout(r, 1000));
    }
    window.location.replace(PLDMGR_UI_URL);
  } catch (err) {
    const reason = (err && err.message) ? err.message : String(err);
    logger.info('Payload Manager auto-launch skipped (' + reason + '); elfldr stays active on :' + ELFLDR_PORT + '.');
    if (el) {
      el.innerHTML =
        '<strong>Jailbreak complete!</strong> <code>elfldr</code> is running on port <code>' + ELFLDR_PORT +
        '</code> (Payload Manager auto-load skipped).';
      el.hidden = false;
    }
  }
}

//#region Bootstrap
async function main() {
  configure_navigation_links();
  await load_script('src/core.js');
  logger.init();

  version.init();

  if (AUTO_PLDMGR) {
    try {
      const probe = await Promise.race([
        fetch(PLDMGR_UI_URL, { mode: 'no-cors' }),
        new Promise((_, reject) => setTimeout(() => reject(new Error('timeout')), 800)),
      ]);
      if (probe) {
        logger.info('Payload Manager already active on :8084 — opening UI...');
        window.location.replace(PLDMGR_UI_URL);
        return;
      }
    } catch (ignoreNotRunning) {}
  }

  await load_script('src/firmware/supported.js');

  if (version.console !== 5) throw new Error(`Unsupported console ${version.console}`);

  // Autodetect firmware, show it under the brand, and gate on the supported list.
  const fw_supported =
    typeof SUPPORTED_FIRMWARES !== 'undefined' && SUPPORTED_FIRMWARES.indexOf(FW_VERSION) !== -1;
  show_firmware(FW_VERSION, fw_supported);

  if (!fw_supported) {
    const list =
      typeof SUPPORTED_FIRMWARES !== 'undefined' ? SUPPORTED_FIRMWARES.join(', ') : '(none)';
    logger.info(`Firmware ${FW_VERSION} is not supported by ElNino.`);
    logger.info(`Supported firmwares: ${list}.`);
    set_status('Unsupported firmware');
    return;
  }

  logger.info(`Detected PS5 firmware ${FW_VERSION} — supported.`);

  await load_script(`src/firmware/offsets/${FW_VERSION}.js`);
  if (typeof OFFSETS === 'undefined' || OFFSETS.firmware !== FW_VERSION) {
    throw new Error(`Offsets do not match firmware ${FW_VERSION}`);
  }
  if (OFFSETS.calibrated === false) {
    logger.info(`offsets: placeholder values for ${FW_VERSION}`);
  }
  await load_script(`src/firmware/calibration/${FW_VERSION}.js`);
  if (typeof GEOMETRY === 'undefined' || GEOMETRY.firmware !== FW_VERSION) {
    throw new Error(`Calibration does not match firmware ${FW_VERSION}`);
  }
  if (!GEOMETRY.calibrated) {
    logger.info(`geometry: placeholder values for ${FW_VERSION}`);
  }
  await load_script('src/firmware/impl.js');
  await load_script('src/webkit/arw.js');
  const bootScript = /(?:\?|&)(?:full|debug|slow)=1\b/.test(window.location.search)
 ? 'src/native/boot.original.js'
 : 'src/native/boot.fast.js';
 await load_script(bootScript);
  await load_script('src/native/rop.js');
  await load_script('src/native/call.js');
  await load_script('src/native/arena.js');
  await load_script('src/userland.js');
  await load_script('src/webkit/fontranges-entry.js');

  const result = await fontranges_main();

  if (!result.ok) {
    logger.error(`verdict: ${result.verdict}`);
    return;
  }

  show_success();
  logger.info(`pid = ${result.verdict}`);

  if (AUTO_PLDMGR) {
    await handoff_payload_manager();
  }
}
//#endregion

//#region Firmware UI
// Shows the autodetected firmware under the brand line and colours it by support.
function show_firmware(fw, supported) {
  try {
    const el = document.getElementById('fw-detect');
    if (!el) return;
    el.textContent = `PS5 firmware ${fw} — ${supported ? 'supported' : 'not supported'}`;
    el.classList.remove('fw-ok', 'fw-bad');
    el.classList.add(supported ? 'fw-ok' : 'fw-bad');
    el.hidden = false;
  } catch (ignore) {}
}

// Updates the console status pill (e.g. "Ready" -> "Unsupported firmware").
function set_status(text) {
  try {
    const t = document.getElementById('status-text');
    if (t) t.textContent = text;
    const dot = document.getElementById('status-dot');
    if (dot) {
      dot.classList.remove('ok', 'bad');
      if (text === 'Jailbroken') dot.classList.add('ok');
      else if (text === 'Unsupported firmware') dot.classList.add('bad');
    }
  } catch (ignore) {}
}

// Shown once when the chain succeeds: a success banner at the bottom (the green
// twin of the red restart banner) telling the user the jailbreak is done.
function show_success() {
  try {
    const el = document.getElementById('success-banner');
    if (el) {
      el.innerHTML =
        '<strong>Jailbreak complete!</strong> 14.xx chain succeeded &mdash; <code>elfldr</code> is running.';
      el.hidden = false;
    }
    set_status('Jailbroken');
  } catch (ignore) {}
}
//#endregion

main().catch((error) => logger.error((error && error.stack) || error));
