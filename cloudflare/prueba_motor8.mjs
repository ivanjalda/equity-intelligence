// Prueba en seco del Motor 8 (ventas y cobros): KV, Telegram, Firebase y Google simulados. No se envía nada real.
// Ejecutar: node cloudflare/prueba_motor8.mjs
import w from "./telegram-worker.js";
const kv = new Map();
const VINCULOS = { get: async k => kv.get(k) ?? null, put: async (k, v) => { kv.set(k, v); }, delete: async k => { kv.delete(k); },
  list: async ({ prefix }) => ({ keys: [...kv.keys()].filter(k => k.startsWith(prefix)).map(name => ({ name })) }) };
const tg = [], firestore = [];
let firestoreFalla = false, asercion = null;
globalThis.fetch = async (url, op = {}) => {
  url = String(url);
  if (url.includes("api.telegram.org")) { tg.push(JSON.parse(op.body)); return new Response('{"ok":true}'); }
  if (url.includes("identitytoolkit")) {
    const t = JSON.parse(op.body).idToken;
    if (t === "tok-ana") return new Response(JSON.stringify({ users: [{ localId: "UidAna000000001", email: "ana@example.com", emailVerified: true }] }));
    return new Response("{}", { status: 400 });
  }
  if (url.startsWith("https://oauth2.googleapis.com/token")) { asercion = new URLSearchParams(op.body).get("assertion"); return new Response('{"access_token":"ya29.prueba"}'); }
  if (url.startsWith("https://firestore.googleapis.com/")) {
    if (firestoreFalla) return new Response("{}", { status: 503 });
    firestore.push({ url, auth: op.headers.authorization, body: JSON.parse(op.body) }); return new Response("{}");
  }
  throw new Error("red no permitida en la prueba: " + url);
};
const par = await crypto.subtle.generateKey({ name: "RSASSA-PKCS1-v1_5", modulusLength: 2048, publicExponent: new Uint8Array([1, 0, 1]), hash: "SHA-256" }, true, ["sign", "verify"]);
const pk = Buffer.from(await crypto.subtle.exportKey("pkcs8", par.privateKey)).toString("base64");
const env = { VINCULOS, BOT_TOKEN: "x", FIREBASE_KEY: "k", OWNER_CHAT_ID: "999", STRIPE_WEBHOOK_SECRET: "whsec_prueba",
  FIREBASE_SA: JSON.stringify({ client_email: "motor8@equity.iam.gserviceaccount.com", project_id: "equity-intelligence-f02ac", private_key: `-----BEGIN PRIVATE KEY-----\n${pk}\n-----END PRIVATE KEY-----\n` }) };
const ok = (c, m) => { if (!c) { console.error("FALLO:", m); process.exit(1); } console.log("OK ·", m); };
const firmar = async (cuerpo, secreto = "whsec_prueba", t = Math.floor(Date.now() / 1000)) => {
  const k = await crypto.subtle.importKey("raw", new TextEncoder().encode(secreto), { name: "HMAC", hash: "SHA-256" }, false, ["sign"]);
  const f = Buffer.from(await crypto.subtle.sign("HMAC", k, new TextEncoder().encode(t + "." + cuerpo))).toString("hex");
  return `t=${t},v1=${f}`;
};
const stripe = async (ev, firma) => { const c = JSON.stringify(ev); return w.fetch(new Request("https://w.dev/stripe", { method: "POST", body: c, headers: { "Stripe-Signature": firma ?? await firmar(c) } }), env); };
const post = (p, b) => w.fetch(new Request("https://w.dev" + p, { method: "POST", body: JSON.stringify(b) }), env);

const pago = { id: "evt_1", type: "checkout.session.completed", data: { object: { id: "cs_1", mode: "subscription", customer: "cus_1", client_reference_id: "UidAna000000001", payment_status: "paid", amount_total: 500, currency: "eur" } } };
ok((await stripe(pago, "t=1,v1=falsa")).status === 400, "rechaza firma falsa");
ok((await stripe(pago, await firmar(JSON.stringify(pago), "otro"))).status === 400, "rechaza secreto equivocado");
ok((await stripe(pago, await firmar(JSON.stringify(pago), "whsec_prueba", Math.floor(Date.now() / 1000) - 900))).status === 400, "rechaza aviso caducado");
ok(firestore.length === 0, "nada escrito con avisos falsos");
kv.set("chat:UidAna000000001", "42");
let r = await (await stripe(pago)).json();
ok(r.res === "premium", "pago con cuenta → Premium");
ok(firestore[0].url.includes("/projects/equity-intelligence-f02ac/databases/(default)/documents/planes/UidAna000000001"), "escribe planes/<uid>, el documento que lee la web");
ok(firestore[0].body.fields.activo.booleanValue === true && firestore[0].auth === "Bearer ya29.prueba", "activo=true con la cuenta de servicio");
{ const [a, b, c] = asercion.split("."); const firma = Buffer.from(c.replace(/-/g, "+").replace(/_/g, "/"), "base64");
  ok(await crypto.subtle.verify("RSASSA-PKCS1-v1_5", par.publicKey, firma, new TextEncoder().encode(a + "." + b)), "la firma RS256 de la cuenta de servicio es válida");
  ok(JSON.parse(Buffer.from(b, "base64")).scope === "https://www.googleapis.com/auth/datastore", "permiso solo de base de datos"); }
ok(tg.some(m => m.chat_id === "999" && /nueva venta Premium! · 5.00 EUR/.test(m.text)), "avisa al dueño con el importe");
ok(tg.some(m => m.chat_id === "42" && /Bienvenido/.test(m.text)), "bienvenida por su Telegram personal");
r = await (await stripe(pago)).json();
ok(r.repetido === true && firestore.length === 1, "el mismo aviso no cuenta dos veces");
r = await (await stripe({ id: "evt_2", type: "customer.subscription.deleted", data: { object: { customer: "cus_1", status: "canceled" } } })).json();
ok(r.res === "free" && firestore[1].body.fields.activo.booleanValue === false, "baja → vuelve a gratis");
ok(tg.some(m => /ha terminado/.test(m.text)), "avisa al dueño de la baja");
r = await (await stripe({ id: "evt_3", type: "customer.subscription.updated", data: { object: { customer: "cus_1", status: "active" } } })).json();
ok(r.res === "premium", "renovación activa → Premium");
r = await (await stripe({ id: "evt_4", type: "invoice.payment_failed", data: { object: { customer: "cus_1" } } })).json();
ok(r.res === "fallo-avisado" && tg.some(m => /ha fallado/.test(m.text)), "cobro fallido avisado");
// Pago sin cuenta (enlace abierto fuera de la web): queda pendiente hasta que entre con el mismo correo
const suelto = { id: "evt_5", type: "checkout.session.completed", data: { object: { customer: "cus_2", payment_status: "paid", customer_details: { email: "Ana@Example.com" } } } };
r = await (await stripe(suelto)).json();
ok(r.res === "pendiente-de-cuenta" && kv.has("pendiente:ana@example.com"), "pago sin cuenta queda pendiente por correo");
const n = firestore.length;
r = await (await post("/plan", { idToken: "tok-ana" })).json();
ok(r.plan === "premium" && firestore.length === n + 1 && !kv.has("pendiente:ana@example.com") && kv.get("cus:cus_2") === "UidAna000000001", "al entrar con ese correo se activa en su cuenta");
ok((await post("/plan", { idToken: "malo" })).status === 401, "/plan exige sesión");
// Si Firestore falla, Stripe debe reintentar (500) y el aviso no se marca como atendido
firestoreFalla = true;
const otro = { ...pago, id: "evt_6" };
ok((await stripe(otro)).status === 500 && !kv.has("evt:evt_6"), "si Firestore falla, Stripe lo reintenta");
firestoreFalla = false;
ok((await (await stripe(otro)).json()).res === "premium", "el reintento funciona");
// Sin credenciales (estado actual): no rompe el resto del worker
delete env.FIREBASE_SA;
ok((await stripe({ ...pago, id: "evt_7" })).status === 500, "sin FIREBASE_SA no activa nada y Stripe reintentará");
ok((await post("/codigo", { idToken: "malo" })).status === 401, "las rutas de Telegram siguen igual");
console.log("Motor 8: todas las pruebas en seco correctas.");
