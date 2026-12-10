# Cabeceras de seguridad

— Equipo Atalaya, Equity Intrinsic (reporta a ALTAIR) · 2026-12-10

> PROPUESTA: nada de esto se publica ni se envía solo. Se añaden en Cloudflare (Reglas de transformación > Cabeceras de respuesta); no cuesta nada.

Código 200. Servidor: GitHub.com.

Faltan:
- `strict-transport-security: max-age=31536000; includeSubDomains`
- `x-content-type-options: nosniff`
- `referrer-policy: strict-origin-when-cross-origin`
- `permissions-policy: camera=(), microphone=(), geolocation=()`
- `x-frame-options: SAMEORIGIN`
