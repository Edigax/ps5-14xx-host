//#region Errors
window.onerror = function (message, source, line, column, error) {
  let msg = message;

  if (error && error.stack) {
    msg += `\n${error.stack}`;
  } else {
    msg += `\n@${source}:${line}:${column}`;
  }

  logger.error(msg);
  set_progress(100, 'An error occurred. See the log above.', 'error');
  return true;
};

window.onunhandledrejection = function (event) {
  const err = event.reason;

  let msg = err && err.message ? err.message : String(err);

  if (err && err.stack) {
    msg += `\n${err.stack}`;
  }

  logger.error(msg);
  set_progress(100, 'An error occurred. See the log above.', 'error');
};
//#endregion

//#region Loader
const LOAD_TIMEOUT_MS = 15000;

function load_script(src) {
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

    // Keep exact URL (no ?v= query string) so offline AppCache hits every module.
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

//#region UI Progress (coarse milestones only; no DOM observer during FontRanges)
let _progress = 0;

function set_progress(pct, message, state) {
  try {
    const bar = document.getElementById('progressBar');
    const label = document.getElementById('progressLabel');
    const container = document.getElementById('progressContainer');
    if (typeof pct === 'number') {
      _progress = Math.max(_progress, Math.min(100, pct));
      if (bar) bar.style.width = _progress + '%';
      if (container) container.setAttribute('aria-valuenow', String(_progress));
    }
    if (label && message) label.textContent = message;
    if (container && state) container.setAttribute('data-state', state);
  } catch (ignore) {}
}

function show_firmware(fw, supported) {
  try {
    const el = document.getElementById('hud-fw');
    if (!el) return;
    el.textContent = `FW ${fw}`;
    el.classList.remove('fw-ok', 'fw-bad');
    el.classList.add(supported ? 'fw-ok' : 'fw-bad');
  } catch (ignore) {}
}
//#endregion

//#region Bootstrap
async function main() {
  set_progress(5, 'Loading core runtime...', 'running');
  await load_script('src/core.js');
  logger.init();

  version.init();

  await load_script('src/firmware/supported.js');

  if (version.console !== 5) throw new Error(`Unsupported console ${version.console}`);

  const fw_supported =
    typeof SUPPORTED_FIRMWARES !== 'undefined' && SUPPORTED_FIRMWARES.indexOf(FW_VERSION) !== -1;
  show_firmware(FW_VERSION, fw_supported);

  if (!fw_supported) {
    const list =
      typeof SUPPORTED_FIRMWARES !== 'undefined' ? SUPPORTED_FIRMWARES.join(', ') : '(none)';
    logger.info(`Firmware ${FW_VERSION} is not supported by ElNino.`);
    logger.info(`Supported firmwares: ${list}.`);
    set_progress(100, `Unsupported firmware ${FW_VERSION}`, 'error');
    return;
  }

  logger.info(`Detected PS5 firmware ${FW_VERSION} — supported.`);
  set_progress(15, `Loading offsets & modules for PS5 ${FW_VERSION}...`, 'running');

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
  await load_script('src/native/boot.fast.js');
  await load_script('src/native/rop.js');
  await load_script('src/native/call.js');
  await load_script('src/native/arena.js');
  await load_script('src/userland.js');
  await load_script('src/webkit/fontranges-entry.js');

  set_progress(30, 'Running ElNino WebKit & kernel exploit...', 'running');
  const result = await fontranges_main();

  if (!result.ok) {
    logger.error(`verdict: ${result.verdict}`);
    set_progress(100, 'Exploit failed — restart PS5 and retry.', 'error');
    return;
  }

  logger.info(`pid = ${result.verdict}`);
  set_progress(90, 'ELF loader ready — starting autoloader...', 'running');

  // Chain is done and elfldr is up on 127.0.0.1:9021. Hand off via TOP-LEVEL
  // NAVIGATION to elfldr's ?uri endpoint using the offline payload installed
  // at /data/elnino_autoloader/autoload.elf.
  try {
    const params = new URLSearchParams(window.location.search || '');
    if (params.get('noautoload') === '1' || params.get('nopld') === '1') {
      logger.info('Autoload skipped (?noautoload=1) - console stays on this page.');
      set_progress(100, 'Jailbroken (autoload skipped).', 'done');
      return;
    }
    const delayRaw = params.get('autoloaddelay') || params.get('plddelay') || '';
    const delayMatch = /^(\d+)$/.exec(delayRaw);
    const delay = delayMatch ? Math.max(0, Math.min(60000, Number(delayMatch[1]))) : 3000;
    const defaultUrl = 'file:/data/elnino_autoloader/autoload.elf';
    const payloadUrl = params.get('autoload') || defaultUrl;
    const dest = 'http://127.0.0.1:9021/?uri=' + encodeURIComponent(payloadUrl);
    logger.info('');
    logger.info('=== Jailbreak complete — starting offline autoloader now... ===');
    logger.info(`via elfldr: ${dest}`);
    setTimeout(() => {
      set_progress(100, 'Autoload finished.', 'done');
      try { window.location.href = dest; } catch (e) {}
    }, delay);
  } catch (e) {
    logger.error(`autoload: ${(e && e.message) || e}`);
    set_progress(100, 'Autoload failed. See the log above.', 'error');
  }
}
//#endregion

main().catch((error) => {
  logger.error((error && error.stack) || error);
  set_progress(100, 'An error occurred. See the log above.', 'error');
});
