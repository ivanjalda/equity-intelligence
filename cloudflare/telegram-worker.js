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
//   POST /stripe      Motor 8 · aviso firmado de Stripe → activa o quita Premium en Firestore (planes/<uid>)
//   POST /plan        { idToken } → la web comprueba si el pago ya entró
//
// Motor 8 · ventas y cobros (preparado, apagado hasta la autorización del dueño):
//   STRIPE_WEBHOOK_SECRET  whsec_… del aviso de pago de Stripe (Stripe → Developers → Webhooks → endpoint /stripe)
//   FIREBASE_SA            JSON de una cuenta de servicio de Firebase (solo para escribir planes/<uid>)
//   OWNER_CHAT_ID          chat de Telegram del dueño (aviso de cada venta, baja o cobro fallido)
//   No crea productos ni enlaces de pago: solo escucha avisos firmados. El enlace de pago lo pone la web
//   con ?client_reference_id=<uid> para saber qué cuenta ha pagado.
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
    if (u.pathname === "/stripe") {
      const cuerpo = await req.text();
      if (!(await firmaStripeOk(cuerpo, req.headers.get("Stripe-Signature"), env.STRIPE_WEBHOOK_SECRET))) return json({ ok: false }, 400);
      let ev; try { ev = JSON.parse(cuerpo || "{}"); } catch (e) { return json({ ok: false }, 400); }
      if (ev.id && await env.VINCULOS.get("evt:" + ev.id)) return json({ ok: true, repetido: true });
      const res = await avisoStripe(env, ev);
      if (res === "error-firestore") return json({ ok: false, res }, 500); // Stripe lo reintentará solo
      if (ev.id) await env.VINCULOS.put("evt:" + ev.id, "1", { expirationTtl: 60 * 60 * 24 * 7 });
      return json({ ok: true, res });
    }

    if (u.pathname === "/plan") {
      const { idToken } = await req.json().catch(() => ({}));
      const yo = await cuentaDe(idToken, env);
      if (!yo) return json({ error: "sesion" }, 401);
      // Pago hecho sin client_reference_id pero con el mismo correo: se asigna ahora a esta cuenta.
      const pend = yo.email ? await env.VINCULOS.get("pendiente:" + yo.email.toLowerCase()) : null;
      if (pend) {
        const p = JSON.parse(pend);
        if (await escribirPlan(env, yo.uid, true, p.cliente)) {
          if (p.cliente) await env.VINCULOS.put("cus:" + p.cliente, yo.uid);
          await env.VINCULOS.delete("pendiente:" + yo.email.toLowerCase());
          return json({ ok: true, plan: "premium" });
        }
      }
      return json({ ok: true, plan: (await env.VINCULOS.get("plan:" + yo.uid)) || "free" });
    }
    return json({ ok: false }, 404);
  }
};

/* ---------- Motor 8 · ventas y cobros: avisos firmados de Stripe ---------- */
async function cuentaDe(idToken, env) {
  if (!idToken) return null;
  const r = await fetch("https://identitytoolkit.googleapis.com/v1/accounts:lookup?key=" + env.FIREBASE_KEY, {
    method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify({ idToken })
  });
  if (!r.ok) return null;
  const d = await r.json();
  const x = d.users && d.users[0];
  return x ? { uid: x.localId, email: x.emailVerified ? x.email || null : null } : null;
}
const hex = b => [...new Uint8Array(b)].map(x => x.toString(16).padStart(2, "0")).join("");
async function firmaStripeOk(cuerpo, cabecera, secreto, ahora = Date.now()) {
  if (!cabecera || !secreto) return false;
  const partes = String(cabecera).split(",").map(p => p.trim());
  const t = Number((partes.find(p => p.startsWith("t=")) || "").slice(2));
  const firmas = partes.filter(p => p.startsWith("v1=")).map(p => p.slice(3));
  if (!t || !firmas.length || Math.abs(ahora / 1000 - t) > 300) return false;
  const k = await crypto.subtle.importKey("raw", new TextEncoder().encode(secreto), { name: "HMAC", hash: "SHA-256" }, false, ["sign"]);
  const esperado = hex(await crypto.subtle.sign("HMAC", k, new TextEncoder().encode(t + "." + cuerpo)));
  return firmas.some(f => f.length === esperado.length && [...f].reduce((d, c, i) => d | (c.charCodeAt(0) ^ esperado.charCodeAt(i)), 0) === 0);
}
const b64url = b => btoa(typeof b === "string" ? b : String.fromCharCode(...new Uint8Array(b))).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
async function tokenGoogle(env) {
  const sa = JSON.parse(env.FIREBASE_SA);
  const ahora = Math.floor(Date.now() / 1000);
  const cab = b64url(JSON.stringify({ alg: "RS256", typ: "JWT" }));
  const dat = b64url(JSON.stringify({ iss: sa.client_email, scope: "https://www.googleapis.com/auth/datastore", aud: "https://oauth2.googleapis.com/token", iat: ahora, exp: ahora + 3600 }));
  const pem = sa.private_key.replace(/-----[^-]+-----/g, "").replace(/\s+/g, "");
  const der = Uint8Array.from(atob(pem), c => c.charCodeAt(0));
  const k = await crypto.subtle.importKey("pkcs8", der, { name: "RSASSA-PKCS1-v1_5", hash: "SHA-256" }, false, ["sign"]);
  const firma = b64url(await crypto.subtle.sign("RSASSA-PKCS1-v1_5", k, new TextEncoder().encode(cab + "." + dat)));
  const r = await fetch("https://oauth2.googleapis.com/token", { method: "POST", headers: { "content-type": "application/x-www-form-urlencoded" },
    body: "grant_type=urn%3Aietf%3Aparams%3Aoauth%3Agrant-type%3Ajwt-bearer&assertion=" + cab + "." + dat + "." + firma });
  if (!r.ok) throw new Error("token google " + r.status);
  return { token: (await r.json()).access_token, proyecto: sa.project_id };
}
// Escribe planes/<uid> = { activo, desde/hasta, origen } — el mismo documento que ya lee la web (esPremium).
async function escribirPlan(env, uid, activo, cliente) {
  if (!/^[A-Za-z0-9]{10,64}$/.test(String(uid || ""))) return false;
  if (!env.FIREBASE_SA) return false;
  try {
    const { token, proyecto } = await tokenGoogle(env);
    const campos = { activo: { booleanValue: !!activo }, origen: { stringValue: "stripe" }, actualizado: { timestampValue: new Date().toISOString() } };
    if (cliente) campos.stripeCliente = { stringValue: String(cliente).slice(0, 64) };
    const mask = Object.keys(campos).map(c => "updateMask.fieldPaths=" + c).join("&");
    const r = await fetch(`https://firestore.googleapis.com/v1/projects/${proyecto}/databases/(default)/documents/planes/${uid}?${mask}`, {
      method: "PATCH", headers: { authorization: "Bearer " + token, "content-type": "application/json" }, body: JSON.stringify({ fields: campos })
    });
    if (!r.ok) return false;
    await env.VINCULOS.put("plan:" + uid, activo ? "premium" : "free");
    return true;
  } catch (e) { return false; }
}
const ACTIVO = ["active", "trialing"];
async function avisoStripe(env, ev) {
  const o = (ev.data && ev.data.object) || {};
  const dueño = txt => env.OWNER_CHAT_ID ? enviar(env, env.OWNER_CHAT_ID, txt) : null;
  if (ev.type === "checkout.session.completed") {
    if (o.payment_status && o.payment_status !== "paid" && o.payment_status !== "no_payment_required") return "pendiente";
    const imp = o.amount_total != null ? ` · ${(o.amount_total / 100).toFixed(2)} ${String(o.currency || "").toUpperCase()}` : "";
    const uid = o.client_reference_id;
    if (!uid) {
      const email = ((o.customer_details && o.customer_details.email) || o.customer_email || "").toLowerCase();
      if (!/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(email)) { await dueño("⚠️ Equity Intrinsic: pago recibido sin cuenta ni correo. Revísalo en Stripe."); return "sin-cuenta"; }
      await env.VINCULOS.put("pendiente:" + email, JSON.stringify({ cliente: o.customer || null, fecha: new Date().toISOString() }), { expirationTtl: 60 * 60 * 24 * 60 });
      await dueño(`💰 Equity Intrinsic: ¡nueva venta Premium!${imp} (se activará cuando el cliente entre con su correo)`);
      return "pendiente-de-cuenta";
    }
    if (!(await escribirPlan(env, uid, true, o.customer))) return "error-firestore";
    if (o.customer) await env.VINCULOS.put("cus:" + o.customer, uid);
    await dueño(`💰 Equity Intrinsic: ¡nueva venta Premium!${imp}`);
    const chat = await env.VINCULOS.get("chat:" + uid);
    if (chat) await enviar(env, chat, "⭐ ¡Bienvenido a Equity Intrinsic Premium! Tu plan ya está activo en equityintrinsic.com → Mi espacio. / Welcome to Premium: your plan is active.");
    return "premium";
  }
  if (ev.type === "customer.subscription.updated" || ev.type === "customer.subscription.deleted") {
    const uid = o.customer ? await env.VINCULOS.get("cus:" + o.customer) : null;
    if (!uid) return "cliente-desconocido";
    const activo = ev.type === "customer.subscription.updated" && ACTIVO.includes(o.status);
    const antes = await env.VINCULOS.get("plan:" + uid);
    if (!(await escribirPlan(env, uid, activo, o.customer))) return "error-firestore";
    if (!activo && antes === "premium") await dueño("ℹ️ Equity Intrinsic: una suscripción Premium ha terminado.");
    return activo ? "premium" : "free";
  }
  if (ev.type === "invoice.payment_failed") { await dueño("⚠️ Equity Intrinsic: un cobro de Premium ha fallado. Stripe lo reintentará solo."); return "fallo-avisado"; }
  return "ignorado";
}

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
