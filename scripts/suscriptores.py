#!/usr/bin/env python3
"""Motor de suscriptores (gratis + Premium): cuenta y avisa. No toca precios, Stripe ni pagos.

Lee los totales REALES de las listas de Brevo (secretos BREVO_API_KEY y los de lista de este negocio),
guarda el historial en data/suscriptores.json y avisa a Telegram solo cuando hay altas nuevas.
El número de Premium lo mantiene el motor Premium del negocio (si existe) y aquí solo se enlaza.
Sin Brevo o sin lista configurada: modo seco, no inventa cifras.
"""
import sys

import c16lib as c


def totales():
    clave = c.env("BREVO_API_KEY")
    if not clave:
        return None, "falta BREVO_API_KEY"
    out = {}
    for lang, nombre in c.BREVO_LISTAS.items():
        lid = c.env(nombre)
        if not lid:
            continue
        code, r = c.http("https://api.brevo.com/v3/contacts/lists/%s" % lid, cabeceras={"api-key": clave}, timeout=20)
        if code == 200 and isinstance(r, dict) and "totalSubscribers" in r:
            out[lang] = int(r["totalSubscribers"])
    if not out:
        return None, "no hay ninguna lista de Brevo configurada (%s)" % ", ".join(c.BREVO_LISTAS.values())
    return out, ""


def main():
    datos, motivo = totales()
    s = c.cargar("suscriptores.json", {"historial": []})
    if datos is None:
        s["modo"], s["motivo"] = "seco", motivo
        s["actualizado"] = c.ahora().isoformat(timespec="seconds")
        c.guardar("suscriptores.json", s)
        print("Suscriptores en seco:", motivo)
        return 0
    total = sum(datos.values())
    h = s.setdefault("historial", [])
    anterior = h[-1]["total"] if h else None
    reg = {"fecha": c.hoy(), "total": total, "por_idioma": datos}
    if h and h[-1]["fecha"] == reg["fecha"]:
        h[-1] = reg
    else:
        h.append(reg)
    del h[:-400]
    s.update({"modo": "datos", "motivo": "", "actualizado": c.ahora().isoformat(timespec="seconds"),
              "gratis_total": total, "premium": "lo lleva el motor Premium del negocio"})
    c.guardar("suscriptores.json", s)
    print("Suscriptores:", total, datos)
    if anterior is not None and total > anterior:
        c.telegram("🆕 %s: %d suscriptor%s nuevo%s (total gratis: %d)." % (
            c.NEGOCIO, total - anterior, "" if total - anterior == 1 else "es", "" if total - anterior == 1 else "s", total))
    return 0


if __name__ == "__main__":
    sys.exit(main())
