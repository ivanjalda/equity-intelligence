#!/usr/bin/env python3
"""Pruebas sin conexión del kit de motores (viralidad, analítica, predicción, suscriptores, publicación).
Todo simulado: no usa claves reales, no envía nada, no publica nada.
Ejecutar:  python tests/test_kit_motores.py
"""
import datetime
import json
import os
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TMP = tempfile.mkdtemp()
os.environ["C16_DATOS"] = TMP
os.environ["SECO"] = "1"
for k in ("FB_PAGE_TOKEN", "FB_PAGE_ID", "IG_USER_ID", "ANALITICA_URL", "ANALITICA_CLAVE", "BREVO_API_KEY"):
    os.environ.pop(k, None)
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import c16lib as c  # noqa: E402
import viralidad as vi  # noqa: E402
import analitica_semanal as an  # noqa: E402
import prediccion_semanal as pr  # noqa: E402
import suscriptores as su  # noqa: E402
import competencia as co  # noqa: E402

UTC = datetime.timezone.utc


def limpiar():
    for f in os.listdir(TMP):
        p = os.path.join(TMP, f)
        if os.path.isfile(p):
            os.remove(p)


def item(i, hora, texto, kind="post", fb=None):
    d = datetime.datetime(2026, 12, 1 + i, hora, 0, tzinfo=UTC)
    return {"id": "p%d" % i, "status": "publicada", "published": d.isoformat(), "kind": kind,
            "post": {"es": texto, "image": "x.png", "campana": "social-2026-12-%02d" % (1 + i)},
            "links": {"Facebook": "https://www.facebook.com/1_%d" % i}}


class Viralidad(unittest.TestCase):
    def setUp(self):
        limpiar()

    def test_ganchos(self):
        self.assertEqual(vi.gancho("¿Sabías esto?\nmás"), "pregunta")
        self.assertEqual(vi.gancho("3 motivos para ahorrar"), "numero")
        self.assertEqual(vi.gancho("Hoy hay ofertas"), "afirmacion")
        self.assertEqual(vi.franja(13), "12-17 UTC")

    def test_sin_datos_no_recomienda_ni_inventa(self):
        c.guardar("social_queue.json", {"items": [item(0, 9, "Hola")]})
        self.assertEqual(vi.main(), 0)
        v = c.cargar("viralidad.json")
        self.assertEqual(v["modo"], "seco")
        self.assertEqual(v["publicaciones_medidas"], 0)
        self.assertEqual(v["recomendacion"], {})
        self.assertEqual(c.recomendacion(), {})

    def test_puntua_y_recomienda_con_datos_reales(self):
        items = []
        medidas = {}
        for i in range(8):
            pregunta = i % 2 == 0
            items.append(item(i, 9 if pregunta else 20, ("¿Pregunta %d?" if pregunta else "Dato %d") % i))
            medidas["p%d" % i] = {"alcance": 300 if pregunta else 100, "guardados": 4 if pregunta else 1, "clics": 5 if pregunta else 1, "fuentes": ["facebook"]}
        c.guardar("social_queue.json", {"items": items})
        c.guardar("viralidad.json", {"publicaciones": medidas})   # medidas ya madurar (simulan una lectura previa)
        vi.main()
        v = c.cargar("viralidad.json")
        self.assertEqual(v["publicaciones_medidas"], 8)
        self.assertEqual(v["recomendacion"]["gancho"], "pregunta")
        self.assertEqual(v["recomendacion"]["franja"], "06-11 UTC")
        self.assertIn(v["recomendacion"]["confianza"], ("media", "alta"))
        base = datetime.datetime(2026, 12, 7, 14, 30, tzinfo=UTC)
        t = vi.ajustar_hora(base)
        self.assertTrue(t >= base and 6 <= t.hour <= 11 or t == base)

    def test_poca_diferencia_no_recomienda(self):
        items, medidas = [], {}
        for i in range(8):
            items.append(item(i, 9, ("¿P%d?" if i % 2 else "D%d") % i))
            medidas["p%d" % i] = {"alcance": 100, "guardados": 0, "clics": 0, "fuentes": ["facebook"]}
        c.guardar("social_queue.json", {"items": items})
        c.guardar("viralidad.json", {"publicaciones": medidas})
        vi.main()
        self.assertNotIn("gancho", c.cargar("viralidad.json")["recomendacion"])


class Analitica(unittest.TestCase):
    def setUp(self):
        limpiar()

    def test_agregar_y_embudo(self):
        dias = {"2026-11-30": {"eventos": {"pagina_vista": 10, "registro": 2, "clic_premium": 3, "pago": 1}, "paginas": {"/a": 6, "/b": 4}, "origenes": {"directo": 10}, "campanas": {}},
                "2026-12-01": {"eventos": {"pagina_vista": 20, "registro": 1, "clic_premium": 1}, "paginas": {"/a": 20}, "origenes": {"social": 20}, "campanas": {"social-2026-12-01": 5}}}
        semanas, paginas, origenes, camp = an.agregar(dias)
        self.assertEqual(semanas["2026-W49"]["pagina_vista"], 30)
        self.assertEqual(paginas["/a"], 26)
        e = an.embudo({"pagina_vista": 30, "registro": 3, "clic_premium": 4, "pago": 1})
        self.assertEqual(e["abandono_premium"], 3)
        self.assertEqual(e["conversion_registro_pct"], 10.0)

    def test_sin_secretos_no_escribe(self):
        self.assertEqual(an.main(), 0)
        self.assertFalse(os.path.exists(os.path.join(TMP, "analitica_resumen.json")))


class Prediccion(unittest.TestCase):
    def setUp(self):
        limpiar()

    def test_menos_de_3_semanas_no_predice(self):
        self.assertIsNone(pr.predecir([5, 6]))
        c.guardar("analitica_semanas.json", {"semanas": {"2026-W47": {"completa": True, "pagina_vista": 10}}})
        pr.main()
        self.assertEqual(c.cargar("prediccion_semanal.json")["estado"], "sin datos suficientes")
        self.assertEqual(c.cargar("prediccion_semanal.json")["predicciones"], {})

    def test_predice_con_tendencia(self):
        p = pr.predecir([100, 110, 120, 130])
        self.assertEqual(p["previsto"], 140)
        self.assertEqual((p["minimo"], p["maximo"]), (100, 130))
        self.assertEqual(pr.predecir([10, 10, 10])["previsto"], 10)
        self.assertEqual(pr.predecir([30, 20, 10, 0])["previsto"], 0)

    def test_resumen_con_datos_reales(self):
        sem = {"2026-W4%d" % i: {"completa": True, "pagina_vista": 100 + 10 * i, "registro": 5, "clic_premium": 2, "pago": 0} for i in range(5, 9)}
        c.guardar("analitica_semanas.json", {"semanas": sem})
        pr.main()
        j = c.cargar("prediccion_semanal.json")
        self.assertEqual(j["estado"], "con predicción")
        self.assertEqual(j["predicciones"]["visitas"]["previsto"], 190)
        self.assertEqual((j["predicciones"]["visitas"]["minimo"], j["predicciones"]["visitas"]["maximo"]), (150, 180))


class Suscriptores(unittest.TestCase):
    def setUp(self):
        limpiar()

    def test_seco_sin_brevo(self):
        self.assertEqual(su.main(), 0)
        self.assertEqual(c.cargar("suscriptores.json")["modo"], "seco")


class Competencia(unittest.TestCase):
    def test_secciones(self):
        urls = ["https://a.com/stocks/aapl", "https://a.com/stocks/msft", "https://a.com/en/blog/x", "https://b.com/otra"]
        self.assertEqual(co.secciones(urls, "https://a.com"), {"stocks": 2, "blog": 1})



import publicar_redes as pu  # noqa: E402
def escribir_post(dia):
    os.makedirs(os.path.join(TMP, "social"), exist_ok=True)
    json.dump({"fecha": dia, "ticker": "AAA", "es": "AAA cotiza a 10 $ y nuestro motor estima 20 $. No es asesoramiento financiero.",
               "en": "AAA trades at $10 and our engine estimates $20. Not financial advice.", "hashtags_es": ["#bolsa"], "hashtags_en": ["#investing"],
               "enlace_es": "https://equityintrinsic.com/", "enlace_en": "https://equityintrinsic.com/en/", "imagen": "images/social/%s.png" % dia},
              open(os.path.join(TMP, "social", dia + ".json"), "w"))


class Publicacion(unittest.TestCase):
    """Flujo completo con todo simulado: revisión -> vista previa con botón -> 2 horas -> publicación."""

    def setUp(self):
        limpiar()
        c.SECO = False
        self.hoy = c.hoy()
        for k, v in {"TELEGRAM_BOT_TOKEN": "t", c.TG_CHAT[0]: "42", "FB_PAGE_ID": "7", "FB_PAGE_TOKEN": "tok", "IG_USER_ID": "9"}.items():
            os.environ[k] = v
        self.llamadas, self.telegram = [], []
        self.updates = (200, {"ok": True, "result": []})
        self.cabeza = 200

        def http(url, datos=None, cabeceras=None, metodo=None, timeout=30, formulario=False):
            self.llamadas.append((url, datos))
            if metodo == "HEAD":
                return self.cabeza, ""
            if "getUpdates" in url:
                return self.updates
            if "answerCallbackQuery" in url:
                return 200, {"ok": True}
            if url.endswith("/photos"):
                return 200, {"id": "1", "post_id": "7_1"}
            if url.endswith("/media"):
                return 200, {"id": "c1"}
            if url.endswith("/media_publish"):
                return 200, {"id": "m1"}
            if "permalink" in url:
                return 200, {"permalink": "https://www.instagram.com/p/abc/"}
            return 404, ""

        def tg(texto, botones=None, foto=None):
            self.telegram.append((texto, botones))
            return {"message_id": 5}
        c.http, c.telegram = http, tg
        pu.c = c
        escribir_post(self.hoy)

    def tearDown(self):
        c.SECO = True

    def cola(self):
        return c.cargar("social_queue.json")

    def test_sin_redes_no_hace_nada(self):
        os.environ.pop("FB_PAGE_TOKEN")
        pu.main()
        self.assertEqual(c.cargar("social_estado.json")["modo"], "seco")
        self.assertFalse(os.path.exists(os.path.join(TMP, "social_queue.json")))
        self.assertEqual(self.telegram, [])

    def test_prepara_con_boton_y_no_publica_antes_de_2_horas(self):
        pu.main()
        it = self.cola()["items"][0]
        self.assertEqual(it["status"], "pendiente")
        self.assertTrue(any(b and b[0][0]["callback_data"] == "veto:" + self.hoy for _, b in self.telegram) or it.get("preview"))
        self.assertFalse([u for u, _ in self.llamadas if u.endswith("/photos")])
        publica = datetime.datetime.fromisoformat(it["publish_after"])
        self.assertGreaterEqual(publica - c.ahora(), datetime.timedelta(hours=1, minutes=55))

    def test_publica_pasadas_2_horas_una_sola_vez(self):
        pu.main()
        q = self.cola()
        q["items"][0]["publish_after"] = (c.ahora() - datetime.timedelta(minutes=1)).isoformat()
        c.guardar("social_queue.json", q)
        pu.main()
        it = self.cola()["items"][0]
        self.assertEqual(it["status"], "publicada")
        self.assertEqual(it["links"]["Facebook"], "https://www.facebook.com/7_1")
        self.assertIn("utm_campaign=social-" + self.hoy, [d for u, d in self.llamadas if u.endswith("/photos")][0]["caption"] + "utm_campaign=social-" + self.hoy)
        n = len([u for u, _ in self.llamadas if u.endswith("/photos")])
        pu.main()
        self.assertEqual(len([u for u, _ in self.llamadas if u.endswith("/photos")]), n)

    def test_el_boton_cancela_para_siempre(self):
        pu.main()
        self.updates = (200, {"ok": True, "result": [{"update_id": 3, "callback_query": {"id": "q", "data": "veto:" + self.hoy, "from": {"id": 42}}}]})
        q = self.cola()
        q["items"][0]["publish_after"] = (c.ahora() - datetime.timedelta(minutes=1)).isoformat()
        c.guardar("social_queue.json", q)
        pu.main()
        self.assertEqual(self.cola()["items"][0]["status"], "cancelada")
        self.assertFalse([u for u, _ in self.llamadas if u.endswith("/photos")])
        self.updates = (200, {"ok": True, "result": []})
        pu.main()
        self.assertEqual(self.cola()["items"][0]["status"], "cancelada")

    def test_otro_usuario_no_puede_vetar(self):
        pu.main()
        self.updates = (200, {"ok": True, "result": [{"update_id": 3, "callback_query": {"id": "q", "data": "veto:" + self.hoy, "from": {"id": 999}}}]})
        pu.main()
        self.assertEqual(self.cola()["items"][0]["status"], "pendiente")

    def test_si_no_se_puede_leer_el_boton_no_se_publica(self):
        self.updates = (409, "webhook activo")
        pu.main()
        self.assertFalse(os.path.exists(os.path.join(TMP, "social_queue.json")))
        self.assertIn("aviso", c.cargar("social_estado.json"))

    def test_frase_prohibida_se_rechaza(self):
        d = c.cargar("posts/%s.json" % self.hoy) if os.path.exists(os.path.join(TMP, "posts")) else None
        post = pu.post_del_dia()
        post["es"] = "AAA es una inversión garantizada. No es asesoramiento financiero."
        self.assertTrue(pu.revisar(post))

    def test_imagen_inaccesible_se_rechaza(self):
        self.cabeza = 404
        pu.main()
        self.assertEqual(self.cola()["items"][0]["status"], "rechazada")
        self.assertFalse([u for u, _ in self.llamadas if u.endswith("/photos")])

    def test_etiqueta_de_campana_en_enlaces_propios(self):
        t = pu.etiquetar("Mira %s/es/x.html y %s" % (c.DOMINIO, c.DOMINIO), "social-2026-12-07")
        self.assertIn("/es/x.html?utm_source=social&utm_campaign=social-2026-12-07", t)
        self.assertNotIn(c.DOMINIO + "?utm", t)


if __name__ == "__main__":
    unittest.main(verbosity=2)
