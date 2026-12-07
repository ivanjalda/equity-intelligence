// Equity Intrinsic · Telegram personal por suscriptor (Cloudflare Worker, gratis).
// ESTADO: preparado, NO desplegado. Falta crear el bot con @BotFather (ver noche/autorizaciones.md en YARVIS).
// Los datos de cada usuario (uid, chat de Telegram) van SOLO en Cloudflare KV (privado), nunca en este repositorio.
//
// Variables del Worker (Cloudflare → Settings → Variables):
//   BOT_TOKEN        token del bot (secreto)
//   BOT_USER         nombre del bot sin @ (por ejemplo EquityIntrinsicBot)
//   FIREBASE_KEY     la clave pública web de Firebase del proyecto equity-intelligence-f02ac
//   WEBHOOK_SECRET   texto largo al azar para validar que las llamadas vienen de Telegram
//   VINCULOS         espacio KV (códigos temporales y chats vinculados)
//
// Rutas:
//   POST /codigo      { idToken }  → devuelve { enlace } = https://t.me/<bot>?start=<código> (válido 15 min)
//   POST /telegram    webhook de Telegram: /start <código> vincula el chat con la cuenta
//   POST /desvincular { idToken }  → borra el vínculo
const CORS = { "Access-Control-Allow-Origin": "https://equityintrinsic.com", "Access-Control-Allow-Headers": "content-type", "Access-Control-Allow-Methods": "POST,OPTIONS" };
const json = (o, s = 200) => new Response(JSON.stringify(o), { status: s, headers: { ...CORS, "content-type": "application/json" } });

async function uidDe(idToken, env) {
  if (!idToken) return null;
  const r = await fetch("https://identitytoolkit.googleapis.com/v1/accounts:lookup?key=" + env.FIREBASE_KEY, {
    method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify({ idToken })
  });
  if (!r.ok) return null;
  const d = await r.json();
  return d.users && d.users[0] ? d.users[0].localId : null;
}
const enviar = (env, chat, texto) => fetch(`https://api.telegram.org/bot${env.BOT_TOKEN}/sendMessage`, {
  method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify({ chat_id: chat, text: texto, disable_web_page_preview: true })
});

export default {
  async fetch(req, env) {
    const u = new URL(req.url);
    if (u.pathname === "/evento" || u.pathname === "/resumen") return c16Analitica(req, env, u, env.VINCULOS, "https://equityintrinsic.com");
    if (req.method === "OPTIONS") return new Response(null, { headers: CORS });
    if (req.method !== "POST") return json({ ok: false }, 405);

    if (u.pathname === "/codigo") {
      const { idToken } = await req.json().catch(() => ({}));
      const uid = await uidDe(idToken, env);
      if (!uid) return json({ error: "sesion" }, 401);
      const bytes = crypto.getRandomValues(new Uint8Array(9));
      const codigo = [...bytes].map(b => b.toString(36).padStart(2, "0")).join("").slice(0, 16);
      await env.VINCULOS.put("codigo:" + codigo, uid, { expirationTtl: 900 });
      return json({ enlace: `https://t.me/${env.BOT_USER}?start=${codigo}` });
    }

    if (u.pathname === "/telegram") {
      if (req.headers.get("x-telegram-bot-api-secret-token") !== env.WEBHOOK_SECRET) return json({ ok: false }, 403);
      const up = await req.json().catch(() => ({}));
      const m = up.message;
      if (!m || !m.text || !m.chat || m.chat.type !== "private") return json({ ok: true });
      const t = m.text.trim();
      if (t.startsWith("/start ")) {
        const codigo = t.slice(7).trim();
        const uid = await env.VINCULOS.get("codigo:" + codigo);
        if (!uid) { await enviar(env, m.chat.id, "Este enlace ha caducado. Vuelve a Equity Intrinsic → Mi espacio → Conectar Telegram y pulsa de nuevo."); return json({ ok: true }); }
        await env.VINCULOS.put("chat:" + uid, String(m.chat.id));
        await env.VINCULOS.delete("codigo:" + codigo);
        await enviar(env, m.chat.id, "¡Listo! Recibirás aquí tus avisos de Equity Intrinsic según tu plan. Es información general, no asesoramiento personalizado ni promesa de rentabilidad. Para dejar de recibirlos, escribe /parar.");
      } else if (t === "/parar") {
        const lista = await env.VINCULOS.list({ prefix: "chat:" });
        for (const k of lista.keys) if ((await env.VINCULOS.get(k.name)) === String(m.chat.id)) await env.VINCULOS.delete(k.name);
        await enviar(env, m.chat.id, "Hecho: ya no recibirás avisos. Puedes volver a conectarte cuando quieras desde Mi espacio.");
      } else {
        await enviar(env, m.chat.id, "Hola. Conecta tu cuenta desde equityintrinsic.com → Mi espacio → Conectar Telegram para recibir tus avisos.");
      }
      return json({ ok: true });
    }

    if (u.pathname === "/desvincular") {
      const { idToken } = await req.json().catch(() => ({}));
      const uid = await uidDe(idToken, env);
      if (!uid) return json({ error: "sesion" }, 401);
      await env.VINCULOS.delete("chat:" + uid);
      return json({ ok: true });
    }
    return json({ ok: false }, 404);
  }
};

// ================= ANALÍTICA ANÓNIMA CON CONSENTIMIENTO (kit Community16) =================
// Rutas: POST /evento (lo manda analitica.js solo si la persona pulsa «Aceptar») y
//        GET /resumen?dias=14 (solo con la clave ANALITICA_CLAVE; la lee el motor semanal).
// Guarda solo contadores por día en el espacio KV que ya tiene este worker (clave "an:AAAA-MM-DD").
// No guarda IP, ni cookies, ni datos personales, ni el texto que escribe nadie.
const C16_EVENTOS = ["pagina_vista", "registro", "clic_premium", "pago", "registro_abandonado"];
const C16_ORIGENES = ["directo", "buscador", "social", "otro", "interno"];

async function c16Analitica(req, env, url, kv, site) {
  const cors = { "Access-Control-Allow-Origin": site, "Access-Control-Allow-Methods": "POST, GET, OPTIONS", "Access-Control-Allow-Headers": "Content-Type, Authorization" };
  const fin = (txt, status) => new Response(txt, { status, headers: cors });
  if (!kv) return fin("sin almacenamiento", 503);
  if (url.pathname === "/evento" && req.method === "POST") {
    const origen = req.headers.get("Origin") || "";
    if (origen !== site && origen !== site.replace("://", "://www.")) return fin("no", 403);
    let b;
    try { b = JSON.parse((await req.text()).slice(0, 600)); } catch (e) { return fin("mal", 400); }
    if (!b || C16_EVENTOS.indexOf(b.e) < 0) return fin("mal", 400);
    const dia = new Date().toISOString().slice(0, 10), clave = "an:" + dia;
    let d;
    try { d = JSON.parse((await kv.get(clave)) || "{}"); } catch (e) { d = {}; }
    d.e = d.e || {}; d.p = d.p || {}; d.o = d.o || {}; d.c = d.c || {};
    d.e[b.e] = (d.e[b.e] || 0) + 1;
    if (b.e === "pagina_vista") {
      if (/^\/[A-Za-z0-9._~\-\/]{0,119}$/.test(b.p || "") && (d.p[b.p] || Object.keys(d.p).length < 300)) d.p[b.p] = (d.p[b.p] || 0) + 1;
      if (C16_ORIGENES.indexOf(b.o) >= 0) d.o[b.o] = (d.o[b.o] || 0) + 1;
      if (/^social-\d{4}-\d{2}-\d{2}$/.test(b.c || "")) d.c[b.c] = (d.c[b.c] || 0) + 1;
    }
    await kv.put(clave, JSON.stringify(d), { expirationTtl: 60 * 60 * 24 * 400 });
    return fin(null, 204);
  }
  if (url.pathname === "/resumen" && req.method === "GET") {
    if (!env.ANALITICA_CLAVE || req.headers.get("Authorization") !== "Bearer " + env.ANALITICA_CLAVE) return fin("no", 403);
    const n = Math.min(31, Math.max(1, parseInt(url.searchParams.get("dias") || "14", 10) || 14));
    const dias = {};
    for (let i = 0; i < n; i++) {
      const dia = new Date(Date.now() - i * 864e5).toISOString().slice(0, 10);
      const raw = await kv.get("an:" + dia);
      if (!raw) continue;
      let d; try { d = JSON.parse(raw); } catch (e) { continue; }
      dias[dia] = { eventos: d.e || {}, paginas: d.p || {}, origenes: d.o || {}, campanas: d.c || {} };
    }
    return new Response(JSON.stringify({ dias }), { status: 200, headers: { ...cors, "content-type": "application/json" } });
  }
  return fin("no", 404);
}
