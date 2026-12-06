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
