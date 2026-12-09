# Motores de Equity Intrinsic

<!-- motores80:inicio -->
## Camino a 80 motores: catálogo del Equipo Atalaya (Equity Intrinsic)

Informa a ALTAIR con `INFORME_AL_DIRECTOR.md` cada día. Todo se ejecuta en `motores80/ejecutar.py` (un solo flujo diario, hilos en paralelo).

- Motores reales ya existentes: **24**
- Motores nuevos (`motores80/`): **78** (de ellos de ventas/captación: **36**)
- **Total: 102**

### Motores que ya existían (se mantienen)

| Motor | Qué hace | Archivo | Cuándo | Estado |
|---|---|---|---|---|
| Motor principal | Valoración diaria con datos de mercado | `scripts/engine.py` | martes a sábado | existente, en servicio |
| Datos de mercado | Actualiza precios y fundamentales | `scripts/update_market_data.py` | diario | existente, en servicio |
| Mercado amplio | Valoración semanal de miles de acciones | `scripts/broad.py` | domingos | existente, en servicio |
| Grandes fondos 13F | Lee informes 13F de la SEC | `scripts/funds.py` | lunes | existente, en servicio |
| Compras de directivos | Formulario 4 de la SEC | `scripts/insiders.py` | martes a sábado | existente, en servicio |
| Bonos, índices y materias primas | Datos macro reales | `scripts/macro.py` | diario | existente, en servicio |
| Noticias de mercado | Titulares públicos por RSS | `scripts/news.py` | cada 3 h | existente, en servicio |
| Mesa de las Leyendas | Carteras de grandes inversores | `scripts/legends_table.py` | diario | existente, en servicio |
| Páginas por empresa | Páginas SEO con datos reales | `scripts/paginas_seo.py` | lunes | existente, en servicio |
| Prueba de acierto | Compara valoraciones pasadas con el precio real | `scripts/backtest.py` | mensual | existente, en servicio |
| Revisión automática | Audita datos y cálculos | `scripts/auditoria.py` | martes a sábado | existente, en servicio |
| Mantenimiento | Revisa y arregla la web y motores | `scripts/mantenimiento.py` | cada 6 h | existente, en servicio |
| Mejora diaria | Mejora la web y avisa a buscadores | `scripts/mejora_diaria.py` | diario | existente, en servicio |
| Vigilante de enlaces | Abre cada URL del sitemap | `scripts/enlaces.py` | diario | existente, en servicio |
| Resumen diario por correo | Correo diario a suscriptores | `scripts/correo.py` | martes a sábado | existente, en servicio |
| Publicación en redes con veto | Publica tras 2 h sin veto | `scripts/publicar_redes.py` | cada hora | existente, en servicio |
| Viralidad | Mide qué publicaciones funcionan | `scripts/viralidad.py` | diario | existente, en servicio |
| Suscriptores | Cuenta gratis y Premium | `scripts/suscriptores.py` | diario | existente, en servicio |
| Analítica semanal | Resumen anónimo de visitas | `scripts/analitica_semanal.py` | semanal | existente, en servicio |
| Competencia | Aprende de fuentes públicas | `scripts/competencia.py` | semanal | existente, en servicio |
| Predicción semanal | Demanda y altas previstas | `scripts/prediccion_semanal.py` | lunes | existente, en servicio |
| Tesorería de prueba | Cartera con dinero ficticio | `scripts/tesoreria.py` | diario | existente, en servicio |
| Asistente virtual | Conocimiento del asistente Valia | `asistente/motor.py` | diario | existente, en servicio |
| Director para YARVIS | Informa del estado a YARVIS | `yarvis/director.py` | cada 3 h | existente, en servicio |

### Motores nuevos

| Id | Motor | Área | Ventas | Qué hace | Fuente | Frecuencia | Último estado |
|---|---|---|---|---|---|---|---|
| `q01_enlaces_internos_rotos` | Enlaces internos rotos | tecnica |  | Comprueba que cada enlace interno de cada página apunte a un archivo que existe. | archivos del repositorio | diaria | ok |
| `q02_imagenes_alt` | Texto alternativo de imágenes | accesibilidad |  | Rellena en vivo el alt de las imágenes que no lo tienen usando el nombre del archivo o el título de la página. | archivos del repositorio | diaria | ok |
| `q03_meta_descripcion` | Meta descripciones | seo |  | Añade en vivo una meta descripción a las páginas que no tienen y lista las demasiado cortas o largas. | archivos del repositorio | diaria | ok |
| `q04_titulos_duplicados` | Títulos duplicados | seo |  | Encuentra páginas indexables con el mismo título. | archivos del repositorio | diaria | ok |
| `q05_estructura_h1` | Estructura de encabezados | seo |  | Cada página debe tener un solo h1 y no saltarse niveles. | archivos del repositorio | diaria | ok |
| `q06_canonical_hreflang` | Canonical y hreflang | seo |  | Comprueba canonical propio, hreflang recíproco y que las URL usen el dominio de la marca. | archivos del repositorio | diaria | ok |
| `q07_jsonld_validez` | Validez del JSON-LD | seo |  | Lee cada bloque JSON-LD y marca los que no son JSON válido o no tienen @type. | archivos del repositorio | diaria | ok |
| `q08_sitemap_cobertura` | Cobertura del mapa del sitio | seo |  | Compara las páginas indexables con las del sitemap.xml y lista las que faltan (propuesta; el sitemap lo regenera su motor). | archivos del repositorio | diaria | ok |
| `q09_robots_noindex` | Robots y noindex | seo |  | Revisa robots.txt (sitemap declarado, nada bloqueado por error) y páginas con noindex. | archivos del repositorio | diaria | ok |
| `q10_peso_paginas` | Peso de las páginas | rendimiento |  | Mide el tamaño del HTML y detecta CSS/JS incrustados enormes. | archivos del repositorio | diaria | ok |
| `q11_imagenes_pesadas` | Imágenes pesadas | rendimiento |  | Lista las imágenes de más de 300 KB y las que podrían ser WebP. | archivos del repositorio | diaria | ok |
| `q12_bloqueo_render` | Scripts que frenan la carga | rendimiento |  | Cuenta scripts externos sin defer/async dentro del head. | archivos del repositorio | diaria | ok |
| `q13_ancho_completo` | Regla de ancho completo | diseno |  | Busca en los CSS y estilos incrustados límites de ancho (max-width fijo) en contenedores principales; la regla del dueño es ocupar toda la pantalla. | archivos del repositorio | diaria | ok |
| `q14_accesibilidad` | Accesibilidad básica | accesibilidad |  | Comprueba lang, botones sin nombre y campos sin etiqueta. | archivos del repositorio | diaria | ok |
| `q15_legibilidad` | Legibilidad | contenido |  | Longitud media de frase por página; marca las de más de 28 palabras. | archivos del repositorio | diaria | ok |
| `q16_contenido_fresco` | Contenido que envejece | contenido |  | Lista las páginas de contenido sin cambios en más de 180 días para refrescarlas. | archivos del repositorio | diaria | ok |
| `q17_contenido_delgado` | Contenido escaso | contenido |  | Páginas indexables con menos de 250 palabras de texto. | archivos del repositorio | diaria | ok |
| `q18_contenido_duplicado` | Contenido duplicado | contenido |  | Detecta pares de páginas con más del 85 % de frases iguales (huellas de 5 palabras). | archivos del repositorio | diaria | ok |
| `q19_canibalizacion` | Canibalización de palabras clave | seo |  | Páginas distintas que compiten por el mismo h1. | archivos del repositorio | diaria | ok |
| `q20_paridad_bilingue` | Paridad español-inglés | contenido |  | Comprueba que cada página tenga su pareja en el otro idioma (hreflang o carpeta en/). | archivos del repositorio | diaria | ok |
| `q21_correo_marca` | Correo de contacto de la marca | legal |  | Verifica que la web solo muestre el correo propio de la marca y no el personal del dueño. | archivos del repositorio | diaria | ok |
| `q22_legal_avisos` | Páginas legales y avisos | legal |  | Comprueba privacidad, términos/aviso legal, cookies y los avisos propios del sector (no es asesoramiento, no sustituye al médico...). | archivos del repositorio | diaria | ok |
| `q23_secretos_escaneo` | Búsqueda de claves filtradas | seguridad |  | Escanea todo el repositorio público buscando llaves, tokens y claves privadas (nunca imprime el valor). | archivos del repositorio | diaria | ok |
| `q24_workflows_salud` | Salud de las automatizaciones | fiabilidad |  | Mira las últimas ejecuciones de GitHub Actions y cuenta los fallos por automatización. | API de GitHub Actions | diaria | ok |
| `q25_cron_deriva` | Horarios que no se cumplen | fiabilidad |  | Compara las automatizaciones programadas con su última ejecución para ver cuáles no arrancan a su hora. | API de GitHub Actions | diaria | ok |
| `q26_minutos_actions` | Minutos de ejecución al día | coste |  | Suma la duración de las ejecuciones de las últimas 24 h (repositorio público: gratis, pero se vigila). | API de GitHub Actions | diaria | ok |
| `q27_tamano_repo` | Tamaño del repositorio | coste |  | Detecta los archivos más grandes y el tamaño total para no acercarse a los límites de GitHub Pages (1 GB). | archivos del repositorio | diaria | ok |
| `q28_terceros` | Scripts y recursos de terceros | seguridad |  | Lista los dominios externos que cargan scripts o estilos (privacidad y velocidad). | archivos del repositorio | diaria | ok |
| `q29_contenido_mixto` | Recursos http inseguros | seguridad |  | Busca src/href con http:// (contenido mixto) en las páginas. | archivos del repositorio | diaria | ok |
| `q30_sitio_vivo` | Sitio en vivo y certificado | fiabilidad |  | Comprueba que la portada responda, el tiempo de carga y los días que quedan del certificado HTTPS. | web pública | diaria | ok |
| `q31_json_validez` | Archivos de datos válidos | fiabilidad |  | Abre todos los JSON de data/ y lista los que no se pueden leer. | archivos del repositorio | diaria | ok |
| `q32_pwa_manifest` | App instalable (manifest) | tecnica |  | Comprueba que el manifest y los iconos existan y estén enlazados. | archivos del repositorio | diaria | ok |
| `q33_widgets_presentes` | Asistente y analítica en cada página | comunidad |  | Comprueba que las páginas principales carguen el asistente virtual y la analítica propia. | archivos del repositorio | diaria | ok |
| `q34_enlaces_externos` | Enlaces externos rotos | fiabilidad |  | Comprueba con internet 30 enlaces externos cada día, en rotación, con espera entre peticiones. | web pública (30 por día en rotación) | diaria | aviso |
| `q35_velocidad_pagespeed` | Velocidad medida por Google | rendimiento |  | Pide a PageSpeed Insights la nota móvil de la portada y de una página rotativa. | API gratuita PageSpeed | semanal | sin ejecutar |
| `q36_cadena_ia` | Cadena de IA gratuita | ia |  | Comprueba qué llaves de IA gratuitas existen (sin mostrarlas) para que los borradores no se queden sin respaldo. | archivos del repositorio | diaria | aviso |
| `q37_ortografia_basica` | Ortografía básica | contenido |  | Palabras repetidas seguidas, dobles espacios y espacio antes de signos en los textos. | archivos del repositorio | diaria | ok |
| `q38_actividad_git` | Actividad del repositorio | fiabilidad |  | Resume los commits de las últimas 24 h por autor/automatización. | archivos del repositorio | diaria | ok |
| `q39_integridad_indexnow` | Clave de búsqueda IndexNow | seo |  | Comprueba que la clave de IndexNow esté publicada en la raíz para que Bing acepte los avisos. | archivos del repositorio | diaria | ok |
| `v01_brecha_palabras` | Brecha de palabras clave | seo | sí | Cruza las palabras clave de la marca con títulos, h1, h2 y URLs de la web y lista las que no tienen página propia. | archivos del repositorio | diaria | ok |
| `v02_landings_borrador` | Borradores de páginas de búsqueda | seo | sí | Escribe, listo para subir, el borrador HTML de las 3 páginas nuevas más rentables de la brecha de palabras (rotando cada día). | archivos del repositorio | diaria | ok |
| `v03_faq_schema` | FAQ con datos estructurados | seo | sí | Añade JSON-LD FAQPage a las páginas que ya muestran preguntas (details/summary) y aún no lo tienen. Cambio en vivo y seguro. | archivos del repositorio | diaria | ok |
| `v04_titulos_ctr` | Títulos que atraen clics | seo | sí | Detecta títulos largos, cortos o sin marca y propone una reescritura con h1 + marca. | archivos del repositorio | diaria | ok |
| `v05_enlaces_sugeridos` | Enlaces internos sugeridos | seo | sí | Propone enlaces entre páginas que hablan de lo mismo y hoy no se enlazan. | archivos del repositorio | diaria | ok |
| `v06_pinterest_pines` | Calendario de Pinterest | social | sí | Plan de 14 días de pines (título, descripción, tablero, enlace con UTM) con la imagen real de la página. | archivos del repositorio | diaria | ok |
| `v07_tiktok_guiones` | Guiones de TikTok/Shorts | social | sí | 7 guiones de 20-30 s con gancho de 3 segundos, 3 puntos de la propia página y llamada a la acción. | archivos del repositorio | diaria | ok |
| `v08_instagram_calendario` | Calendario de Instagram | social | sí | 7 publicaciones con texto, hashtags y esquema de carrusel sacados de páginas reales. | archivos del repositorio | diaria | ok |
| `v09_youtube_titulos` | Títulos y descripciones de YouTube | social | sí | Títulos (<60), descripciones y capítulos a partir de las secciones h2 de las mejores páginas. | archivos del repositorio | diaria | ok |
| `v10_email_bienvenida` | Secuencia de bienvenida por correo | email | sí | Borrador de 5 correos de bienvenida para Brevo con las páginas reales de la web (solo borrador, nunca se envía). | archivos del repositorio | diaria | ok |
| `v11_email_reactivacion` | Reactivación y recuperación de altas | email | sí | Borrador de flujo de reactivación (30/60/90 días sin abrir) y de recuperación de quien empezó el alta y no terminó. | archivos del repositorio | diaria | ok |
| `v12_newsletter_semana` | Boletín semanal | email | sí | Boletín de la semana con las páginas más nuevas o actualizadas de la web. | archivos del repositorio | diaria | ok |
| `v13_lead_magnets` | Imanes de suscriptores | email | sí | Ideas de regalo gratuito (lista de comprobación, plantilla, mini-guía) a partir de los temas con más páginas. | archivos del repositorio | diaria | ok |
| `v14_cta_auditoria` | Auditoría de llamadas a la acción | cro | sí | Lista las páginas con contenido que no enlazan a ninguna página de conversión y propone dónde colocar el botón. | archivos del repositorio | diaria | ok |
| `v15_embudo_mapa` | Mapa del embudo | cro | sí | Calcula cuántos clics hay desde cada página hasta la conversión y señala las que están a más de 3. | archivos del repositorio | diaria | ok |
| `v16_cro_movil` | Conversión en móvil | cro | sí | Comprueba viewport, imágenes sin tamaño, texto sin respiración y si la llamada a la acción aparece en el primer pantallazo. | archivos del repositorio | diaria | ok |
| `v17_afiliados_alianzas` | Alianzas y afiliados | alianzas | sí | Busca categorías de socios y redacta la búsqueda y el mensaje de contacto (sin inventar empresas). | archivos del repositorio | diaria | ok |
| `v18_foros_respuestas` | Respuestas útiles para foros | comunidad | sí | Borradores de respuestas útiles (con aviso de afiliación) a preguntas frecuentes de Reddit/Quora, tomadas de las dudas de la propia web. | archivos del repositorio | diaria | ok |
| `v19_marketplace_borradores` | Fichas para tiendas externas | marketplace | sí | Fichas listas para Gumroad, Hotmart, KDP, Udemy, Etsy... a partir del contenido real de la web. | archivos del repositorio | diaria | ok |
| `v20_backlinks_directorios` | Directorios y enlaces entrantes | alianzas | sí | Lista de comprobación de directorios y comunidades gratuitas donde dar de alta la web, con seguimiento de lo ya hecho. | archivos del repositorio | diaria | ok |
| `v21_notas_prensa` | Notas de prensa | alianzas | sí | Nota de prensa y mensaje a periodistas/bloggers a partir del contenido más nuevo. | archivos del repositorio | diaria | ok |
| `v22_precios_propuesta` | Propuesta de planes y precios | precios | sí | Revisa los planes de negocio.json y propone estructura de precios (solo propuesta: nunca toca precios ni pagos). | archivos del repositorio | diaria | ok |
| `v23_prueba_social` | Prueba social real | cro | sí | Localiza páginas clave sin testimonios ni cifras reales y prepara la forma de pedir opiniones (no inventa reseñas). | archivos del repositorio | diaria | ok |
| `v24_utm_enlaces` | Hoja de enlaces con UTM | social | sí | Genera la hoja de enlaces con UTM por canal para las 20 páginas principales, para saber qué red vende. | archivos del repositorio | diaria | ok |
| `v25_clusters_contenido` | Grupos de contenido | seo | sí | Agrupa páginas por tema, elige la página eje y detecta páginas huérfanas sin enlaces entrantes. | archivos del repositorio | diaria | ok |
| `v26_calendario_estacional` | Calendario estacional | social | sí | Próximos 60 días de fechas que mueven búsquedas en este nicho, con idea de contenido y de campaña. | archivos del repositorio | diaria | ok |
| `v27_comparativas` | Páginas «X frente a Y» | seo | sí | Propone páginas de comparación y alternativas (búsquedas de compra) con esquema listo para redactar. | archivos del repositorio | diaria | ok |
| `v28_preguntas_gente` | Preguntas de la gente | seo | sí | Genera las preguntas típicas (precio, mejor opción, errores, paso a paso) por palabra clave y marca cuáles ya responde alguna página. | archivos del repositorio | diaria | ok |
| `v29_b2b_alianzas` | Ventas a empresas e instituciones | alianzas | sí | Borradores de mensaje a empresas/instituciones que podrían usar o recomendar la web (solo borradores). | archivos del repositorio | diaria | ok |
| `v30_referidos` | Programa de recomendación | email | sí | Diseño del programa «trae a un amigo» con texto del correo y reglas, sin tocar pagos. | archivos del repositorio | diaria | ok |
| `v31_metricas_ventas` | Métricas de ventas y altas | cro | sí | Lee los datos de suscriptores y analítica del propio repo y calcula la tendencia de altas. | archivos del repositorio | diaria | ok |
| `v32_og_social` | Vista previa al compartir | seo | sí | Añade en vivo og:title, og:description y og:url a las páginas que no los tienen, para que se vean bien al compartirlas. | archivos del repositorio | diaria | ok |
| `v33_imagenes_discover` | Imágenes grandes para Discover | seo | sí | Comprueba que la imagen og de cada página sea de al menos 1200 px (requisito de Google Discover y buenas vistas previas). | archivos del repositorio | diaria | ok |
| `v34_schema_oportunidades` | Oportunidades de datos estructurados | seo | sí | Detecta qué tipo de dato estructurado encaja en cada página (Article, HowTo, Recipe, Course, Breadcrumb) y falta. | archivos del repositorio | diaria | ok |
| `v35_fragmento_destacado` | Respuestas para el fragmento destacado | seo | sí | Revisa que tras cada pregunta (h2/h3) haya una respuesta directa de 40-60 palabras, el formato que Google destaca. | archivos del repositorio | diaria | ok |
| `v36_intencion_cobertura` | Cobertura de intención de búsqueda | seo | sí | Clasifica las páginas en aprender, comparar y comprar y propone las etapas que faltan. | archivos del repositorio | diaria | ok |
| `x01_aprendizaje` | Aprendizaje: utilidad de cada motor | mejora |  | Puntúa de 0 a 100 la utilidad de cada motor en sus últimas 30 ejecuciones (fiabilidad, aporte y novedad) y deja el ranking. | archivos del repositorio | diaria | ok |
| `x02_evolucion` | Evolución: propuestas de reemplazo y huecos | mejora |  | Propone sustituir el 10 % de motores menos útiles y crear motores nuevos para las áreas con huecos. Solo propone: nunca borra ni apaga nada. | archivos del repositorio | diaria | ok |
| `x03_informe_director` | Informe diario al director | mejora |  | Compone INFORME_AL_DIRECTOR.md: ventas, cinco acciones principales, qué necesita al dueño y estado de los motores. | archivos del repositorio | diaria | ok |

Reglas: los motores solo actúan dentro de este negocio; los cambios en vivo se limitan a arreglos seguros de la web (alt, meta, FAQ, vista previa); precios, pagos, Stripe, descuentos, correos a clientes y publicaciones públicas son siempre propuesta o pasan por el aviso de Telegram «🚫 No publicar».

— Equipo Atalaya, Equity Intrinsic (reporta a ALTAIR)
<!-- motores80:fin -->
