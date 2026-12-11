/* Shared by index.html and zh/index.html. Page text lives in the HTML; this file only wires it up.
   The "try it" chart is drawn by the skill's own renderer: we fetch the page's example (body[data-src]),
   run its CHARTS_JS block and read its DOC, so the numbers here are always the example's numbers. */
(function () {
  var body = document.body, cfg = body.dataset;
  var reduce = window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches;
  var $ = function (s, el) { return (el || document).querySelector(s); };
  var $$ = function (s, el) { return Array.prototype.slice.call((el || document).querySelectorAll(s)); };

  // ---- language: remember the visitor's choice so the English page doesn't send them back ----
  $$('a[hreflang]').forEach(function (a) {
    a.addEventListener('click', function () { try { localStorage.setItem('site-lang', a.getAttribute('hreflang')); } catch (e) {} });
  });

  // ---- copy buttons ----
  $$('[data-copy]').forEach(function (b) {
    b.addEventListener('click', function () {
      var text = document.getElementById(b.dataset.copy).textContent, label = b.textContent;
      if (!navigator.clipboard) return;
      navigator.clipboard.writeText(text).then(function () {
        b.textContent = cfg.copied; setTimeout(function () { b.textContent = label; }, 1600);
      }, function () {});
    });
  });

  // ---- tabs (outputs and install): arrow keys move between tabs ----
  $$('[role="tablist"]').forEach(function (list) {
    var tabs = $$('[role="tab"]', list);
    function pick(t, focus) {
      tabs.forEach(function (x) {
        var on = x === t;
        x.setAttribute('aria-selected', on ? 'true' : 'false');
        x.tabIndex = on ? 0 : -1;
        document.getElementById(x.getAttribute('aria-controls')).hidden = !on;
      });
      if (focus) t.focus();
      window.dispatchEvent(new Event('tabshown'));   // previews in the newly shown panel need sizing
    }
    tabs.forEach(function (t, i) {
      t.addEventListener('click', function () { pick(t); });
      t.addEventListener('keydown', function (e) {
        var d = e.key === 'ArrowRight' || e.key === 'ArrowDown' ? 1 : e.key === 'ArrowLeft' || e.key === 'ArrowUp' ? -1 : 0;
        if (d) { e.preventDefault(); pick(tabs[(i + d + tabs.length) % tabs.length], true); }
      });
    });
  });

  // ---- try it ----
  var chips = $$('.chips button'), typed = $('#typed'), log = $('#log'), page = $('#page'), cv = $('#chart');
  if (!chips.length) return;
  var Charts = null, sections = {}, byKind = {}, theme = 'latte', cur = 0, run = 0, started = false;
  // a question's chart: the n-th chart of its kind in the report (data-n, from 0)
  function chartFor(chip) { return (byKind[chip.dataset.kind] || [])[+(chip.dataset.n || 0)]; }
  var themeBtns = $$('.themes button');
  var dpr = Math.min(window.devicePixelRatio || 1, 2);

  // ---- live previews: the real example pages, scaled down in iframes ----
  var frames = $$('.frame[data-frame]');
  function fitFrame(f) {
    var ifr = f.querySelector('iframe'), cw = f.clientWidth, ch = f.clientHeight;
    if (!ifr || !cw) return;
    // on a narrow screen the report shows its own phone layout instead of a shrunken desktop one
    var w = f.classList.contains('tall') && cw < 900 ? cw : +f.dataset.w, s = cw / w;
    ifr.style.width = w + 'px';
    ifr.style.height = (f.dataset.h ? +f.dataset.h : Math.ceil(ch / s)) + 'px';
    ifr.style.transform = 'scale(' + s + ')';
  }
  function openFrame(f) {
    if (f.querySelector('iframe')) return;
    var ifr = document.createElement('iframe'), inert = 'inert' in f.dataset;
    ifr.src = f.dataset.frame;
    ifr.title = f.dataset.title || '';
    if (inert) { ifr.tabIndex = -1; ifr.setAttribute('aria-hidden', 'true'); }
    ifr.addEventListener('load', function () {
      try {   // same origin: hide the page's scrollbars (it still scrolls), and the slide hint in decorative copies
        var st = ifr.contentDocument.createElement('style');
        st.textContent = 'html{scrollbar-width:none}html::-webkit-scrollbar,body::-webkit-scrollbar{display:none}' + (inert ? '.hint,.progress{display:none}' : '');
        ifr.contentDocument.head.appendChild(st);
      } catch (e) {}
    });
    f.appendChild(ifr);
    fitFrame(f);
  }
  if ('IntersectionObserver' in window) {
    var fio = new IntersectionObserver(function (es) {
      es.forEach(function (e) { if (e.isIntersecting) { fio.unobserve(e.target); openFrame(e.target); } });
    }, { rootMargin: '300px' });
    frames.forEach(function (f) { fio.observe(f); });
  } else frames.forEach(openFrame);

  // ---- live previews: the dashboard and the chart catalogue, drawn from the demo example's DOC ----
  var demo = null, one = $('#one-chart'), kindBtns = $$('.kinds button'), pickI = 1;
  function drawDash() {
    if (!demo) return;
    var dash = demo.charts[0];
    $$('canvas[data-dash]').forEach(function (c) {
      var w = c.parentNode.clientWidth;
      if (!w) return;
      var long = c.dataset.dash === 'long', W = long ? 1080 : Math.round(w * dpr);
      c.width = W; c.height = long ? Charts.dashboardHeight(dash, 1080) : Math.round(W * 9 / 16);
      Charts.dashboard(c.getContext('2d'), dash, { title: dash.title, subtitle: dash.subtitle, theme: theme, lang: dash.lang || cfg.lang });
    });
  }
  function drawOne() {
    if (!demo || !one || !one.parentNode.clientWidth) return;
    var c = demo.charts[pickI], w = one.parentNode.clientWidth, W = Math.round(w * dpr);
    var tall = w < 640 && !window.matchMedia('(min-width: 1021px)').matches;   // wide screens keep 16:9 so the chart fits the screen
    one.width = W; one.height = Math.round(W * (tall ? 4 / 3 : 9 / 16));   // the skill's own 3:4 and 16:9 sizes
    Charts[c.kind](one.getContext('2d'), c, { title: c.title, subtitle: c.subtitle, theme: theme, lang: c.lang || cfg.lang });
    one.setAttribute('aria-label', c.title + (c.subtitle ? '. ' + c.subtitle : ''));
  }
  kindBtns.forEach(function (b) {
    b.addEventListener('click', function () {
      pickI = +b.dataset.i;
      kindBtns.forEach(function (x) { x.setAttribute('aria-pressed', x === b ? 'true' : 'false'); });
      drawOne();
    });
  });
  window.addEventListener('tabshown', function () { frames.forEach(fitFrame); drawDash(); drawOne(); });

  function line(cls, html) { var p = document.createElement('p'); if (cls) p.className = cls; p.innerHTML = html; log.appendChild(p); }

  function totalsLine() {
    var kpi = sections.kpi, t = kpi.rows[0].a;
    var sums = chips.filter(function (c) { return /column|bar|donut/.test(c.dataset.kind); })
      .map(function (c) { return chartFor(c).rows.reduce(function (s, r) { return s + r.a; }, 0); });
    var ok = sums.every(function (s) { return Math.abs(s - t) < 0.15; });
    return ok ? '<span class="ok">✓</span> ' + cfg.check.replace('{v}', t.toFixed(1))
              : '<span style="color:#E58E8E">✕</span> ' + cfg.mismatch;
  }

  // type the question, then the agent's log, then draw. A new click cancels the run in progress.
  function ask(i) {
    cur = i;
    var me = ++run, q = chips[i].textContent, b = chips[i];
    chips.forEach(function (c, j) { c.setAttribute('aria-pressed', j === i ? 'true' : 'false'); });
    log.innerHTML = '';
    var steps = [
      function () { line('', cfg.read); },
      function () { if (Charts) line('', totalsLine()); },
      function () { line('pick', '→ ' + b.dataset.pick); draw(); },
      function () { line('file', cfg.wrote); }
    ];
    if (reduce) { typed.textContent = q; steps.forEach(function (f) { f(); }); return; }
    typed.textContent = '';
    var n = 0;
    (function type() {
      if (me !== run) return;
      if (n <= q.length) { typed.textContent = q.slice(0, n++); return setTimeout(type, 26); }
      var k = 0;
      (function next() {
        if (me !== run || k >= steps.length) return;
        steps[k++](); setTimeout(next, 280);
      })();
    })();
  }

  function draw() {
    if (!Charts) return;
    var s = chartFor(chips[cur]), P = Charts.palette({ theme: theme, lang: cfg.lang });
    page.style.background = P.card; page.style.color = P.ink;
    page.classList.toggle('dark', theme === 'navy');
    $('#page-title').textContent = s.title;
    $('#page-sub').textContent = s.subtitle || '';
    var bodyEl = cv.parentNode, cs = getComputedStyle(bodyEl);
    var w = bodyEl.clientWidth - parseFloat(cs.paddingLeft) - parseFloat(cs.paddingRight), dpr = Math.min(window.devicePixelRatio || 1, 2);
    var ratio = s.kind === 'kpi' ? 0.62 : s.kind === 'donut' ? 0.56 : w < 460 ? 0.8 : 0.62;
    // on a wide screen the page has a fixed height: the chart takes what is left under its title, not more
    var left = bodyEl.clientHeight - parseFloat(cs.paddingTop) - parseFloat(cs.paddingBottom) - $('#page-title').offsetHeight - $('#page-sub').offsetHeight - 16;
    var h = window.matchMedia('(min-width: 1021px)').matches && left > 160 ? Math.min(w * ratio, left) : w * ratio;
    cv.width = Math.round(w * dpr); cv.height = Math.round(h * dpr);
    // the charts are designed on a 1200px-wide canvas: scale the type back up when drawn this narrow
    var d = s.kind === 'kpi' ? Object.assign({}, s, { cols: 2 }) : s;
    Charts[s.kind](cv.getContext('2d'), d, { bare: true, theme: theme, lang: cfg.lang, fontScale: Math.max(1, Math.min(1.8, 560 / w)) });
    cv.setAttribute('aria-label', s.title + '. ' + (s.points || []).join('. '));
  }

  chips.forEach(function (c, i) { c.addEventListener('click', function () { ask(i); }); });
  themeBtns.forEach(function (b) {
    b.addEventListener('click', function () {
      theme = b.dataset.theme;
      themeBtns.forEach(function (x) { x.setAttribute('aria-pressed', x === b ? 'true' : 'false'); });
      draw(); drawDash(); drawOne(); drawStory();   // the previews follow the theme picked here
    });
  });
  var rz; window.addEventListener('resize', function () {
    clearTimeout(rz);
    rz = setTimeout(function () { draw(); frames.forEach(fitFrame); drawDash(); drawOne(); drawStory(); }, 150);
  });

  function start() { if (started) return; started = true; ask(0); }

  // ---- the scroll story: a workbench pinned while the track scrolls past; the scroll position picks the step ----
  var strack = $('#strack'), pin = $('.pin'), bench = $('#bench'), rail = $$('.rail li'), lines = $$('.lines p'), stepNow = 0;
  var SCENE = { sheet: [1, 2, 3], paper: [4, 5], out: [6] };
  function setStep(n) {
    var back = n < stepNow;
    bench.setAttribute('data-step', n);
    rail.forEach(function (li, i) { li.classList.toggle('on', i + 1 === n); li.classList.toggle('done', i + 1 < n); });
    Object.keys(SCENE).forEach(function (k) { $('.sc.' + k, bench).classList.toggle('on', SCENE[k].indexOf(n) >= 0); });
    // the log keeps what it wrote; this step's lines come in one after another
    var k = 0;
    lines.forEach(function (p) {
      var s = +p.dataset.s, on = s <= n;
      p.style.transitionDelay = on && s === n && !back && !reduce ? (0.15 + 0.32 * k++) + 's' : '0s';
      p.classList.toggle('on', on); p.classList.toggle('past', s < n);
    });
    if (n === 2 && !back) typeQ();
    if (n === 3) countAll($$('.ck b[data-to]', bench));
    if (n === 5) countAll($$('.p-k b[data-to]', bench));
    if (n === 6) { frames.forEach(function (f) { openFrame(f); fitFrame(f); }); drawDash(); }
    if (n >= 4 && !drawn) drawStory();
    stepNow = n;
  }
  function onScroll() {
    var r = strack.getBoundingClientRect(), top = parseFloat(getComputedStyle(pin).top) || 0;
    var range = strack.offsetHeight - pin.offsetHeight, f = Math.min(Math.max((top - r.top) / range, 0), 0.9999) * 6;
    var n = Math.floor(f) + 1;
    rail.forEach(function (li, i) { $('i', li).style.transform = 'scaleX(' + (i + 1 < n ? 1 : i + 1 === n ? f - i : 0) + ')'; });
    if (n !== stepNow) setStep(n);
  }
  if (strack && pin && bench) {
    var ticking = false;
    window.addEventListener('scroll', function () {
      if (ticking) return; ticking = true;
      requestAnimationFrame(function () { ticking = false; onScroll(); });
    }, { passive: true });
    window.addEventListener('resize', onScroll);
    onScroll();
    // the rail's buttons jump to the start of their step
    $$('.rail button').forEach(function (b) {
      b.addEventListener('click', function () {
        var top = parseFloat(getComputedStyle(pin).top) || 0, range = strack.offsetHeight - pin.offsetHeight;
        var y = window.scrollY + strack.getBoundingClientRect().top - top + range * ((+b.dataset.go - 1) / 6 + 0.04);
        window.scrollTo({ top: y, behavior: reduce ? 'auto' : 'smooth' });
      });
    });
  }
  var qTimer;
  function typeQ() {
    var el = $('.askbar .q'); if (!el) return;
    var q = el.dataset.q, i = 0; clearTimeout(qTimer);
    if (reduce) { el.textContent = q; return; }
    (function t() { el.textContent = q.slice(0, i++); if (i <= q.length) qTimer = setTimeout(t, 45); })();
  }
  // numbers count up to their value: the totals in step 3, the KPI in step 5
  function countAll(els) {
    els.forEach(function (el) {
      var to = +el.dataset.to, dec = +el.dataset.dec, suf = el.dataset.suf || '', t0 = null;
      if (reduce) { el.textContent = to.toFixed(dec) + suf; return; }
      (function f(t) {
        if (t0 === null) t0 = t;
        var k = Math.min((t - t0) / 1100, 1), e = 1 - Math.pow(1 - k, 3);
        el.textContent = (to * e).toFixed(dec) + suf;
        if (k < 1) requestAnimationFrame(f);
      })(performance.now());
    });
  }
  function fmtV(v, u) { return { to: v, dec: Math.abs(v) < 10 ? 2 : 1, suf: u ? (u.length < 2 ? u : ' ' + u) : '' }; }
  // the three charts the report starts with, drawn by the skill to fill their boxes, small type
  var STORY = { column: ['column', 0], bar: ['bar', 0], line: ['line', 0] }, drawn = false;
  function drawStory() {
    if (!Charts) return;
    $$('canvas[data-story]').forEach(function (cv) {
      var key = cv.dataset.story, c = (byKind[STORY[key][0]] || [])[STORY[key][1]], box = cv.parentNode;
      var w = box.clientWidth - 16, h = box.clientHeight - 16;
      if (!c || w < 40 || h < 40) return;
      cv.width = Math.round(w * 2); cv.height = Math.round(h * 2);
      Charts[c.kind](cv.getContext('2d'), c, { bare: true, theme: theme, lang: cfg.lang, s: 2 * (w < 260 ? 0.3 : 0.36) });
      drawn = true;
    });
  }
  function fill(key, vals) {
    $$('[data-fill="' + key + '"]').forEach(function (el) {
      el.textContent = el.dataset.tpl.replace(/\{(\w)\}/g, function (m, k) { return vals[k] != null ? vals[k] : m; });
    });
  }
  function fillStory(rd) {
    var kpi = byKind.kpi && byKind.kpi[0], cal = (byKind.calendar || [])[0], tot = kpi.rows[0], u = tot.unit || '';
    var sumOf = function (c) { return c ? c.rows.reduce(function (s, r) { return s + r.a; }, 0) : NaN; };
    var cat = (byKind.donut || [])[1], months = byKind.column[0], stores = byKind.bar[0], chans = (byKind.donut || [])[0];
    var fmt = function (v) { return v.toFixed(1) + (u.length < 2 ? u : ' ' + u); };
    fill('shape', { d: cal ? cal.rows.length : '', s: stores.rows.length, c: chans ? chans.rows.length : '', k: cat ? cat.rows.length : '' });
    fill('rows', { d: cal ? cal.rows.length : '' });
    [['m', months], ['s', stores], ['k', cat]].forEach(function (x) {
      if (!x[1]) return;
      var v = sumOf(x[1]);
      fill('sum-' + x[0], { n: x[1].rows.length, v: fmt(v) });
      fill('sum-' + x[0] + '-n', { n: x[1].rows.length });
      $$('[data-fill="sum-' + x[0] + '-v"]').forEach(function (b) { var o = fmtV(v, u); b.dataset.to = o.to; b.dataset.dec = 1; b.dataset.suf = o.suf; b.textContent = fmt(v); });
    });
    var charts = rd.sections.reduce(function (n, sec) { return n + (sec.charts ? sec.charts.length : 1); }, 0);
    fill('size', { n: rd.sections.length, c: charts });
    var sum = $('#story-sum');
    if (sum) sum.innerHTML = (rd.summary || []).map(function (t) { return '<li>' + esc(t) + '</li>'; }).join('');
    var rows = kpi.rows.slice(0, 4);
    var box = $('#story-kpi');
    if (box) box.innerHTML = rows.map(function (r) {
      var o = fmtV(r.a, r.unit);
      return '<div>' + esc(r.name) + '<b data-to="' + o.to + '" data-dec="' + o.dec + '" data-suf="' + esc(o.suf) + '">' + esc(o.to.toFixed(o.dec) + o.suf) + '</b></div>';
    }).join('');
    $$('[data-kpi]').forEach(function (b) {
      b.innerHTML = rows.map(function (r) { var o = fmtV(r.a, r.unit); return '<div>' + esc(r.name) + '<b>' + esc(o.to.toFixed(o.dec) + o.suf) + '</b></div>'; }).join('');
    });
    var tb = $('#file-rows'), loc = cfg.lang === 'zh' ? 'zh-CN' : 'en-US';
    if (cal && tb) tb.innerHTML = cal.rows.slice(0, 24).map(function (r) {
      var d = new Date(r.name + 'T12:00:00');
      return '<tr><td>' + esc(r.name) + '</td><td>' + esc(d.toLocaleDateString(loc, { weekday: 'short' })) + '</td><td>' + esc(Number(r.a).toLocaleString('en-US')) + '</td></tr>';
    }).join('');
    drawStory();
  }
  function esc(t) {
    var map = { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' };
    return String(t).replace(/[&<>"']/g, function (c) { return map[c]; });
  }

  fetch(cfg.src).then(function (r) { if (!r.ok) throw new Error(r.status); return r.text(); }).then(function (h) {
    var a = h.indexOf('/* ===== CHARTS_JS START ===== */'), z = h.indexOf('/* ===== CHARTS_JS END ===== */');
    var m = h.match(/var DOC = (\{[\s\S]*?\n\});/);
    if (a < 0 || z < 0 || !m) throw new Error('example has no CHARTS_JS or DOC');
    var sc = document.createElement('script'); sc.textContent = h.slice(a, z); document.head.appendChild(sc);
    Charts = window.Charts;
    // a report section is one chart or a group (charts: [...]): list every chart by kind, with its section's finding and points
    var rd = JSON.parse(m[1]);
    rd.sections.forEach(function (sec) {
      (sec.charts || [sec]).forEach(function (c) {
        // a chart's note holds its findings (split into sentences); older examples put them in the section's points
        var pts = sec.points || [].concat(c.note || []).join(' ').split(/[;；。]\s*|\.\s+/).map(function (t) { return t.replace(/\.$/, '').trim(); }).filter(Boolean);
        var it = sec.charts ? Object.assign({}, c, { title: sec.title, subtitle: c.subtitle, points: pts }) : c;
        (byKind[c.kind] = byKind[c.kind] || []).push(it);
        if (!sections[c.kind]) sections[c.kind] = it;
      });
    });
    if (!Charts || chips.some(function (c) { return !chartFor(c); })) throw new Error('missing chart data');
    fillStory(rd);
    themeBtns.forEach(function (b) {
      var p = Charts.palette({ theme: b.dataset.theme, lang: cfg.lang });
      b.style.background = 'linear-gradient(135deg,' + p.card + ' 50%,' + p.acc + ' 50%)';
    });
    // sentences on the page that quote the example come from its DOC, so they can't drift from it
    $$('[data-doc]').forEach(function (el) {
      var k = el.dataset.doc.split(':'), s = sections[k[0]];
      var v = !s ? null : k[1] === 'title' ? s.title : (s.points || [])[+k[1]];
      if (v) el.textContent = v;
    });
    // start typing when the terminal scrolls into view, once
    if ('IntersectionObserver' in window && !reduce) {
      var io = new IntersectionObserver(function (es) { if (es[0].isIntersecting) { io.disconnect(); start(); } }, { threshold: 0.35 });
      io.observe($('.term'));
    } else start();
    return fetch(cfg.demo).then(function (r) { return r.text(); }).then(function (h) {
      demo = JSON.parse(h.match(/var DOC = (\{[\s\S]*?\n\});/)[1]);
      drawDash(); drawOne();
    }, function () {});
  }).catch(function () {
    $('#page .body').innerHTML = '<p class="fallback">' + cfg.fail + '</p>';
    chips.forEach(function (c) { c.disabled = true; });
  });
})();
