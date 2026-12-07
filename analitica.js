/* Analítica propia y con consentimiento (Equity Intrinsic).
 * - Apagada mientras ENDPOINT esté vacío: no muestra aviso ni envía nada.
 * - Cuando está activa: aviso ES/EN con «Aceptar» y «Rechazar» (igual de fáciles). Sin respuesta = no se mide.
 * - Solo si acepta: eventos anónimos de ESTA web (página vista, registro, clic en Premium, pago,
 *   registro abandonado). Sin IP guardada, sin datos personales, sin cookies, sin terceros ni publicidad.
 * - Solo se envía la ruta de la página (sin parámetros), el tipo de origen (directo/buscador/social/otro)
 *   y la etiqueta de campaña propia (social-AAAA-MM-DD). Nunca el correo ni textos escritos.
 */
(function () {
  "use strict";
  var ENDPOINT = ""; // p. ej. "https://nombre.usuario.workers.dev"  (lo activa el dueño tras desplegar el worker)
  var POLITICA = "/cookies.html";
  var CLAVE = "c16_analitica";
  if (!ENDPOINT) return;
  var es = (document.documentElement.lang || "es").slice(0, 2) !== "en";
  var T = es
    ? { t: "Medimos las visitas de forma anónima para mejorar la web. Sin cookies de publicidad, sin datos personales, sin seguirte fuera de esta web.", a: "Aceptar", r: "Rechazar", m: "Más información" }
    : { t: "We measure visits anonymously to improve this site. No advertising cookies, no personal data, no tracking you outside this site.", a: "Accept", r: "Reject", m: "More information" };

  function guardado() { try { return localStorage.getItem(CLAVE); } catch (e) { return null; } }
  function guardar(v) { try { localStorage.setItem(CLAVE, v); } catch (e) { /* sin almacenamiento: no se mide */ } }

  function enviar(evento) {
    if (guardado() !== "si") return;
    var o = "directo", ref = document.referrer, q = location.search, camp = "";
    var m = /[?&]utm_source=([a-z]+)/i.exec(q);
    if (m && /^(social|facebook|instagram|telegram|email)$/i.test(m[1])) o = "social";
    else if (ref) {
      try {
        var h = new URL(ref).hostname;
        if (h === location.hostname) o = "interno";
        else if (/(google|bing|duckduckgo|yahoo|ecosia|yandex)\./i.test(h)) o = "buscador";
        else if (/(facebook|instagram|t\.co|twitter|x\.com|tiktok|pinterest|reddit|linkedin|t\.me|telegram)/i.test(h)) o = "social";
        else o = "otro";
      } catch (e) { o = "otro"; }
    }
    var c = /[?&]utm_campaign=(social-\d{4}-\d{2}-\d{2})/.exec(q);
    if (c) camp = c[1];
    var cuerpo = JSON.stringify({ e: evento, p: location.pathname.slice(0, 120), o: o, c: camp, l: es ? "es" : "en" });
    try {
      if (navigator.sendBeacon && navigator.sendBeacon(ENDPOINT + "/evento", new Blob([cuerpo], { type: "text/plain" }))) return;
    } catch (e) { /* se prueba con fetch */ }
    try { fetch(ENDPOINT + "/evento", { method: "POST", body: cuerpo, keepalive: true, mode: "cors", credentials: "omit" }); } catch (e) { /* nada */ }
  }

  function unaVez(evento) {
    var k = "c16_ev_" + evento;
    try { if (sessionStorage.getItem(k)) return; sessionStorage.setItem(k, "1"); } catch (e) { /* se envía igualmente */ }
    enviar(evento);
  }

  function activar() {
    enviar("pagina_vista");
    if (/(gracias|thanks|success|exito|pago-ok|premium-ok|welcome)/i.test(location.pathname) || /[?&](pago|checkout)=(ok|success)/i.test(location.search)) unaVez("pago");
    document.addEventListener("click", function (ev) {
      var a = ev.target && ev.target.closest ? ev.target.closest("a,button") : null;
      if (!a) return;
      var d = (a.getAttribute("href") || "") + " " + (a.getAttribute("data-plan") || "") + " " + (a.id || "");
      if (/(stripe\.com|buy\.stripe|checkout|premium)/i.test(d)) enviar("clic_premium");
    }, true);
    var tocado = false, enviado = false;
    document.addEventListener("focusin", function (ev) { if (ev.target && ev.target.type === "email") tocado = true; });
    document.addEventListener("submit", function (ev) {
      if (ev.target && ev.target.querySelector && ev.target.querySelector('input[type="email"]')) { enviado = true; enviar("registro"); }
    }, true);
    window.addEventListener("pagehide", function () { if (tocado && !enviado) unaVez("registro_abandonado"); });
  }

  function aviso() {
    var d = document.createElement("div");
    d.setAttribute("role", "dialog"); d.setAttribute("aria-label", es ? "Aviso de medición anónima" : "Anonymous measurement notice");
    d.style.cssText = "position:fixed;left:0;right:0;bottom:0;z-index:99999;background:#10161d;color:#f2f5f8;padding:14px 16px;font:14px/1.4 system-ui,sans-serif;display:flex;flex-wrap:wrap;gap:10px;align-items:center;justify-content:center;border-top:1px solid #33404d";
    var p = document.createElement("span"); p.textContent = T.t; p.style.cssText = "max-width:720px";
    d.appendChild(p);
    if (POLITICA) { var l = document.createElement("a"); l.href = POLITICA; l.textContent = T.m; l.style.cssText = "color:#9fd0ff"; d.appendChild(l); }
    function boton(txt, valor) {
      var b = document.createElement("button"); b.type = "button"; b.textContent = txt;
      b.style.cssText = "min-width:110px;padding:9px 16px;border-radius:8px;border:1px solid #9fb0c0;background:#1b2530;color:#f2f5f8;font:600 14px system-ui,sans-serif;cursor:pointer";
      b.addEventListener("click", function () { guardar(valor); d.remove(); if (valor === "si") activar(); });
      return b;
    }
    d.appendChild(boton(T.a, "si")); d.appendChild(boton(T.r, "no"));
    document.body.appendChild(d);
  }

  function inicio() {
    var g = guardado();
    if (g === "si") activar();
    else if (g !== "no") aviso();
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", inicio); else inicio();
})();
