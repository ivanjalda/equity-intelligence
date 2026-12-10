# Motores de Equity Intrinsic

<!-- motores80:inicio -->
## Camino a 150 motores: catálogo del Equipo Atalaya (Equity Intrinsic)

Informa a ALTAIR con `INFORME_AL_DIRECTOR.md` cada día. Todo se ejecuta en `motores80/ejecutar.py` (un solo flujo diario, hilos en paralelo).

- Motores reales ya existentes: **24**
- Motores nuevos (`motores80/`): **153** (de ellos de ventas/captación: **81**)
- **Total: 177**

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
| `i01_enlaces_ancla_variados` | Enlaces con texto ancla variado | seo |  | Detecta anclas genéricas («haz clic aquí») en enlaces internos y propone anclas descriptivas con el título real de la página destino. | archivos del repositorio | diaria | sin ejecutar |
| `i02_paginas_ciudad_pais` | Páginas por país | seo | sí | Propone páginas por país/región con título, h1, meta y esquema, comprobando si la web ya cubre cada búsqueda local. | archivos del repositorio | semanal | sin ejecutar |
| `i03_glosario_terminos` | Glosario de términos | seo | sí | Reúne los términos que más se repiten en los encabezados de la web y deja un borrador de página de glosario que enlaza a cada guía. | archivos del repositorio | semanal | sin ejecutar |
| `i04_migas_pan` | Migas de pan | seo |  | Prepara el BreadcrumbList (JSON-LD) de cada página dentro de carpetas, con los nombres reales de las páginas. | archivos del repositorio | diaria | sin ejecutar |
| `i05_busquedas_cola_larga` | Búsquedas de cola larga | seo | sí | Combina cada palabra clave con intenciones de compra y aprendizaje y lista las combinaciones sin página propia. | archivos del repositorio | diaria | sin ejecutar |
| `i06_resumen_tabla_contenido` | Índice en páginas largas | seo |  | Lista las páginas largas sin índice anclado y deja el bloque de tabla de contenido listo con sus propios encabezados. | archivos del repositorio | diaria | sin ejecutar |
| `i07_carruseles_cuadro` | Carruseles desde tablas | social | sí | Convierte tablas y listas reales de la web en carruseles de 6 diapositivas con logo, citando la página de origen. | archivos del repositorio | diaria | sin ejecutar |
| `i08_hilos_x` | Hilos para X/Threads | social | sí | Resume cada guía en un hilo de 6 mensajes de hasta 270 caracteres con enlace con UTM. | archivos del repositorio | diaria | sin ejecutar |
| `i09_mejor_hora_publicar` | Mejor hora de publicación | social |  | Lee las horas reales de publicación y las puntuaciones de viralidad propias para recomendar franjas; sin datos, lo dice. | archivos del repositorio | diaria | sin ejecutar |
| `i10_reciclar_contenido` | Reciclaje de contenido | social | sí | Selecciona las publicaciones propias con más de 60 días y las reprograma con otro gancho, sin repetir el texto. | archivos del repositorio | diaria | sin ejecutar |
| `i11_asuntos_ab` | Asuntos A/B | email | sí | Propone dos asuntos por correo (curiosidad y beneficio, máx. 55 caracteres) y deja un registro para anotar cuál abre más. | archivos del repositorio | diaria | sin ejecutar |
| `i12_segmentos_intereses` | Segmentos por interés | email | sí | Agrupa las páginas por tema y propone segmentos de la lista (etiquetas y campo de interés) con las páginas que los alimentan. | archivos del repositorio | diaria | sin ejecutar |
| `i13_secuencia_premium` | Secuencia hacia Premium | email | sí | Borrador de 4 correos para pasar de gratis a Premium con valor real y páginas propias, sin promesas de resultados. | archivos del repositorio | diaria | sin ejecutar |
| `i14_pruebas_titulares` | Pruebas de titulares | cro | sí | Propone 2 titulares alternativos para cada portada y deja un registro para medir clics con el contador propio. | archivos del repositorio | diaria | sin ejecutar |
| `i15_formularios_cortos` | Formularios más cortos | cro | sí | Detecta formularios con más de 4 campos visibles y propone qué campos quitar o pedir después. | archivos del repositorio | diaria | sin ejecutar |
| `i16_preguntas_objeciones` | Preguntas de objeciones | cro | sí | Comprueba si la web responde las objeciones típicas de compra (precio, cancelación, datos, seguridad) y marca las que faltan. | archivos del repositorio | diaria | sin ejecutar |
| `i17_garantia_visible` | Garantía visible | cro | sí | Comprueba que junto a cada botón de conversión aparezca la prueba gratis, la cancelación o el aviso de condiciones. | archivos del repositorio | diaria | sin ejecutar |
| `i18_podcasts_invitado` | Podcasts para invitados | alianzas | sí | Búsquedas y mensaje para ofrecerse como invitado en podcasts del nicho, con 3 temas sacados de las mejores páginas (sin inventar programas). | archivos del repositorio | semanal | sin ejecutar |
| `i19_guest_posts` | Artículos de invitado | alianzas | sí | Temas de artículo de invitado a partir de los huecos de contenido y búsquedas «escribe para nosotros» del nicho. | archivos del repositorio | semanal | sin ejecutar |
| `i20_universidades_recursos` | Páginas de recursos | alianzas | sí | Consultas de búsqueda para encontrar páginas de recursos de centros y asociaciones donde pedir enlace, con el activo enlazable de la web. | archivos del repositorio | semanal | sin ejecutar |
| `i21_preguntas_quora` | Preguntas de Quora | comunidad | sí | Búsquedas de preguntas reales del nicho en Quora y esquema de respuesta útil con aviso de marca, enlazando a la página propia que mejor encaja. | archivos del repositorio | semanal | sin ejecutar |
| `i22_grupos_facebook` | Grupos de Facebook | comunidad | sí | Búsquedas para localizar grupos del nicho y lista de comprobación de sus normas de autopromoción, con ideas de aportación de valor. | archivos del repositorio | semanal | sin ejecutar |
| `i23_guia_pdf_gumroad` | Guía PDF para Gumroad | marketplace | sí | Esquema y ficha de venta de una guía en PDF a partir de una guía real de la web; el PDF no se genera ni se sube al repositorio. | archivos del repositorio | semanal | sin ejecutar |
| `i24_curso_mini_udemy` | Mini curso | marketplace | sí | Esquema de mini curso de 10 lecciones con las guías reales de la web, objetivo por lección y enlace a la guía de apoyo. | archivos del repositorio | semanal | sin ejecutar |
| `i25_anual_vs_mensual` | Plan anual | precios | sí | Calcula el precio de un plan anual con 2 meses gratis y el ahorro real para cada plan mensual (solo propuesta: no toca precios ni Stripe). | archivos del repositorio | semanal | sin ejecutar |
| `i26_ancla_de_precio` | Precio ancla | precios | sí | Propone un plan superior (qué incluiría y rango orientativo) que haga más clara la propuesta de valor del plan central. Solo propuesta. | archivos del repositorio | semanal | sin ejecutar |
| `i27_actualizar_cifras` | Cifras desactualizadas | contenido |  | Detecta años antiguos en el texto de las páginas escritas a mano (2023, 2024...) para que se revisen o actualicen. | archivos del repositorio | semanal | sin ejecutar |
| `i28_preguntas_comentarios` | Preguntas de los lectores | contenido |  | Convierte en ideas de artículo las dudas reales recibidas (incidencias del repositorio y datos de preguntas guardados); sin dudas, lo dice. | archivos del repositorio | diaria | sin ejecutar |
| `i29_resumen_en_una_linea` | Resumen de una línea | contenido |  | Para guías largas sin resumen inicial claro, propone una frase de resumen de una línea con el título y la descripción reales. | archivos del repositorio | diaria | sin ejecutar |
| `i30_imagenes_webp` | Imágenes WebP | rendimiento |  | Convierte a WebP (hasta 3 al día, solo si ahorra 30 % o más) las imágenes pesadas y deja el original intacto en propuestas/imagenes/. | archivos del repositorio | diaria | sin ejecutar |
| `i31_carga_perezosa` | Carga perezosa | rendimiento |  | Añade loading="lazy" a las imágenes que no son de portada ni logo en páginas hechas a mano (cambio en vivo, hasta 25 páginas por ejecución). | archivos del repositorio | diaria | sin ejecutar |
| `i32_cabeceras_cloudflare` | Cabeceras de seguridad | seguridad |  | Pide la portada y comprueba las cabeceras de seguridad servidas (HSTS, nosniff, referrer, permisos, frames); propone las reglas para Cloudflare. | web pública | semanal | sin ejecutar |
| `i33_pruebas_formularios` | Prueba de formularios | fiabilidad |  | Comprueba que los destinos de los formularios de alta respondan (solo lectura, sin enviar datos ni tocar pasarelas de pago). | web pública | diaria | sin ejecutar |
| `i34_cookies_consentimiento` | Consentimiento de cookies | legal |  | Detecta scripts de seguimiento de terceros que se cargan en el HTML sin pasar por un permiso de cookies. | archivos del repositorio | diaria | sin ejecutar |
| `i35_contraste_colores` | Contraste de colores | diseno |  | Calcula el contraste (WCAG) entre color de texto y fondo en las reglas CSS que definen ambos, y entre los colores de marca; marca los de menos de 4,5:1. | archivos del repositorio | diaria | sin ejecutar |
| `i36_calidad_borradores` | Calidad de borradores IA | ia |  | Puntúa cada borrador de propuestas/ (repeticiones, cifras sin fuente, promesas, restos de plantilla) antes de que nadie lo use. | archivos del repositorio | diaria | sin ejecutar |
| `i37_motores_sin_uso` | Motores sin consumidores | mejora |  | Detecta motores sin ningún hallazgo ni acción en 7 o más ejecuciones y carpetas de propuestas que ningún informe menciona. | archivos del repositorio | diaria | sin ejecutar |
| `n01_cta_texto_generico` | Texto de botones de conversión | cro | sí | Detecta botones y enlaces de conversión con texto genérico («aquí», «enviar») y propone textos que expresan la acción y el beneficio. | archivos del repositorio | diaria | sin ejecutar |
| `n02_cta_mitad_pagina` | Botón a mitad de página | cro | sí | En páginas largas con un solo enlace de conversión, propone un bloque de llamada a la acción tras la mitad del contenido, ya redactado. | archivos del repositorio | diaria | sin ejecutar |
| `n03_exit_intent_oferta` | Oferta de salida (propuesta) | cro | sí | Prepara un aviso de salida (exit-intent) con un recurso gratuito, accesible y que se muestra una sola vez; solo propuesta, sin descuentos ni cupones. | archivos del repositorio | semanal | sin ejecutar |
| `n04_friccion_pagina_pago` | Fricción de las páginas de conversión | cro | sí | Puntúa de 0 a 100 cada página de planes o alta: campos obligatorios, salidas competidoras, precio y condiciones visibles, botón en el primer pantallazo. | archivos del repositorio | diaria | sin ejecutar |
| `n05_bloque_siguiente_paso` | Bloque «siguiente paso» | cro | sí | Genera para cada guía un bloque de venta cruzada dentro de la misma marca: la guía relacionada más cercana y el paso gratuito; fragmentos HTML listos. | archivos del repositorio | diaria | sin ejecutar |
| `n06_pagina_gracias` | Página de gracias | cro | sí | Comprueba que exista una página de confirmación tras el alta y, si falta, deja un borrador con los siguientes pasos y compartir. | archivos del repositorio | semanal | sin ejecutar |
| `n07_pagina_404_util` | Página 404 que recupera visitas | cro | sí | Comprueba que exista una 404 con enlaces útiles y, si no, deja un borrador con las mejores páginas y el botón de conversión. | archivos del repositorio | semanal | sin ejecutar |
| `n08_captura_email_cobertura` | Captura de correo en las guías | email | sí | Lista las guías con contenido sin ningún formulario ni enlace de suscripción, agrupadas por carpeta, y dónde colocar el bloque de alta. | archivos del repositorio | diaria | sin ejecutar |
| `n09_encuesta_baja` | Encuesta de baja y recuperación | email | sí | Borrador de la encuesta de 3 preguntas al darse de baja y un correo de recuperación a los 14 días con novedades reales de la web. | archivos del repositorio | semanal | sin ejecutar |
| `n11_bio_link_pagina` | Página «enlace en la bio» | social | sí | Borrador de página de enlaces para la bio de Instagram y TikTok, con las mejores páginas y la conversión, con UTM por red y el logo de la marca. | archivos del repositorio | semanal | sin ejecutar |
| `n12_pinterest_imagenes_verticales` | Imágenes verticales para Pinterest | social | sí | Mide la proporción de las imágenes de las mejores páginas y lista las que no tienen versión vertical 2:3 (formato que más rinde en Pinterest). | archivos del repositorio | diaria | sin ejecutar |
| `n13_calendario_editorial_30d` | Calendario editorial de 30 días | social | sí | Une las propuestas sociales en un calendario de 30 días con una pieza y una red por día, rotando páginas y respetando las fechas del nicho. | archivos del repositorio | diaria | sin ejecutar |
| `n14_feed_contenido` | Feed de contenido para sindicar | seo | sí | Valida el feed RSS si existe (XML correcto, enlaces, fechas, imágenes) y, si no, deja un feed listo para agregadores y Pinterest. | archivos del repositorio | diaria | sin ejecutar |
| `n15_llms_txt` | Visibilidad en asistentes de IA (llms.txt) | seo | sí | Si falta llms.txt, prepara uno con las mejores páginas y revisa que robots.txt no cierre el paso a los rastreadores de IA por error. | archivos del repositorio | semanal | sin ejecutar |
| `n16_schema_organizacion` | Datos de organización (JSON-LD) | seo | sí | Añade en vivo el JSON-LD Organization/WebSite a las portadas que no lo tienen, con nombre, URL, logo propio y correo de la marca. | archivos del repositorio | diaria | sin ejecutar |
| `n17_twitter_cards` | Tarjetas para X/Twitter | seo | sí | Añade en vivo twitter:card (imagen grande) a las páginas que ya tienen og:image y no tienen tarjeta, para que se compartan con vista previa. | archivos del repositorio | diaria | sin ejecutar |
| `n18_afiliados_rel` | Enlaces de afiliado marcados | legal | sí | Añade en vivo rel="sponsored nofollow noopener" a los enlaces de afiliado detectados que no lo tienen (exigencia de Google y de la FTC). | archivos del repositorio | diaria | sin ejecutar |
| `n19_afiliados_aviso` | Aviso de afiliación visible | legal | sí | Comprueba que cada página con enlaces de afiliado diga que lo son (comisión) y, en finanzas, recuerde el riesgo; propone el texto. | archivos del repositorio | diaria | sin ejecutar |
| `n20_coherencia_oferta` | Coherencia de la oferta | cro | sí | Compara en todas las páginas la duración de la prueba gratuita y los precios mencionados y los contrasta con los planes de negocio.json; las incoherencias restan confianza. | archivos del repositorio | diaria | sin ejecutar |
| `n21_precio_claro` | Precio claro y completo | cro | sí | Revisa que cada página que muestra un precio indique también el periodo, la moneda y cómo cancelar; la falta de claridad frena la compra. | archivos del repositorio | diaria | sin ejecutar |
| `n22_localizacion_ee_uu` | Localización para EE. UU. | contenido | sí | En las páginas en inglés busca ortografía británica, precios en euros y unidades sin su equivalente (kg sin lb) para el mercado de EE. UU. | archivos del repositorio | diaria | sin ejecutar |
| `n23_conversion_en_vivo` | Páginas de conversión en vivo | fiabilidad | sí | Comprueba en el dominio real que las páginas de conversión respondan 200, su tiempo, que enseñen el mismo título que el repositorio y que mantengan su botón. | web pública | diaria | sin ejecutar |
| `n24_seguimiento_propuestas` | Seguimiento de propuestas aplicadas | mejora |  | Comprueba si cada borrador de página de propuestas/landings ya existe en la web o su búsqueda ya está cubierta, y marca los que se pueden retirar. | archivos del repositorio | diaria | sin ejecutar |
| `n25_antiguedad_propuestas` | Propuestas que envejecen | mejora |  | Mide los días que lleva cada archivo de propuesta sin tocarse y avisa de las de ventas que llevan más de 14 días sin acción. | archivos del repositorio | diaria | sin ejecutar |
| `n26_presupuesto_tiempo` | Presupuesto de tiempo diario | coste |  | Suma el tiempo de cada motor, lo compara con el presupuesto de 20 minutos al día y propone qué pasar a semanal si se acerca al límite. | archivos del repositorio | diaria | sin ejecutar |
| `n27_riesgo_resenas_inventadas` | Reseñas estructuradas sin respaldo | seo |  | Detecta JSON-LD con valoraciones (aggregateRating, Review) cuyo texto visible no muestra opiniones reales; Google lo penaliza y es engañoso. | archivos del repositorio | diaria | sin ejecutar |
| `n28_promesas_rentabilidad` | Promesas de resultados o rentabilidad | legal |  | Busca en el texto de todas las páginas frases de promesa (rentabilidad o resultados garantizados, sin riesgo) que no estén negadas, y las lista para corregir. | archivos del repositorio | diaria | sin ejecutar |
| `n29_aviso_por_pagina` | Aviso en cada página sensible | legal |  | Comprueba que cada página que habla de valoración, dosis o decisiones de compra incluya el aviso obligatorio de la marca (no es asesoramiento, no sustituye al médico). | archivos del repositorio | diaria | sin ejecutar |
| `n30_fecha_visible` | Fecha de actualización visible | contenido |  | Comprueba que las guías y páginas de datos muestren una fecha de actualización (visible y en datos estructurados): genera confianza y es señal de frescura. | archivos del repositorio | diaria | sin ejecutar |
| `n31_fuentes_citadas` | Fuentes citadas | contenido |  | Marca las páginas con muchos datos numéricos y ningún enlace externo a una fuente; citar la fuente es base de la confianza y del posicionamiento. | archivos del repositorio | diaria | sin ejecutar |
| `n32_autoria_visible` | Autoría y revisión visibles | contenido |  | Comprueba si las guías indican quién las escribe o revisa; la autoría real es una señal de confianza (no se inventan nombres ni credenciales). | archivos del repositorio | semanal | sin ejecutar |
| `n38_alt_calidad` | Calidad del texto alternativo | accesibilidad |  | Revisa los textos alt existentes: vacíos en imágenes de contenido, nombres de archivo, palabras vacías («imagen») y repetidos en muchas imágenes. | archivos del repositorio | diaria | sin ejecutar |
| `n39_meta_desc_duplicadas` | Meta descripciones duplicadas | seo |  | Encuentra páginas que comparten la misma meta descripción (Google las ignora y muestra un fragmento al azar) y agrupa las repetidas. | archivos del repositorio | diaria | sin ejecutar |
| `n42_img_dimensiones` | Imágenes con tamaño declarado | rendimiento |  | Añade en vivo width y height a las imágenes locales que no los tienen, solo si el CSS ya fuerza height:auto (así no se deforman); evita saltos de diseño. | archivos del repositorio | diaria | sin ejecutar |
| `n43_noopener` | Enlaces externos seguros | seguridad |  | Añade en vivo rel="noopener noreferrer" a los enlaces target="_blank" que no lo tienen (evita que la página abierta controle la tuya). | archivos del repositorio | diaria | sin ejecutar |
| `n45_pdf_de_pago_guardia` | Guardia de PDF de pago | seguridad |  | Vigila que no haya PDF ni archivos de producto de pago en la rama principal pública fuera de la lista permitida (los productos de pago se venden en plataformas, no se publican). | archivos del repositorio | diaria | sin ejecutar |
| `n46_profundidad_rastreo` | Profundidad de rastreo | seo |  | Calcula cuántos clics hay desde la portada hasta cada página y lista las que están a más de 3 clics o son inalcanzables (Google las rastrea menos). | archivos del repositorio | diaria | sin ejecutar |
| `n48_schema_oferta` | Datos estructurados de la oferta | seo | sí | Prepara el JSON-LD de oferta (nombre, precio, moneda, enlace) a partir de los planes de pago publicados en negocio.json; solo propuesta y sin tocar precios. | archivos del repositorio | semanal | sin ejecutar |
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
| `q34_enlaces_externos` | Enlaces externos rotos | fiabilidad |  | Comprueba con internet 30 enlaces externos cada día, en rotación, con espera entre peticiones. | web pública (30 por día en rotación) | diaria | ok |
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
