# Seguridad de MoonLine API

Este documento describe cómo se ha protegido la API, contra qué amenazas y con
qué estándares se ha contrastado. Cada control indica dónde está en el código y
qué test lo verifica.

## Informar de una vulnerabilidad

Si encuentras un problema de seguridad, **no abras un issue público**. Usa
[GitHub Private Vulnerability Reporting](../../security/advisories/new) en este
repositorio. Se responderá en un plazo de 7 días.

## Referencias utilizadas

| Marco | Uso en el proyecto |
|---|---|
| [OWASP API Security Top 10 (2023)](https://owasp.org/API-Security/editions/2023/en/0x11-t10/) | Lista principal de riesgos de la API (edición vigente) |
| [OWASP Top 10:2025](https://owasp.org/Top10/2025/) | Riesgos generales de aplicaciones web |
| [OWASP Top 10 for LLM Applications (2025)](https://genai.owasp.org/llm-top-10/) | Riesgos del chat con IA |
| [OWASP ASVS 5.0](https://owasp.org/www-project-application-security-verification-standard/) y Cheat Sheets (Authentication, Session Management, CSRF, Password Storage, File Upload, REST Security, Secure Headers) | Requisitos concretos de implementación |
| [RFC 9700 — OAuth 2.0 Security Best Current Practice](https://datatracker.ietf.org/doc/rfc9700/) (§4.14) y [RFC 8725 — JWT BCP](https://datatracker.ietf.org/doc/rfc8725/) | Refresh token rotatorio con detección de reutilización; validación de JWT |
| [MITRE CWE](https://cwe.mitre.org/) | Clasificación de cada debilidad mitigada |
| [MITRE ATT&CK](https://attack.mitre.org/) | Técnicas de ataque que se dificultan |
| [NIST SP 800-63B-4](https://pages.nist.gov/800-63-4/sp800-63b.html) (2025) | Política de contraseñas, límite de intentos y duración de sesiones |
| [RFC 9106 — Argon2](https://datatracker.ietf.org/doc/rfc9106/) | Algoritmo de hash de contraseñas (Argon2id) |
| NIST SP 800-53 (AU-2, AU-3) | Registro de eventos de seguridad |

## Modelo de amenazas (resumen)

**Activos:** datos personales de los usuarios (perfil, notas, tareas, eventos, documentos subidos), credenciales, conversaciones con la IA y el saldo de la cuenta de OpenAI.

**Atacantes considerados:**
1. Usuario anónimo de internet.
2. Usuario registrado que intenta acceder a datos de otros.
3. Bot automatizado (fuerza bruta, relleno de credenciales, abuso de la IA para generar coste).
4. Contenido malicioso dentro de los datos (ficheros subidos, texto que intenta manipular a la IA).

**Fronteras de confianza:** navegador → API (todo lo que llega del cliente se considera no fiable) · API → MySQL · API → OpenAI · API → disco (`uploads/`).

## Controles por riesgo

### OWASP API Security Top 10 (2023)

| Riesgo | Control | Código | Test |
|---|---|---|---|
| **API1 Broken Object Level Authorization** (CWE-639, CWE-862) | Cada objeto se busca filtrando por su propietario. Si no es del usuario se responde 404, sin revelar que existe. Las rutas `/usuario/{id}` solo aceptan el id propio (403). | `app/api/permisos.py` | `tests/test_autorizacion.py` |
| **API2 Broken Authentication** (CWE-287, CWE-307, CWE-613, CWE-204, CWE-208, CWE-347) | JWT de 15 minutos firmado con algoritmo fijado, `iss`/`aud`/`sid` validados y secreto de ≥32 caracteres. Sesiones revocables con refresh token rotatorio (ver [Sesiones y tokens](#sesiones-y-tokens)). Un único mensaje de error para email o contraseña incorrectos, con verificación de tiempo constante. Fuerza bruta frenada sin bloquear cuentas (ver [Fuerza bruta](#fuerza-bruta-sin-denegación-de-servicio)). | `app/core/security.py`, `app/services/sesiones.py`, `app/api/routes/auth.py`, `app/core/fuerza_bruta.py` | `tests/test_autenticacion.py`, `tests/test_sesiones.py`, `tests/test_fuerza_bruta.py` |
| **API3 Broken Object Property Level Authorization** (CWE-915, CWE-200) | Esquemas de entrada explícitos: `rol`, `verificado` o el propietario (`id_usuario`) no se pueden asignar desde el cliente. Todas las rutas JSON declaran un esquema de salida (`response_model`) que actúa como lista blanca: aunque una ruta devuelva por error el objeto completo de la BD, el hash de la contraseña o los campos internos no salen. Un test falla si se añade una ruta sin esquema. | `app/schemas/` | `test_asignacion_masiva_*`, `test_no_se_puede_asignar_rol`, `test_todas_las_rutas_declaran_su_respuesta`, `test_perfil_no_expone_campos_internos` |
| **API4 Unrestricted Resource Consumption** (CWE-400, CWE-770) | Límite de peticiones por IP (general, login, registro, chat y subidas). Tamaño máximo de petición y de fichero. Longitud máxima en todos los campos de texto. | `app/core/rate_limit.py`, `app/main.py`, `app/schemas/` | `test_limite_de_peticiones_en_login`, `test_limite_de_tamano`, `test_peticion_demasiado_grande` |
| **API5 Broken Function Level Authorization** | No existen funciones de administración expuestas. El rol viaja en el token para poder ampliarlo en el futuro. | — | — |
| **API6 Unrestricted Access to Sensitive Business Flows** | El flujo que cuesta dinero (chat con IA) exige autenticación y tiene cuota diaria y mensual de tokens por usuario. | `app/services/chat_ia.py` | `test_cuota_de_tokens_agotada` |
| **API7 Server Side Request Forgery** | La API no descarga URLs que indique el usuario. `avatar_url` solo se guarda (http/https) y nunca se solicita desde el servidor. | `app/schemas/usuario.py` | `test_validacion_de_datos` |
| **API8 Security Misconfiguration** (CWE-209, CWE-942, CWE-1021) | CORS restringido a los orígenes del frontend (no se admite `*`). Cabeceras de seguridad (CSP, nosniff, X-Frame-Options, Referrer-Policy, HSTS en producción). Errores genéricos sin trazas. Swagger desactivable. | `app/main.py`, `app/core/config.py` | `test_cabeceras_de_seguridad`, `test_cors_solo_permite_el_frontend` |
| **API9 Improper Inventory Management** | Inventario de rutas comprobado automáticamente: un endpoint nuevo hace fallar los tests si no se clasifica como público o protegido. | — | `test_todas_las_rutas_estan_en_la_lista` |
| **API10 Unsafe Consumption of APIs** | Respuestas de OpenAI tratadas como no fiables (ver LLM05). Tiempo de espera y fallo controlado (502) si el proveedor falla. La consulta a Have I Been Pwned no bloquea el registro si el servicio no responde. | `app/services/chat_ia.py`, `app/core/politica_password.py` | — |

### Sesiones y tokens

Token de acceso corto + refresh token rotatorio (OWASP Session Management Cheat Sheet, RFC 9700 §4.14).

| Amenaza | Control | Test |
|---|---|---|
| Robo del token de acceso (CWE-613) | JWT de 15 minutos. Lleva el id de su sesión (`sid`) y en cada petición se comprueba que la sesión siga activa, así que revocarla lo invalida al momento aunque no haya caducado. | `test_logout_invalida_al_momento_solo_esa_sesion` |
| Robo del refresh token por XSS (CWE-1004) | Va en una cookie `HttpOnly` que JavaScript no puede leer, nunca en el cuerpo de la respuesta. | `test_login_entrega_access_corto_y_refresh_en_cookie_protegida` |
| Envío por canal inseguro (CWE-614) | Cookie `Secure` (solo HTTPS) y limitada a la ruta `/auth/refresh`. | `test_cookie_secure_en_produccion` |
| CSRF contra la renovación (CWE-352) | Cookie `SameSite=Strict` y, además, comprobación de la cabecera `Origin` contra la lista del frontend. | `test_refresh_desde_otra_web_rechazado` |
| Refresh token robado y reutilizado | Cada refresh token sirve una vez. Si llega uno ya usado, el atacante o el usuario lo está usando después que el otro: se revoca la sesión entera. Se comprueba dos veces (lectura y `UPDATE` atómico), así que dos peticiones simultáneas tampoco lo esquivan. | `test_reutilizar_un_refresh_revoca_la_sesion_entera` |
| Robo de la base de datos (CWE-312, CWE-522) | Solo se guarda el SHA-256 del refresh token. | `test_en_bd_solo_se_guarda_el_hash_del_refresh` |
| Sesiones eternas | Inactividad máxima de 14 días y duración absoluta de 30, se use o no. | `test_sesion_caducada` |
| Cuenta comprometida | `POST /auth/logout-todas` cierra todas las sesiones. Cambiar la contraseña exige la actual y cierra todas las demás sesiones. | `test_logout_de_todas_las_sesiones`, `test_cambiar_password_cierra_las_demas_sesiones` |

### Fuerza bruta sin denegación de servicio

Un bloqueo por cuenta clásico ("5 fallos y la cuenta se cierra") permite a
cualquiera que conozca un email dejar fuera a su dueño fallando a propósito
(CWE-645). Por eso la cuenta **nunca se bloquea**:

| Capa | Comportamiento | Test |
|---|---|---|
| Por IP | 10 intentos de login por minuto (todas las cuentas). | `test_limite_de_peticiones_en_login` |
| Por email + IP | Tras 5 fallos, espera creciente de 1, 2, 4, 8… minutos (tope de 15). Solo frena a quien falla desde esa IP; el dueño, desde la suya, entra con normalidad. | `test_un_atacante_no_puede_dejar_fuera_a_la_victima`, `test_la_espera_crece_con_cada_fallo` |
| Por cuenta, desde cualquier IP | 10 fallos en una hora (ataque distribuido) activan un **CAPTCHA** ([Cloudflare Turnstile](https://developers.cloudflare.com/turnstile/), gratuito). Una persona lo resuelve y entra; un bot, no. Si Cloudflare no responde se rechaza el login (fallo en cerrado). | `test_ataque_distribuido_pide_captcha_y_no_bloquea`, `test_captcha_falla_en_cerrado_si_cloudflare_no_responde` |

### Subida de ficheros (OWASP File Upload Cheat Sheet)

| Amenaza | Control | Test |
|---|---|---|
| Ficheros accesibles sin permiso (CWE-552) | Se eliminó la carpeta pública `/uploads`. Solo se descargan con `GET /documentos/{id}/archivo`, con token y comprobando el propietario. | `test_uploads_ya_no_es_publico`, `test_otro_usuario_no_puede_descargar_ni_subir` |
| Path traversal (CWE-22) | El nombre en disco es un UUID4. El nombre original solo se guarda saneado para mostrarlo. Al servir un fichero se comprueba que está dentro de `UPLOAD_DIR`. | `test_path_traversal_en_el_nombre` |
| Tipos peligrosos / XSS almacenado (CWE-434, CWE-79) | Lista blanca de extensiones (sin HTML, SVG ni ejecutables) y comprobación de la firma real del contenido. Markdown y texto se sirven como `text/plain`. | `test_tipos_y_contenidos_no_permitidos`, `test_markdown_se_sirve_como_texto` |
| Agotamiento de disco o memoria (CWE-400) | Lectura por bloques con tamaño máximo (10 MB por defecto) y límite de subidas por hora. | `test_limite_de_tamano` |

### OWASP Top 10 for LLM Applications (2025)

| Riesgo | Control |
|---|---|
| **LLM01 Prompt Injection** | El contexto (notas, tareas…) se envía delimitado en `<datos_usuario>` e indicando que son datos, no instrucciones. Solo entra información del propio usuario, así que una inyección no puede alcanzar datos ajenos. Test: `test_chat_delimita_el_contexto_como_datos`. |
| **LLM02 Sensitive Information Disclosure** | Antes de construir el contexto se comprueba que el asistente es del usuario. Test: `test_chat_con_asistente_ajeno_no_llama_a_openai`. |
| **LLM05 Improper Output Handling** | El frontend muestra la respuesta como Markdown con HTML desactivado (`tiptap-markdown`, `html: false`). |
| **LLM07 System Prompt Leakage** | El prompt de sistema no contiene secretos, solo la personalidad que el propio usuario escribió. |
| **LLM10 Unbounded Consumption** | Mensaje de hasta 4.000 caracteres, `max_tokens`, historial limitado a 20 mensajes, 20 peticiones por minuto y cuotas de tokens diaria y mensual. La llamada a OpenAI se hace sin ninguna conexión de la BD ocupada, así que respuestas lentas no agotan el pool ni bloquean el resto de la API. Tests: `test_cuota_de_tokens_agotada`, `test_no_hay_conexiones_ocupadas_mientras_responde_openai`. |

### Contraseñas (NIST SP 800-63B-4)

| Requisito NIST | Implementación |
|---|---|
| Longitud mínima (SHALL 15 si la contraseña es el único factor) | 15 caracteres (configurable con `PASSWORD_MIN_LENGTH`). Test: `test_politica_de_contrasenas`. |
| Admitir al menos 64 caracteres | Hasta 64 caracteres. |
| Sin reglas de composición ni caducidad periódica | No se exigen mayúsculas ni símbolos; se aceptan frases. Test: `test_sin_reglas_de_composicion`. |
| Comparar con contraseñas comunes, filtradas y de contexto | Lista local, consulta a **Have I Been Pwned** con k-anonimato (solo salen 5 caracteres del SHA-1) y prohibición de usar el nombre de usuario, el email o el nombre del servicio. |
| Normalización Unicode | NFKC antes del hash. |
| Almacenamiento (OWASP Password Storage) | **Argon2id** (RFC 9106: 64 MiB, 3 iteraciones, 4 hilos), primera opción de OWASP. Los hashes bcrypt de usuarios anteriores se migran a Argon2id de forma transparente en su siguiente login. Tests: `tests/test_hash_password.py`. |
| Limitar intentos fallidos (§5.2.2) | Espera creciente por email + IP, CAPTCHA por cuenta ante ataques distribuidos y límite por IP. La cuenta nunca se bloquea: se usan el CAPTCHA y las esperas crecientes que NIST propone para limitar intentos (muy por debajo de su máximo de 100 fallos por cuenta). |
| Revocar sesiones al cambiar la contraseña | El cambio exige la contraseña actual y cierra el resto de sesiones. |

### OWASP Top 10:2025

| Categoría | Cómo se cubre |
|---|---|
| **A01 Broken Access Control** | Autorización por propietario en cada objeto (ver API1) e inventario de rutas protegidas comprobado por tests. |
| **A02 Security Misconfiguration** | CORS restringido, cabeceras de seguridad, Swagger desactivable y errores sin trazas (ver API8). |
| **A03 Software Supply Chain Failures** | Ver [Cadena de suministro](#cadena-de-suministro-owasp-a032025). |
| **A04 Cryptographic Failures** | Argon2id para contraseñas, JWT con algoritmo fijado, SHA-256 para refresh tokens, cookies `Secure` y HSTS en producción. |
| **A05 Injection** | ORM con consultas parametrizadas, validación estricta con Pydantic, CSP `default-src 'none'` y contexto de la IA delimitado como datos (ver LLM01). |
| **A06 Insecure Design** | Modelo de amenazas explícito, fuerza bruta sin bloqueo de cuentas, sesiones revocables y cuotas en el flujo que cuesta dinero. |
| **A07 Authentication Failures** | Ver API2, [Sesiones y tokens](#sesiones-y-tokens) y [Contraseñas](#contraseñas-nist-sp-800-63b-4). |
| **A08 Software or Data Integrity Failures** | JWT firmados y validados, comprobación del contenido real de los ficheros subidos, SRI en scripts externos y actions fijadas por SHA. |
| **A09 Security Logging and Alerting Failures** | Ver [Registro y monitorización](#registro-y-monitorización-owasp-a092025-nist-sp-800-53-au-2au-3). |
| **A10 Mishandling of Exceptional Conditions** | Manejador global que responde 500 sin trazas, `rollback` ante errores de BD, fallo controlado (502) si OpenAI falla y CAPTCHA que falla en cerrado si Cloudflare no responde. |

### MITRE ATT&CK: técnicas que se dificultan

| Técnica | Mitigación |
|---|---|
| T1110.001 Password Guessing · T1110.003 Password Spraying · T1110.004 Credential Stuffing | Límite por IP, espera creciente por email + IP, CAPTCHA ante ataques distribuidos, contraseñas filtradas rechazadas y registro de intentos fallidos. |
| T1550.001 Use Alternate Authentication Material: Application Access Token · T1539 Steal Web Session Cookie | Token de acceso de 15 minutos y revocable, refresh token en cookie `HttpOnly` y detección de reutilización de refresh tokens robados. |
| T1589.001 Gather Victim Identity Information: Credentials | Sin enumeración de cuentas en el login ni en el registro. |
| T1190 Exploit Public-Facing Application | Validación estricta de entrada, ORM con consultas parametrizadas (CWE-89), análisis estático (Bandit) y auditoría de dependencias en CI. |
| T1552.001 Unsecured Credentials: Credentials in Files | Secretos solo en `.env` (excluido de git), `.env.example` sin valores reales y escaneo de secretos con gitleaks en pre-commit. |
| T1499.003 Application Exhaustion Flood | Límites de peticiones, de tamaño y de cuota de IA. |
| T1530 Data from Cloud Storage | Ficheros no accesibles públicamente y nombres no adivinables. |

### Registro y monitorización (OWASP A09:2025, NIST SP 800-53 AU-2/AU-3)

El logger `moonline.seguridad` registra logins correctos y fallidos, esperas por
intentos fallidos, CAPTCHA no válidos, tokens rechazados, **refresh tokens
reutilizados (posible robo)**, cierres de sesión, cambios de contraseña, accesos
denegados a objetos ajenos, límites superados, cuotas de IA agotadas y ficheros
rechazados, con fecha, IP o id de usuario.
**Nunca** se registran contraseñas, tokens ni contenido de los usuarios.

## Cadena de suministro (OWASP A03:2025)

- Dependencias con versión fijada en `requirements.txt` y auditadas con `pip-audit` en CI. Dependabot semanal para Python y GitHub Actions.
- GitHub Actions fijadas por SHA de commit, no por etiqueta (una etiqueta puede moverse a código distinto), y token del workflow con permisos de solo lectura.
- El script de Redoc de `docs/index.html` se carga con versión fija y hash SRI.
- `bandit` (SAST) y `gitleaks` (secretos) en CI y pre-commit.
- Se sustituyeron `python-jose` (dependía de `ecdsa`, con CVE-2024-23342 sin parche) y `passlib` (sin mantenimiento) por `PyJWT` y `argon2-cffi`. `bcrypt` solo se mantiene para migrar hashes antiguos.

## Limitaciones conocidas y trabajo futuro

Se documentan por transparencia; son decisiones conscientes para el alcance actual:

| Limitación | Riesgo | Mejora prevista |
|---|---|---|
| El frontend todavía guarda el JWT en `localStorage` | El backend ya entrega el refresh token en cookie `HttpOnly`, pero hasta adaptar el frontend un XSS podría leer el token de acceso (15 min, revocable) | Guardar el token de acceso solo en memoria y renovarlo con `/auth/refresh` |
| Dos pestañas que renuevan a la vez con el mismo refresh token | La segunda se interpreta como reutilización y cierra la sesión (falso positivo seguro) | Serializar la renovación en el frontend (`navigator.locks` o `BroadcastChannel`) |
| Contadores de límites y de fuerza bruta en memoria | Se reinician al reiniciar la API y no se comparten entre instancias | Redis como almacén de `slowapi` y de `core/fuerza_bruta.py` |
| El CAPTCHA necesita una clave de Turnstile | Sin `TURNSTILE_SECRET_KEY` no se pide CAPTCHA ante ataques distribuidos (queda el límite por email + IP y se avisa en el log) | Configurar la clave en producción |
| La IP se toma de la conexión | Detrás de un proxy inverso todos los clientes tendrían la IP del proxy | Arrancar uvicorn con `--proxy-headers --forwarded-allow-ips` |
| Sin MFA ni verificación de email | Una contraseña robada basta para entrar | TOTP / WebAuthn y verificación del email en el registro |
| El registro indica si el email o usuario ya están en uso (sin decir cuál) | Enumeración limitada, frenada por 5 registros/hora por IP | Verificación por email con respuesta siempre idéntica |
| Sin análisis antivirus de ficheros | Un documento ofimático con macros se guarda tal cual (solo se descarga, nunca se ejecuta) | ClamAV en la subida |

## Comprobaciones automáticas

```bash
pytest                                # 140 tests, incluidos los de seguridad
ruff check .                          # estilo y errores
mypy app                              # comprobación de tipos
bandit -r app                         # análisis estático de seguridad
pip-audit -r requirements.txt         # CVE en dependencias
```
