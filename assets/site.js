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
    one.width = W; one.height = Math.round(W * (w < 640 ? 4 / 3 : 9 / 16));   // the skill's own 3:4 and 16:9 sizes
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
    cv.width = Math.round(w * dpr); cv.height = Math.round(w * ratio * dpr);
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

  // ---- the scroll story: which layers each step shows; the step is the one crossing the middle of the screen ----
  var canvasEl = $('#canvas'), storySteps = $$('.story-steps li');
  var SHOW = { file: [1, 2, 3], ask: [2, 3], ok: [3], flag: [3], c1: [4, 5], c2: [4, 5], c3: [4, 5], w1: [4], w2: [4], w3: [4], paper: [5], t1: [6], t2: [6], t3: [6], t4: [6] };
  function setStep(n) {
    if (!canvasEl) return;
    canvasEl.setAttribute('data-step', n);
    storySteps.forEach(function (li, i) { li.classList.toggle('on', i + 1 === n); });
    Object.keys(SHOW).forEach(function (k) {
      var el = $('.ly.' + k, canvasEl);
      if (el) el.classList.toggle('on', SHOW[k].indexOf(n) >= 0);
    });
    if (n === 6) { frames.forEach(fitFrame); drawDash(); }
  }
  if (canvasEl && storySteps.length) {
    setStep(1);
    if ('IntersectionObserver' in window) {
      var sio = new IntersectionObserver(function (es) {
        es.forEach(function (e) { if (e.isIntersecting) setStep(storySteps.indexOf(e.target) + 1); });
      }, { rootMargin: '-55% 0px -40% 0px' });
      storySteps.forEach(function (li) { sio.observe(li); });
    }
  }
  // the three charts the story picks: drawn by the skill at their card's size, small type
  var STORY = { column: ['column', 0], bar: ['bar', 0], line: ['line', 0] }, RATIO = { column: 0.52, bar: 0.8, line: 0.72 };
  function drawStory() {
    if (!Charts) return;
    $$('canvas[data-story]').forEach(function (cv) {
      var key = cv.dataset.story, c = (byKind[STORY[key][0]] || [])[STORY[key][1]], w = cv.parentNode.clientWidth - 20;
      if (!c || w < 40) return;
      var W = Math.round(w * 2);
      cv.width = W; cv.height = Math.round(W * RATIO[key]);
      Charts[c.kind](cv.getContext('2d'), c, { bare: true, theme: theme, lang: cfg.lang, s: 2 * (w < 220 ? 0.3 : 0.38) });
    });
  }
  function fillStory(summary) {
    var check = $('#story-check'), kpi = byKind.kpi && byKind.kpi[0], box = $('#story-kpi'), sum = $('#story-sum');
    if (sum) sum.innerHTML = summary.map(function (t) { return '<li>' + esc(t) + '</li>'; }).join('');
    if (check) check.innerHTML = totalsLine();
    if (kpi && box) box.innerHTML = kpi.rows.slice(0, 4).map(function (r) {
      var v = Math.abs(r.a) < 10 ? r.a.toFixed(2) : r.a.toFixed(1), u = r.unit || '';
      return '<div>' + esc(r.name) + '<b>' + esc(v + (u.length < 2 ? u : ' ' + u)) + '</b></div>';
    }).join('');
    drawStory();
  }
  function fillFile(demoDoc) {
    var cal = demoDoc.charts.filter(function (c) { return c.kind === 'calendar'; })[0], tb = $('#file-rows');
    if (!cal || !tb) return;
    tb.innerHTML = cal.rows.slice(0, 6).map(function (r) {
      return '<tr><td>' + esc(r.name) + '</td><td>' + esc(Number(r.a).toLocaleString('en-US')) + '</td></tr>';
    }).join('');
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
        var it = sec.charts ? Object.assign({}, c, { title: sec.title, subtitle: c.subtitle, points: sec.points }) : c;
        (byKind[c.kind] = byKind[c.kind] || []).push(it);
        if (!sections[c.kind]) sections[c.kind] = it;
      });
    });
    if (!Charts || chips.some(function (c) { return !chartFor(c); })) throw new Error('missing chart data');
    fillStory(rd.summary || []);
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
      fillFile(demo);
      drawDash(); drawOne();
    }, function () {});
  }).catch(function () {
    $('#page .body').innerHTML = '<p class="fallback">' + cfg.fail + '</p>';
    chips.forEach(function (c) { c.disabled = true; });
  });
})();
