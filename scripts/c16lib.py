#!/usr/bin/env python3
"""Utilidades comunes de los motores del kit (viralidad, analítica, predicción, competencia,
suscriptores, publicación con veto). Solo biblioteca estándar de Python.

Reglas que cumple todo el kit:
  - Nunca inventa cifras: si no hay datos reales, lo dice y no escribe números.
  - Nunca toca precios, Stripe ni pagos.
  - Con SECO=1 no envía nada fuera (ni Telegram ni redes): solo cuenta lo que haría.
"""
import datetime
import json
import os
import urllib.error
import urllib.parse
import urllib.request

NEGOCIO = "Equity Intrinsic"
SITIO = "https://equityintrinsic.com"                      # sin barra final
DOMINIO = SITIO.split("//", 1)[-1]
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATOS = os.environ.get("C16_DATOS") or os.path.join(RAIZ, "data")
TG_TOKEN = ("TELEGRAM_BOT_TOKEN",)
TG_CHAT = ("TELEGRAM_CHAT_ID",)                    # nombres de secretos posibles del chat del dueño
BREVO_LISTAS = {"es": "BREVO_LIST_ID", "en": "BREVO_LIST_ID_EN"}                 # {"es": "NOMBRE_SECRETO", "en": "NOMBRE_SECRETO"}
POLITICA = "/cookies.html"               # página de cookies/privacidad ("" si no existe)
FRASES_PROHIBIDAS = ["garantizad", "guaranteed", "sin riesgo", "risk-free", "risk free", "rentabilidad segura", "retorno asegurado", "assured return", "no puedes perder", "you cannot lose", "te hará rico", "will make you rich"]       # revisión previa de textos de redes
AVISO_OBLIGATORIO = ("no es asesoramiento", "not financial advice")            # (es, en) o None
GANCHO_PREGUNTA = {"es": "¿Cotiza por debajo de su valor estimado?", "en": "Is it trading below its estimated value?"}             # {"es": "...", "en": "..."} o {}
SECO = os.environ.get("SECO", "").strip().lower() in ("1", "true", "si", "sí", "yes")


def ahora():
    return datetime.datetime.now(datetime.timezone.utc)


def hoy():
    return ahora().date().isoformat()


def env(*nombres):
    for n in nombres:
        v = os.environ.get(n, "").strip()
        if v:
            return v
    return ""


def ruta(nombre):
    return os.path.join(DATOS, nombre)


def cargar(nombre, defecto=None):
    try:
        with open(ruta(nombre), encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {} if defecto is None else defecto


def guardar(nombre, obj):
    """Escribe el JSON solo si cambia algo más que la hora (evita commits vacíos cada día/hora)."""
    ruido = ("generado", "actualizado")
    try:
        with open(ruta(nombre), encoding="utf-8") as f:
            antes = json.load(f)
        if isinstance(antes, dict) and isinstance(obj, dict) and \
                {k: v for k, v in antes.items() if k not in ruido} == {k: v for k, v in obj.items() if k not in ruido}:
            return False
    except (OSError, ValueError):
        pass
    os.makedirs(os.path.dirname(ruta(nombre)), exist_ok=True)
    with open(ruta(nombre), "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=1, sort_keys=True)
        f.write("\n")
    return True


def http(url, datos=None, cabeceras=None, metodo=None, timeout=30, formulario=False):
    """Devuelve (codigo, objeto_json_o_texto). Nunca lanza excepciones."""
    cab = {"User-Agent": "Mozilla/5.0 (%s kit)" % NEGOCIO}
    cab.update(cabeceras or {})
    cuerpo = None
    if datos is not None:
        if formulario:
            cuerpo = urllib.parse.urlencode(datos).encode()
            cab.setdefault("Content-Type", "application/x-www-form-urlencoded")
        else:
            cuerpo = json.dumps(datos).encode()
            cab.setdefault("Content-Type", "application/json")
    req = urllib.request.Request(url, data=cuerpo, headers=cab, method=metodo or ("POST" if cuerpo else "GET"))
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            txt = r.read().decode("utf-8", "replace")
            code = r.status
    except urllib.error.HTTPError as e:
        txt, code = e.read().decode("utf-8", "replace"), e.code
    except Exception as e:  # noqa: BLE001
        return 0, str(e)[:200]
    try:
        return code, json.loads(txt)
    except ValueError:
        return code, txt


def telegram_listo():
    return bool(env(*TG_TOKEN) and env(*TG_CHAT))


def telegram(texto, botones=None, foto=None):
    """Aviso al dueño. Con SECO=1 solo lo muestra. Devuelve el resultado de Telegram o None."""
    if SECO:
        print("[seco] Telegram:", texto[:300].replace("\n", " | "))
        return {"seco": True}
    if not telegram_listo():
        print("Sin Telegram configurado: aviso no enviado.")
        return None
    tok, chat = env(*TG_TOKEN), env(*TG_CHAT)
    datos = {"chat_id": chat}
    if botones:
        datos["reply_markup"] = {"inline_keyboard": botones}
    if foto:
        datos.update({"photo": foto, "caption": texto[:1000]})
        code, r = http("https://api.telegram.org/bot%s/sendPhoto" % tok, datos)
        if code == 200 and isinstance(r, dict) and r.get("ok"):
            return r.get("result")
    datos.pop("photo", None)
    datos.pop("caption", None)
    datos["text"] = texto[:4000]
    datos["disable_web_page_preview"] = True
    code, r = http("https://api.telegram.org/bot%s/sendMessage" % tok, datos)
    if code == 200 and isinstance(r, dict) and r.get("ok"):
        return r.get("result")
    print("Telegram no aceptó el aviso:", code, str(r)[:120])
    return None


def recomendacion():
    """Lo que ha aprendido el motor de viralidad (vacío si aún no hay datos suficientes)."""
    return (cargar("viralidad.json", {}).get("recomendacion")) or {}


def explorar_hoy(cada=3):
    """Una de cada N jornadas (cada) se prueba otra cosa para seguir aprendiendo."""
    return ahora().date().toordinal() % cada == 0
