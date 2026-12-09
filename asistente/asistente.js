/* Community16 · Asistente virtual flotante (ES/EN).
   Sin coste y sin claves: reglas + búsqueda en el conocimiento de ESTA web (kb.json, generado por motor.py
   a partir de las páginas del propio repositorio). Solo conoce su negocio. No recoge datos: nada sale del navegador,
   salvo que la web declare un proxy de IA propio (cfg.ai_proxy) que ya guarde sus claves en el servidor. */
(function () {
  'use strict';
  if (window.__c16a) return;
  window.__c16a = 1;

  var ME = document.currentScript;
  var BASE = (function () {
    try { return new URL('./', ME.src).href; } catch (e) { return '/asistente/'; }
  })();
  var KB = null, CFG = null, IDX = null, IDX_LANG = '';
  var root, fab, panel, msgs, input, chipsBox;
  var asked = 0, open = false, greeted = false, CUR = '';

  /* ---------- idioma: sigue el de la página ---------- */
  function lang() {
    var h = document.documentElement, v = '';
    try { var q = new URLSearchParams(location.search).get('lang'); if (q === 'en' || q === 'es') v = q; } catch (e) {}
    if (!v) v = (h.getAttribute('data-lang') || h.lang || '').slice(0, 2).toLowerCase();
    if (!v && /(^|\/)en(\/|$)/.test(location.pathname)) v = 'en';
    if (v !== 'en' && v !== 'es') v = ((CFG && CFG.default_lang) || 'es');
    return v;
  }
  function tr(o) { if (o == null) return ''; if (typeof o === 'string') return o; return o[lang()] || o.es || o.en || ''; }

  /* ---------- texto ---------- */
  var STOP = {};
  ('el la los las un una unos unas de del al y o u en a que es son por para con sin se su sus mi mis tu tus lo le les como cual cuales ' +
   'the a an of to in on and or for with is are be it its my your you i we this that these those at by from as what which how do does can ' +
   'hay ser esta este estos estas pero mas muy ya si no me te nos').split(' ').forEach(function (w) { STOP[w] = 1; });
  function norm(s) { return String(s || '').toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, ''); }
  function stem(w) { return w.length > 5 ? w.replace(/(es|s)$/, '') : (w.length > 3 ? w.replace(/s$/, '') : w); }
  function toks(s) {
    return norm(s).split(/[^a-z0-9$€]+/).filter(function (w) { return w && !STOP[w] && (w.length > 1 || /\d/.test(w)); }).map(stem);
  }
  function esc(s) { return String(s).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); }

  /* ---------- índice de búsqueda (solo páginas del idioma activo) ---------- */
  function build() {
    var L = lang();
    if (IDX && IDX_LANG === L) return;
    var docs = [], df = {};
    var nL = 0; (KB.pages || []).forEach(function (p) { if (p.l === L) nL++; });
    var any = nL < 4; /* si casi no hay páginas en este idioma, se usan todas */
    (KB.pages || []).forEach(function (p) {
      if (p.l !== L && !any) return;
      docs.push({ u: p.u, t: p.t, d: p.d || '', f: toks(p.t), d2: toks(p.d), x: toks(p.x || ''), kind: 'page' });
      (p.s || []).forEach(function (s) {
        docs.push({ u: p.u + (s.a ? '#' + s.a : ''), t: s.h, d: s.p, pt: p.t, f: toks(s.h), d2: [], x: toks(s.p), kind: 'sec' });
      });
    });
    (KB.faq || []).forEach(function (q) {
      if (q.l !== L && !any) return;
      docs.push({ u: q.u || '', t: q.q, d: q.a, f: toks(q.q), d2: toks(q.a), x: [], kind: 'faq', boost: 1.6 });
    });
    docs.forEach(function (d) {
      var seen = {};
      d.f.concat(d.d2, d.x).forEach(function (w) { if (!seen[w]) { seen[w] = 1; df[w] = (df[w] || 0) + 1; } });
    });
    IDX = { docs: docs, df: df, n: Math.max(docs.length, 1) };
    IDX_LANG = L;
  }
  function count(arr, w) { var c = 0; for (var i = 0; i < arr.length; i++) if (arr[i] === w) c++; return c; }
  function search(q) {
    if (!KB) return [];
    build();
    var qt = toks(q);
    if (!qt.length) return [];
    var out = [];
    IDX.docs.forEach(function (d) {
      var s = 0, hit = 0;
      qt.forEach(function (w) {
        var idf = Math.log(1 + IDX.n / (IDX.df[w] || 1)), h = 0;
        if (d.f.indexOf(w) > -1) h += 4;
        if (d.d2.indexOf(w) > -1) h += 2;
        var c = count(d.x, w); if (c) h += Math.min(c, 3) * 0.8;
        if (h) hit++;
        s += h * idf;
      });
      if (!hit) return;
      s *= (hit / qt.length) * (d.boost || (d.kind === 'sec' ? 1.15 : 1));
      if (qt.length > 1 && hit < 2) s *= 0.5;
      out.push({ d: d, s: s });
    });
    out.sort(function (a, b) { return b.s - a.s; });
    return out.slice(0, 4);
  }

  /* ---------- interfaz ---------- */
  function css(c) {
    var A = c.colors || {};
    var a = A.accent || '#d4af37', a2 = A.accent2 || a, bg = A.bg || '#12151c', tx = A.text || '#eceef2', mu = A.muted || '#8e97a7',
      on = A.onaccent || '#111', ln = A.line || 'rgba(255,255,255,.14)', bub = A.bubble || 'rgba(255,255,255,.07)', fnt = A.font || 'system-ui,-apple-system,"Segoe UI",Roboto,sans-serif';
    var side = c.fab_side === 'left' ? 'left' : 'right', bot = (c.fab_bottom == null ? 18 : c.fab_bottom);
    return '' +
      '.c16a,.c16a *{box-sizing:border-box}' +
      '.c16a{position:fixed;' + side + ':18px;bottom:calc(' + bot + 'px + env(safe-area-inset-bottom,0px));z-index:2147483000;font-family:' + fnt + ';font-size:15px;line-height:1.45;color:' + tx + ';direction:ltr}' +
      '.c16a-fab{display:flex;align-items:center;gap:10px;border:0;cursor:pointer;padding:0;height:58px;min-width:58px;border-radius:29px;color:' + on + ';background:linear-gradient(135deg,' + a + ',' + a2 + ');box-shadow:0 10px 30px rgba(0,0,0,.38),0 0 0 1px rgba(255,255,255,.12) inset;transition:transform .18s,box-shadow .18s;font:inherit;font-weight:800}' +
      '.c16a-fab:hover{transform:translateY(-2px)}' +
      '.c16a-fab:focus-visible,.c16a button:focus-visible,.c16a input:focus-visible,.c16a a:focus-visible{outline:2px solid ' + a2 + ';outline-offset:2px}' +
      '.c16a-fab .av{width:58px;height:58px;border-radius:50%;display:grid;place-items:center;overflow:hidden;flex:none}' +
      '.c16a-fab .av img{width:70%;height:70%;object-fit:contain;border-radius:50%;background:' + bg + ';padding:2px}' +
      '.c16a-fab .lb{padding-right:20px;white-space:nowrap}' +
      '.c16a-fab .dot{position:absolute;top:2px;' + (side === 'left' ? 'left' : 'right') + ':2px;width:14px;height:14px;border-radius:50%;background:#35c98a;border:2px solid ' + bg + '}' +
      '.c16a-panel{position:absolute;' + side + ':0;bottom:72px;width:min(390px,calc(100vw - 24px));height:min(600px,calc(100vh - 110px));display:none;flex-direction:column;background:' + bg + ';border:1px solid ' + a + ';border-radius:20px;overflow:hidden;box-shadow:0 24px 70px rgba(0,0,0,.55)}' +
      '.c16a.open .c16a-panel{display:flex;animation:c16up .22s ease-out}' +
      '@keyframes c16up{from{opacity:0;transform:translateY(12px)}to{opacity:1;transform:none}}' +
      '@media (prefers-reduced-motion:reduce){.c16a.open .c16a-panel{animation:none}.c16a-fab{transition:none}}' +
      '.c16a-hd{display:flex;align-items:center;gap:11px;padding:13px 14px;background:linear-gradient(135deg,' + a + ',' + a2 + ');color:' + on + '}' +
      '.c16a-hd .av{width:40px;height:40px;border-radius:50%;background:' + bg + ';display:grid;place-items:center;overflow:hidden;flex:none}' +
      '.c16a-hd .av img{width:78%;height:78%;object-fit:contain}' +
      '.c16a-hd b{display:block;font-size:1rem;line-height:1.2}.c16a-hd small{display:block;font-size:.74rem;opacity:.85;line-height:1.25}' +
      '.c16a-hd button{margin-left:auto;background:rgba(0,0,0,.16);border:0;color:inherit;width:32px;height:32px;border-radius:50%;font-size:17px;cursor:pointer;flex:none}' +
      '.c16a-msgs{flex:1;overflow-y:auto;padding:14px;display:flex;flex-direction:column;gap:9px;scroll-behavior:smooth;overscroll-behavior:contain}' +
      '.c16a-m{max-width:88%;padding:9px 12px;border-radius:14px;word-wrap:break-word;overflow-wrap:anywhere}' +
      '.c16a-m.bot{align-self:flex-start;background:' + bub + ';border-bottom-left-radius:4px}' +
      '.c16a-m.me{align-self:flex-end;background:' + a + ';color:' + on + ';border-bottom-right-radius:4px;font-weight:600}' +
      '.c16a-m b{color:' + a + '}.c16a-m .src{display:block;margin-top:5px;font-size:.78rem;color:' + mu + '}' +
      '.c16a-links{display:flex;flex-wrap:wrap;gap:6px;margin-top:8px}' +
      '.c16a-links a,.c16a-chip{display:inline-block;padding:6px 11px;border-radius:999px;border:1px solid ' + a + ';color:' + a + ';background:transparent;text-decoration:none;font:inherit;font-size:.84rem;font-weight:700;cursor:pointer}' +
      '.c16a-links a.main{background:' + a + ';color:' + on + '}' +
      '.c16a-links a:hover,.c16a-chip:hover{background:' + a + ';color:' + on + '}' +
      '.c16a-chips{display:flex;gap:6px;overflow-x:auto;padding:8px 12px 2px;scrollbar-width:none;flex:none}.c16a-chips::-webkit-scrollbar{display:none}' +
      '.c16a-chip{white-space:nowrap;flex:none}' +
      '.c16a-ft{display:flex;gap:8px;padding:10px 12px;border-top:1px solid ' + ln + ';flex:none}' +
      '.c16a-ft input{flex:1;min-width:0;background:' + bub + ';border:1px solid ' + ln + ';border-radius:12px;color:' + tx + ';padding:10px 12px;font:inherit;font-size:16px}' +
      '.c16a-ft button{border:0;border-radius:12px;padding:0 15px;background:' + a + ';color:' + on + ';font:inherit;font-weight:800;cursor:pointer}' +
      '.c16a-note{padding:0 14px 9px;font-size:.7rem;color:' + mu + ';flex:none}' +
      '.c16a-typing{display:inline-flex;gap:4px}.c16a-typing i{width:6px;height:6px;border-radius:50%;background:' + mu + ';animation:c16b 1s infinite}.c16a-typing i:nth-child(2){animation-delay:.15s}.c16a-typing i:nth-child(3){animation-delay:.3s}' +
      '@keyframes c16b{0%,80%,100%{opacity:.25}40%{opacity:1}}' +
      '@media (max-width:640px){' +
        '.c16a{' + side + ':10px;bottom:calc(' + Math.max(bot - 6, 10) + 'px + env(safe-area-inset-bottom,0px))}' +
        '.c16a-fab{height:50px;min-width:50px;border-radius:25px;opacity:.94}.c16a-fab .av{width:50px;height:50px}.c16a-fab .lb{display:none}' +
        '.c16a-panel{position:fixed;left:8px;right:8px;bottom:8px;width:auto;height:min(76vh,600px)}' +
        '.c16a.open .c16a-fab{display:none}' +
      '}';
  }

  function el(tag, cls, html) { var e = document.createElement(tag); if (cls) e.className = cls; if (html != null) e.innerHTML = html; return e; }

  function mount() {
    var c = CFG, L = lang();
    var st = el('style'); st.textContent = css(c); document.head.appendChild(st);
    root = el('div', 'c16a'); root.setAttribute('data-c16a', '1');
    var logo = c.logo ? '<img src="' + esc(c.logo) + '" alt="" decoding="async">' : '<span style="font-size:22px">💬</span>';
    fab = el('button', 'c16a-fab');
    fab.type = 'button';
    root.appendChild(fab);
    panel = el('div', 'c16a-panel'); panel.setAttribute('role', 'dialog'); panel.setAttribute('aria-modal', 'false');
    panel.innerHTML = '<div class="c16a-hd"><span class="av">' + logo + '</span><div><b></b><small></small></div><button type="button" class="x">✕</button></div>' +
      '<div class="c16a-msgs" aria-live="polite"></div><div class="c16a-chips"></div>' +
      '<form class="c16a-ft"><input type="text" autocomplete="off" maxlength="300"><button type="submit"></button></form><div class="c16a-note"></div>';
    root.appendChild(panel);
    document.body.appendChild(root);
    msgs = panel.querySelector('.c16a-msgs'); input = panel.querySelector('input'); chipsBox = panel.querySelector('.c16a-chips');
    fab.addEventListener('click', function () { toggle(true); });
    panel.querySelector('.x').addEventListener('click', function () { toggle(false); });
    panel.querySelector('form').addEventListener('submit', function (e) { e.preventDefault(); var v = input.value.trim(); if (v) { input.value = ''; ask(v); } });
    document.addEventListener('keydown', function (e) { if (e.key === 'Escape' && open) toggle(false); });
    CUR = lang();
    texts();
    /* si la página cambia de idioma (botón ES/EN), el asistente lo sigue */
    try {
      new MutationObserver(function () { if (CUR !== lang()) { CUR = lang(); texts(); resetChat(); } })
        .observe(document.documentElement, { attributes: true, attributeFilter: ['lang', 'data-lang'] });
    } catch (e) {}
  }

  function texts() {
    var c = CFG, L = lang();
    fab.setAttribute('aria-label', L === 'en' ? 'Open the virtual assistant: ' + c.name : 'Abrir el asistente virtual: ' + c.name);
    var logo = c.logo ? '<img src="' + esc(c.logo) + '" alt="" decoding="async">' : '<span style="font-size:22px">💬</span>';
    fab.innerHTML = '<span class="av">' + logo + '</span><span class="lb">' + esc(tr(c.fab_label) || (L === 'en' ? 'Ask ' + c.name : 'Pregunta a ' + c.name)) + '</span><span class="dot"></span>';
    panel.setAttribute('aria-label', c.name);
    panel.querySelector('.c16a-hd b').textContent = c.name;
    panel.querySelector('.c16a-hd small').textContent = tr(c.role) + ' · ' + (L === 'en' ? 'virtual assistant, not a person' : 'asistente virtual, no una persona');
    panel.querySelector('.x').setAttribute('aria-label', L === 'en' ? 'Close' : 'Cerrar');
    input.placeholder = L === 'en' ? 'Type your question…' : 'Escribe tu pregunta…';
    panel.querySelector('.c16a-ft button').textContent = L === 'en' ? 'Send' : 'Enviar';
    panel.querySelector('.c16a-note').textContent = tr(c.disclaimer);
  }

  function resetChat() { msgs.innerHTML = ''; greeted = false; asked = 0; if (open) greet(); }

  function toggle(v) {
    open = v;
    root.classList.toggle('open', v);
    fab.setAttribute('aria-expanded', v ? 'true' : 'false');
    if (v) { load().then(function () { if (!greeted) greet(); setTimeout(function () { input.focus(); }, 60); }); }
    else { fab.focus(); }
  }

  function chips(list) {
    chipsBox.innerHTML = '';
    (list || []).forEach(function (ch) {
      var b = el('button', 'c16a-chip'); b.type = 'button'; b.textContent = tr(ch.t);
      b.addEventListener('click', function () { ask(tr(ch.t), ch.intent); });
      chipsBox.appendChild(b);
    });
  }
  function bubble(kind, html, links) {
    var m = el('div', 'c16a-m ' + kind, html);
    if (links && links.length) {
      var d = el('div', 'c16a-links');
      links.forEach(function (l, i) {
        var u = tr(l.u), a = el('a'); a.href = u; a.textContent = tr(l.t);
        if (/^act:/.test(u)) {
          (function (name, a) {
            a.href = '#';
            a.addEventListener('click', function (ev) {
              ev.preventDefault();
              var f = window.C16A_ACTIONS && window.C16A_ACTIONS[name];
              if (f) { try { toggle(false); f(); } catch (e) {} } else { location.href = '/'; }
            });
          })(u.slice(4), a);
        }
        if (/^https?:/.test(u) && u.indexOf(location.host) < 0) { a.target = '_blank'; a.rel = 'noopener'; }
        if (l.main || i === 0 && l.main !== false && kind === 'bot' && l.cta) a.className = 'main';
        
        d.appendChild(a);
      });
      m.appendChild(d);
    }
    msgs.appendChild(m);
    msgs.scrollTop = msgs.scrollHeight;
    return m;
  }

  function ctaLinks() {
    var c = CFG, out = [];
    if (c.cta && c.cta.plans) out.push({ t: c.cta.plans.t, u: c.cta.plans.u, main: true, cta: 1 });
    if (c.cta && c.cta.telegram) out.push({ t: c.cta.telegram.t, u: c.cta.telegram.u });
    return out;
  }
  function greet() {
    greeted = true;
    bubble('bot', esc(tr(CFG.greet)), ctaLinks());
    chips(CFG.chips[lang()] || CFG.chips.es);
  }

  /* ---------- respuestas ---------- */
  function humanLinks() {
    var h = CFG.human || {}, L = lang(), out = [];
    if (h.telegram) out.push({ t: { es: 'Hablar con una persona (Telegram)', en: 'Talk to a person (Telegram)' }, u: h.telegram, main: true });
    if (h.mail) {
      var sub = encodeURIComponent((CFG.brand || CFG.name) + (L === 'en' ? ' · question from the website' : ' · consulta desde la web'));
      out.push({ t: { es: 'Escribir por correo', en: 'Send an email' }, u: 'mailto:' + h.mail + '?subject=' + sub });
    }
    return out;
  }
  function ask(q, intentId) {
    bubble('me', esc(q));
    asked++;
    var wait = bubble('bot', '<span class="c16a-typing"><i></i><i></i><i></i></span>');
    var t0 = Date.now();
    load().then(function () { return answer(q, intentId); }).then(function (r) {
      var delay = Math.max(0, 380 - (Date.now() - t0));
      setTimeout(function () {
        wait.remove();
        var links = (r.links || []).slice();
        if (r.cta !== false && asked % 2 === 0 && !r.human) links = links.concat(ctaLinks().filter(function (c) { return !links.some(function (l) { return tr(l.u) === tr(c.u); }); }));
        bubble('bot', r.html, links);
        if (r.chips) chips(r.chips);
      }, delay);
    });
  }
  function find(id) { return (CFG.intents || []).filter(function (i) { return i.id === id; })[0]; }
  function fromIntent(it) {
    return { html: esc(tr(it.a)), links: (it.links || []).map(function (l) { return { t: l.t, u: l.u, main: l.main }; }), cta: it.cta };
  }
  function answer(q, intentId) {
    var L = lang(), n = norm(q);
    return new Promise(function (resolve) {
      /* 1) intención pedida por un botón */
      if (intentId) { var it0 = find(intentId); if (it0) return resolve(fromIntent(it0)); }
      /* 2) gancho propio de la web (por ejemplo, buscar una empresa por símbolo) */
      if (typeof window.C16A_HOOK === 'function') {
        try { var hk = window.C16A_HOOK(q, L); if (hk) return resolve({ html: hk, links: [], cta: false }); } catch (e) {}
      }
      /* 3) intenciones de la marca, por frases clave */
      var its = CFG.intents || [];
      for (var i = 0; i < its.length; i++) {
        try { if (its[i].re && new RegExp('\\b(?:' + its[i].re + ')', 'i').test(n)) return resolve(fromIntent(its[i])); } catch (e) {}
      }
      /* 4) personas / saludos / gracias */
      if (/^(hola|buenas|buenos dias|hello|hi|hey)\b/.test(n) && n.length < 20) return resolve({ html: esc(tr(CFG.greet)), links: ctaLinks(), cta: false });
      if (/\b(gracias|thanks|thank you|genial|perfecto|great)\b/.test(n) && n.length < 30) return resolve({ html: L === 'en' ? 'You are welcome! Anything else I can help with?' : '¡De nada! ¿Te ayudo con algo más?', cta: false });
      if (/\b(persona|humano|agente|soporte|human|agent|person|support|contacto|contact)\b/.test(n)) {
        return resolve({ html: L === 'en' ? 'Of course. I am a virtual assistant; a person from the team can pick this up:' : 'Claro. Soy un asistente virtual; una persona del equipo puede seguir contigo:', links: humanLinks(), human: 1, cta: false });
      }
      /* 5) conocimiento de la web */
      var hits = search(q);
      var best = hits[0];
      var proxy = CFG.ai_proxy && CFG.ai_proxy.url;
      if (proxy && (!best || best.s < 6)) {
        return aiAsk(q, hits).then(function (r) { resolve(r || kbAnswer(hits, L)); }).catch(function () { resolve(kbAnswer(hits, L)); });
      }
      resolve(kbAnswer(hits, L));
    });
  }
  function clip(s, n) { s = String(s || '').trim(); if (s.length <= n) return s; var c = s.slice(0, n); var p = c.lastIndexOf(' '); return (p > n * 0.6 ? c.slice(0, p) : c) + '…'; }
  function kbAnswer(hits, L) {
    var best = hits[0];
    if (!best || best.s < 3.2) {
      var f = find('fallback');
      return {
        html: f ? esc(tr(f.a)) : (L === 'en' ? 'I do not have that answer for sure. I do not want to make anything up. You can try other words, pick a topic below, or ask a person from the team.' : 'No tengo esa respuesta con seguridad y no quiero inventarla. Prueba con otras palabras, elige un tema o pregunta a una persona del equipo.'),
        links: humanLinks(), human: 1, chips: CFG.chips[L] || CFG.chips.es
      };
    }
    var d = best.d, body = clip(d.d || '', 280), links = [];
    var html = '<b>' + esc(d.t) + '</b>' + (body ? '<br>' + esc(body) : '');
    if (d.u) links.push({ t: { es: 'Ver más', en: 'See more' }, u: d.u, main: true });
    hits.slice(1, 3).forEach(function (h) {
      if (h.s > best.s * 0.55 && h.d.u && h.d.u.split('#')[0] !== (d.u || '').split('#')[0]) links.push({ t: { es: clip(h.d.pt || h.d.t, 30), en: clip(h.d.pt || h.d.t, 30) }, u: h.d.u });
    });
    return { html: html, links: links };
  }
  function aiAsk(q, hits) {
    var ctx = hits.map(function (h) { return h.d.t + ': ' + (h.d.d || ''); }).join('\n').slice(0, 1800);
    var ctl = new AbortController(); var to = setTimeout(function () { ctl.abort(); }, 9000);
    return fetch(CFG.ai_proxy.url, { method: 'POST', headers: { 'Content-Type': 'application/json' }, signal: ctl.signal, body: JSON.stringify({ q: q, lang: lang(), context: ctx }) })
      .then(function (r) { clearTimeout(to); return r.ok ? r.json() : null; })
      .then(function (j) {
        var t = j && (j.answer || j.respuesta || j.reply);
        if (!t || /\[HUMANO\]/.test(t)) return null;
        return { html: esc(String(t).slice(0, 700)), links: [] };
      });
  }

  /* ---------- carga: la configuración es pequeña y va primero; el conocimiento se pide al abrir ---------- */
  var loading = null, cfgLoading = null;
  function loadCfg() {
    if (CFG) return Promise.resolve();
    if (cfgLoading) return cfgLoading;
    cfgLoading = fetch(BASE + 'cfg.json', { cache: 'no-cache' }).then(function (r) { return r.json(); }).then(function (j) { CFG = j; }).catch(function () {});
    return cfgLoading;
  }
  function load() {
    if (KB) return Promise.resolve();
    if (loading) return loading;
    loading = fetch(BASE + 'kb.json', { cache: 'no-cache' }).then(function (r) { return r.json(); }).then(function (j) {
      KB = j; if (!CFG) CFG = j.cfg;
    }).catch(function () { KB = { pages: [], faq: [] }; });
    return loading;
  }

  function init() {
    loadCfg().then(function () {
      if (!CFG) return;
      mount();
      /* saludo discreto en pantallas grandes, una sola vez por visita */
      try {
        if (window.innerWidth > 900 && !sessionStorage.getItem('c16a_hi') && CFG.nudge !== false) {
          setTimeout(function () {
            if (open) return;
            sessionStorage.setItem('c16a_hi', '1');
            fab.classList.add('hi');
            var b = el('div', 'c16a-m bot', esc(tr(CFG.nudge_text) || tr(CFG.greet)));
            b.style.cssText = 'position:absolute;bottom:72px;' + (CFG.fab_side === 'left' ? 'left' : 'right') + ':0;width:min(280px,70vw);box-shadow:0 8px 28px rgba(0,0,0,.4);cursor:pointer;background:' + ((CFG.colors && CFG.colors.bg) || '#12151c') + ';border:1px solid ' + ((CFG.colors && CFG.colors.accent) || '#d4af37');
            b.addEventListener('click', function () { b.remove(); toggle(true); });
            root.appendChild(b);
            setTimeout(function () { if (b.parentNode) b.remove(); }, 9000);
          }, 18000);
        }
      } catch (e) {}
    });
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init); else init();
})();
