(function () {
  'use strict';
  var SUPPORTED = ['14.00', '14.10', '14.20', '14.22', '14.23', '14.40'];
  var status = document.getElementById('status');
  var repair = document.getElementById('repair');
  var cache = window.applicationCache;
  var installing = false;
  var failed = false;
  var downloading = false;
  var version = (document.body && document.body.getAttribute('data-version')) || '';
  var progress = document.getElementById('progress');
  var percent = document.getElementById('percent');
  var percentText = document.getElementById('percentText');
  var cacheReady = false;
  var detail = document.getElementById('detail');
  var progressBar = document.getElementById('progressBar');
  var logContainer = document.getElementById('logContainer');
  var repairOverlay = document.getElementById('cacheCorruptOverlay');
  var logPos = 0;
  var logXhr = null;
  var logsStopped = false;

  function setProgress(value) {
    progress.className = '';
    progress.setAttribute('aria-valuenow', value);
    progressBar.style.webkitTransform = 'scaleX(' + value / 100 + ')';
    progressBar.style.transform = 'scaleX(' + value / 100 + ')';
    percent.textContent = value + '%';
    if (percentText) percentText.textContent = value + '%';
  }

  function appendLog(message) {
    logContainer.hidden = false;
    logContainer.textContent += message;
    logContainer.scrollTop = logContainer.scrollHeight;
  }

  function stopLogs() {
    logsStopped = true;
    if (logXhr) logXhr.abort();
  }

  function pollLogs() {
    if (logsStopped) return;
    logXhr = new XMLHttpRequest();
    logXhr.open('GET', '/logs?pos=' + logPos, true);
    logXhr.timeout = 5000;
    logXhr.onload = function () {
      if (logsStopped) return;
      if (logXhr.status === 200) {
        if (logXhr.responseText) appendLog(logXhr.responseText);
        var nextPos = parseInt(logXhr.getResponseHeader('X-Log-Pos'), 10);
        if (!isNaN(nextPos)) logPos = nextPos;
      }
      setTimeout(pollLogs, logXhr.status === 200 ? 100 : 1000);
    };
    logXhr.onerror = logXhr.ontimeout = function () {
      if (!logsStopped) setTimeout(pollLogs, 1000);
    };
    logXhr.send();
  }

  document.getElementById('cancelRepair').onclick = function () {
    repairOverlay.hidden = true;
  };

  var match = /PlayStation 5\/(\d+)\.(\d+)/.exec(navigator.userAgent);
  var params = typeof location !== 'undefined' && location.search ? new URLSearchParams(location.search) : null;
  var fwArg = params ? params.get('fw') : null;
  var fw = '';
  if (match) {
    fw = parseInt(match[1], 10) + '.' + parseInt(match[2], 16).toString(16).padStart(2, '0');
  } else if (fwArg) {
    fw = fwArg;
  }
  var unsupported = !!fw && SUPPORTED.indexOf(fw) === -1;

  function fail(message, offerRepair) {
    failed = true;
    stopLogs();
    status.textContent = message;
    status.className = 'error';
    detail.textContent = '';
    progress.className = 'error';
    logContainer.className = 'error';
    repair.hidden = offerRepair === false;
    repairOverlay.hidden = repair.hidden;
    if (!repair.hidden) repair.focus();
  }

  function install() {
    if (failed || cacheReady || installing) return;
    cacheReady = true;
    installing = true;
    setProgress(100);
    status.textContent = 'Installing PS5 14.xx WebKit AutoLoader...';
    detail.textContent = 'Offline cache verified. Registering HOST00014 on Home Screen...';
    fetch('/app/' + version + '/__complete__')
      .then(function (response) { return response.text(); })
      .then(function (marker) {
        if (marker.trim() !== version) throw new Error('Cache incomplete. Run the installer again.');
        return fetch('/install');
      })
      .then(function (response) {
        if (!response.ok) throw new Error('Install failed. Run the installer again.');
        stopLogs();
        status.textContent = 'Installed successfully';
        status.className = 'success';
        progress.className = 'success';
        detail.textContent = 'Reboot once, then open PS5 14.xx WebKit AutoLoader from Games or Media > All Apps.';
      })
      .catch(function (error) { fail(error.message); });
  }

  repair.onclick = function () {
    if (!confirm('Clear WebKit browser data and retry the installation?')) return;
    stopLogs();
    repair.disabled = true;
    status.textContent = 'Clearing WebKit data...';
    document.getElementById('repairMessage').textContent = status.textContent;
    fetch('/clear-webkit-data').then(function (response) {
      if (!response.ok) throw new Error('Could not clear WebKit data. Run the installer again.');
      status.textContent = 'WebKit data cleared. The installer will reopen this page.';
      document.getElementById('repairMessage').textContent = status.textContent;
    }).catch(function (error) {
      status.textContent = error.message;
      document.getElementById('repairMessage').textContent = error.message;
      repair.disabled = false;
    });
  };

  if (unsupported) {
    status.textContent = 'Unsupported firmware ' + fw;
    status.className = 'error';
    detail.textContent = 'Supported: ' + SUPPORTED.join(', ') + '.';
    progress.hidden = true;
    percent.hidden = true;
    fetch('/exit').catch(function () { });
    return;
  }

  if (!cache) {
    status.textContent = 'This browser does not support offline AppCache.';
    detail.textContent = '';
    progress.hidden = true;
    return;
  }

  pollLogs();
  cache.addEventListener('downloading', function () {
    downloading = true;
    appendLog('[AppCache] Downloading PS5 14.xx Host offline files...\n');
  });
  cache.addEventListener('progress', function (event) {
    if (failed || cacheReady) return;
    if (event.total > 0) {
      var value = Math.min(99, Math.round(event.loaded * 100 / event.total));
      setProgress(value);
    } else {
      progress.removeAttribute('aria-valuenow');
      progress.className = 'indeterminate';
      progressBar.style.webkitTransform = 'scaleX(1)';
      progressBar.style.transform = 'scaleX(1)';
      percent.textContent = 'Downloading...';
      if (percentText) percentText.textContent = '...';
    }
  });
  cache.addEventListener('cached', function () { downloading = false; install(); });
  cache.addEventListener('noupdate', function () { downloading = false; install(); });
  cache.addEventListener('updateready', function () {
    if (installing || failed || cacheReady) return;
    downloading = false;
    if (cache.status === cache.UPDATEREADY) {
      try { cache.swapCache(); } catch (error) { }
    }
    install();
  });
  cache.addEventListener('error', function () {
    if (failed || cacheReady || installing) return;
    if (downloading) fail('Cache download failed. Run the installer again or clear WebKit data.');
    else fail('The offline cache could not be checked. Run the installer again.', false);
  });
  cache.addEventListener('obsolete', function () {
    if (failed || cacheReady || installing) return;
    status.textContent = 'The cached manifest was superseded. Re-run the installer to finish.';
  });
  setTimeout(function () {
    if (!cacheReady && !failed) {
      status.textContent = 'Caching is taking unusually long';
      detail.textContent = 'Keep this page open or run the installer again.';
    }
  }, 120000);
})();
