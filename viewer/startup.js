// The diagnostic screen is ordinary HTML. No model code is required to show it.
(() => {
  const el = id => document.getElementById(id);
  const debug = new URLSearchParams(location.search).get('debug') === '1';
  const panel = el('startup'), list = el('events'), app = el('app');
  const key = 'tanfield-pending-start';
  let started, tick, stageAt, stage, failed = false, ready = false;
  let graphics = 'Graphics pending';
  const elapsed = () => ((performance.now() - started) / 1000).toFixed(2) + 's';
  const environment = () => {
    el('environment').textContent = [innerWidth + ' × ' + innerHeight,
      'DPR ' + devicePixelRatio, graphics].join(' · ');
  };
  function append(message) {
    const row = document.createElement('li'), stamp = document.createElement('time');
    stamp.textContent = started === undefined ? 'Setup' : elapsed();
    row.append(stamp, document.createTextNode(message));
    list.append(row);
    list.scrollTop = list.scrollHeight;
  }
  function checkpoint(message) {
    try {
      if (message) localStorage.setItem(key, JSON.stringify({message, time:Date.now()}));
      else localStorage.removeItem(key);
    } catch {} // Private browsing can restrict storage.
  }
  try {
    const prev = JSON.parse(localStorage.getItem(key));
    if (prev && Date.now() - prev.time < 3600000 && typeof prev.message === 'string') {
      el('previous').textContent = 'Last unfinished attempt · ' + prev.message.slice(0,100);
      el('previous').hidden = false;
    }
  } catch {}
  function updateClock() {
    el('clock').textContent = elapsed();
    if (performance.now() - stageAt > 8000) {
      el('note').textContent = 'Still waiting at this step. Take a screenshot before retrying.';
      el('retry').hidden = false;
    }
  }
  // Give the browser a chance to paint each checkpoint before synchronous work.
  function step(message) {
    if (failed) throw new Error('Start-up stopped');
    stage = message;
    stageAt = performance.now();
    el('phase').textContent = message;
    el('note').textContent = 'If this stops, take a screenshot of this panel.';
    el('retry').hidden = true;
    append(message);
    checkpoint(message);
    updateClock();
    return new Promise(resolve => {
      const timer = setTimeout(resolve, 120);
      requestAnimationFrame(() => { clearTimeout(timer); setTimeout(resolve, 0); });
    });
  }
  function fail(reason) {
    if (failed) return;
    failed = true;
    clearInterval(tick);
    const detail = String(reason?.message || reason || 'Unknown error')
      .replace(/https?:\/\/[^\s)]+/gi, url => url.split(/[?#]/)[0].split('/').pop() || 'site')
      .slice(0,190);
    el('phase').textContent = 'Start-up interrupted';
    el('problem').textContent = (stage || 'Page setup') + '\n' + detail;
    el('problem').hidden = false;
    el('note').textContent = 'Take a screenshot of this panel before retrying.';
    el('retry').hidden = false;
    el('continue').hidden = el('begin').hidden = true;
    app.inert = true;
    panel.hidden = false;
    list.scrollTop = list.scrollHeight;
  }
  function dismiss() {
    app.inert = false;
    panel.hidden = true;
  }
  function finish() {
    if (failed) return;
    ready = true;
    clearInterval(tick);
    checkpoint(null);
    updateClock();
    append('First frame rendered');
    el('phase').textContent = 'Explorer ready';
    el('note').textContent = 'Take a screenshot to share the timings, or open the model.';
    el('retry').hidden = true;
    el('continue').hidden = false;
    if (!debug) dismiss();
  }
  window.tanfieldBoot = {
    step, fail, finish, log:append, get failed(){ return failed; },
    graphics(name) { graphics = name; environment(); append(name); }
  };
  addEventListener('error', event => {
    if (!ready && event.message) {
      const file = (event.filename || '').split(/[?#]/)[0].split('/').pop();
      fail(event.message + (file ? ' (' + file + ':' + event.lineno + ')' : ''));
    }
  });
  addEventListener('unhandledrejection', event => { if (!ready) fail(event.reason); });
  async function start() {
    el('begin').hidden = true;
    started = performance.now();
    tick = setInterval(updateClock, 250);
    try {
      await step('Loading the interface');
      const css = document.createElement('link');
      css.rel = 'stylesheet';
      css.href = 'style.css';
      await new Promise((resolve, reject) => {
        css.onload = resolve;
        css.onerror = () => reject(new Error('Could not load style.css'));
        document.head.append(css);
      });
      app.hidden = false;
      await step('Loading Three.js');
      await import('./three.module.js');
      await step('Loading the explorer');
      await import('./app.js?panorama=1');
    } catch (error) { fail(error); }
  }
  el('retry').onclick = () => location.reload();
  el('continue').onclick = dismiss;
  environment();
  append('Start-up script ready');
  if (debug) {
    el('phase').textContent = 'Ready to test';
    el('note').textContent = 'Tap Start 3D. The log will stay on screen so you can take a screenshot.';
    el('begin').hidden = false;
    el('begin').onclick = start;
  } else start();
})();
