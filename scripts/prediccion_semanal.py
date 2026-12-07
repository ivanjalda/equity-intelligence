#!/usr/bin/env python3
"""Predicción semanal: demanda, visitas y altas previstas para la semana siguiente.

Usa SOLO datos reales ya guardados:
  - data/analitica_semanas.json (visitas, registros, clics a Premium, pagos por semana)
  - data/suscriptores.json (altas por semana, si el motor de suscriptores tiene lista conectada)
Método sencillo y explicable: media de las últimas semanas completas más la tendencia (recta por
mínimos cuadrados con 4 o más semanas); el rango es la variación real de esas semanas.
Con menos de 3 semanas completas NO predice nada: lo apunta y no manda ningún aviso.
Escribe data/prediccion_semanal.json y, si hay predicción, manda un resumen a Telegram (una vez por semana).
"""
import datetime
import statistics
import sys

import c16lib as c
from analitica_semanal import semana

MIN_SEMANAS = 3
NOMBRES = {"pagina_vista": "visitas", "registro": "registros", "clic_premium": "clics en Premium", "pago": "pagos"}


def predecir(serie):
    """serie = lista de números de semanas completas (más antigua primero)."""
    n = len(serie)
    if n < MIN_SEMANAS:
        return None
    ult = serie[-6:]
    media = statistics.mean(ult)
    if len(ult) >= 4:
        xs = list(range(len(ult)))
        mx = statistics.mean(xs)
        den = sum((x - mx) ** 2 for x in xs)
        pend = sum((x - mx) * (y - media) for x, y in zip(xs, ult)) / den if den else 0.0
        valor = media + pend * (len(ult) - mx)
    else:
        valor = media
    valor = max(0.0, valor)
    return {"previsto": round(valor), "minimo": min(ult), "maximo": max(ult), "semanas_usadas": len(ult)}


def altas_por_semana():
    h = c.cargar("suscriptores.json", {}).get("historial") or []
    out = {}
    for a, b in zip(h, h[1:]):
        if a.get("total") is not None and b.get("total") is not None:
            out[semana(b["fecha"])] = out.get(semana(b["fecha"]), 0) + max(0, b["total"] - a["total"])
    return out


def main():
    hist = c.cargar("analitica_semanas.json", {"semanas": {}})["semanas"]
    completas = [(k, v) for k, v in sorted(hist.items()) if v.get("completa")]
    pred = {}
    for ev, nombre in NOMBRES.items():
        p = predecir([v.get(ev, 0) for _, v in completas])
        if p:
            pred[nombre] = p
    altas = altas_por_semana()
    if altas:
        p = predecir([altas[k] for k in sorted(altas)][:-1])   # la semana en curso no cuenta
        if p:
            pred["altas de suscriptores"] = p
    paginas = c.cargar("analitica_resumen.json", {}).get("mas_vistas") or []
    sig = semana((c.ahora().date() + datetime.timedelta(days=7)).isoformat())
    salida = {
        "negocio": c.NEGOCIO, "generado": c.ahora().isoformat(timespec="seconds"), "semana_prevista": sig,
        "estado": "con predicción" if pred else "sin datos suficientes",
        "semanas_reales_disponibles": len(completas), "minimo_necesario": MIN_SEMANAS,
        "predicciones": pred, "demanda_mas_vista": paginas[:5],
        "metodo": "media de las últimas semanas + tendencia (4 o más semanas); rango = mínimo y máximo reales",
    }
    c.guardar("prediccion_semanal.json", salida)
    if not pred:
        print("Predicción: faltan datos reales (%d de %d semanas completas). No se avisa." % (len(completas), MIN_SEMANAS))
        return 0
    lineas = ["📈 %s · Previsión para la semana %s" % (c.NEGOCIO, sig), ""]
    for nombre, p in pred.items():
        lineas.append("• %s: unas %d (entre %d y %d, según las últimas %d semanas)" % (
            nombre, p["previsto"], p["minimo"], p["maximo"], p["semanas_usadas"]))
    if paginas:
        lineas += ["", "Lo más visto: " + ", ".join("%s (%d)" % (x["pagina"], x["vistas"]) for x in paginas[:3])]
    lineas += ["", "Es una estimación con datos reales anónimos; no una promesa."]
    c.telegram("\n".join(lineas))
    return 0


if __name__ == "__main__":
    sys.exit(main())
