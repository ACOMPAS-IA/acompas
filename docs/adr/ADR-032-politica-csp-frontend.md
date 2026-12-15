# ADR-032 — Política de seguridad de contenido (CSP) del frontend

Estado: aprobado

Sustituido por: —

Origen: Issue #235, vehículo de la decisión conjunta que #73 dejó abierta en su punto 6: la CSP como condición antes de usuarios reales, sin fijar la política. La ventana de 48 h se abrió el 6 de diciembre de 2026 a las 18:53 (Europe/Madrid) y venció el 8 a la misma hora sin objeciones; el «Sin objeciones» de L0C84 del 8 de diciembre (13:33) es el veredicto, y la precisión del 6 de diciembre sobre la excepción de `style-src` se incorpora al punto 3. La Issue preveía el número ADR-030; al redactarlo, ese número corresponde a la decisión de almacenamiento del texto anonimizado (#241), y este ADR toma el siguiente libre. La implementación es de ACO-054 (#165), que ejecuta lo aprobado, no lo decide en su ficha y lo comprueba en el entorno servido.

Relacionados: ADR-029 (rotación de refresh tokens, riesgo de XSS y gate de la CSP; PR #234, en revisión al redactar este ADR), ADR-026 §5 (Caddy como proxy inverso, dominio y TLS), ADR-019 (estrategia de tests E2E; ACO-033), ADR-011 y ACO-018 P4 (`sessionStorage`); ACO-033, ACO-054, ACO-056; #73, #235, #165, #186, #38.

## Contexto

El refresh token vive en `sessionStorage` (ACO-018 P4), accesible desde JavaScript. Un XSS puede leerlo. La rotación de ADR-029 limita su reutilización posterior y reduce el daño, pero no impide que el script lo use en el momento en que lo lee. La CSP es la defensa principal: impide ejecutar el script inyectado, y con ello corta el ataque antes de que llegue al token.

El frontend es una SPA de Vite 8 y React 19. `index.html` carga un único módulo; no hay `dangerouslySetInnerHTML`, ni estilos en línea, ni fuentes o imágenes externas, ni iframes; el CSS va en ficheros del build. Hoy no hay ninguna cabecera CSP en el repositorio, así que la aplicación se sirve sin la defensa que #73 exige antes de usuarios reales.

El despliegue previsto es Caddy como proxy inverso con TLS (ADR-026 §5), dominio `acompas-ia.es` y `ensayo.<dominio>`. ACO-054 sirve el build de producción (#165, todavía abierto) y publica. En el VPS, Keycloak y el backend no publican puerto: el navegador llega a Keycloak por el proxy. La política se fija aquí aunque el dominio y el certificado se contraten en ACO-054: lo que falta son los valores exactos, y para eso el punto 4 fija los límites.

## Decisión

**1. Cabecera aplicada, no `Report-Only`.** El frontend de producción sirve `Content-Security-Policy` como cabecera HTTP en las respuestas que devuelven el documento: la raíz y las rutas del SPA que devuelven `index.html`. `Report-Only` se admite solo en local o en ensayo, como paso de ACO-054, y nunca en la demo. La cabecera se aplica en **Caddy**, punto único de entrada (ADR-026 §5), con independencia de quién sirva por dentro los ficheros estáticos, de modo que cubre también las respuestas de error que devuelven el documento. El matcher es explícito, por host y por ruta: la cabecera no puede alcanzar la página de login de Keycloak ni `/docs` del API si comparten host, y un host nuevo no la hereda por accidente.

**2. Directivas mínimas.**

| Directiva | Valor |
| --- | --- |
| `default-src` | `'self'` |
| `script-src` | `'self'` |
| `style-src` | `'self'` |
| `connect-src` | `'self'` y el origen de Keycloak |
| `img-src` | `'self' data:` |
| `frame-ancestors` | `'none'` |
| `frame-src` | `'none'` |
| `object-src` | `'none'` |
| `base-uri` | `'none'` |
| `form-action` | `'self'` |

`script-src 'self'` no admite `'unsafe-inline'` ni `'unsafe-eval'`. Es la directiva que sostiene la defensa: una excepción aquí exige una decisión nueva. `connect-src` cubre el endpoint de tokens de Keycloak; las llamadas al API van por el mismo origen (`/api`) detrás de Caddy y las cubre `'self'`. `frame-ancestors 'none'` porque la aplicación no se incrusta; `frame-src` y `object-src` en `'none'` porque no hay iframes ni plugins; `base-uri 'none'` porque no se usa `<base>`; `form-action 'self'` porque los formularios del frontend no envían a terceros. `img-src 'self' data:` porque el build de Vite puede incrustar imágenes pequeñas como `data:`, y un `data:` en `img-src` no ejecuta script. La política se aplica al build de producción; el servidor de desarrollo de Vite queda fuera, porque usa recarga en caliente y no representa lo que ve el usuario.

**3. `style-src`: una excepción aprobada y su disparador.** Esta decisión aprueba una única excepción: `'unsafe-inline'` en `style-src`, nunca en `script-src`, y solo si el build de producción no funciona sin ella. El disparador es verificable: estilos bloqueados en la consola del navegador por una violación de la CSP que impide renderizar la interfaz, no un fallo de `vite build`. ACO-054 no decide la excepción: la aplica solo si se produce ese bloqueo, demuestra la violación en la consola y documenta la causa en su PR con la evidencia. Si el build funciona con `style-src 'self'`, la cabecera no lleva la excepción. Cualquier otra excepción, en `style-src` o en cualquier otra directiva, exige una decisión nueva.

**4. Orígenes exactos: delegación acotada.** El origen del frontend y el de Keycloak aún no existen: el dominio se contrata en ACO-054 (ADR-026). ACO-054 fija sus valores exactos dentro de estos límites: en `connect-src` solo pueden aparecer el origen propio y el de Keycloak; en `default-src`, `script-src`, `style-src` y `form-action`, solo el propio. El origen de Keycloak aparece en `connect-src` solo si difiere del propio; si el proxy lo sirve en el mismo host, lo cubre `'self'` y no se añade. Cualquier otro origen, comodín o excepción exige una decisión nueva. Es la delegación técnica acotada del Plan de Trabajo §4: la política se fija aquí y ACO-054 solo elige los valores dentro de los límites.

**5. `frame-src 'none'` como condición.** La aplicación no se incrusta y la renovación de la sesión usa el refresh token (ADR-029), no un iframe. Activar la renovación por iframe —el llamado *silent login*— exigirá una decisión nueva, porque necesitaría `frame-src` para Keycloak y abriría un canal que hoy está cerrado.

**6. Prueba de regresión y evidencia.** No basta con que la cabecera esté escrita en la configuración. ACO-054 deja un comando reproducible que consulta la respuesta servida y falla si falta la cabecera, si `script-src` contiene `'unsafe-inline'` o `'unsafe-eval'`, o si aparece un origen no permitido. La evidencia va en su PR. El primer recorrido completo sobre el entorno servido por Caddy (ACO-054) confirma que login, renovación y llamadas al API funcionan sin violaciones de CSP en la consola. Si el arnés E2E de ACO-033 (#38, ADR-019) está disponible, la prueba de humo se integra en él.

**7. Alcance de la cabecera.** Solo el frontend. La página de login de Keycloak pertenece a Keycloak y sus cabeceras no se tocan aquí. El API sirve JSON y no necesita CSP. Las demás cabeceras de seguridad (HSTS, `X-Content-Type-Options`, `Referrer-Policy`, `Permissions-Policy`) quedan fuera de esta decisión.

## Alternativas consideradas

- **Mantener `Report-Only` de forma permanente.** Descartada: no protege. #73 pide CSP operativa antes de usuarios reales.
- **`script-src 'self' 'unsafe-inline'`.** Descartada: permite el script inyectado y anula la defensa.
- **Entregar la CSP con `<meta http-equiv>`.** Descartada: no cubre `frame-ancestors` y es más fácil de eludir; la cabecera es la vía.
- **Aplicar la CSP en la aplicación o en el servidor de estáticos en vez de en Caddy.** Descartada: Caddy es el punto único de entrada (ADR-026 §5) y la cabecera debe cubrir también las rutas del SPA y las respuestas de error; el servidor de estáticos queda sustituible.
- **Añadir `'unsafe-inline'` también a `script-src` para no romper nada.** Descartada: convierte la CSP en decorativa.
- **Aprovechar para fijar también HSTS y el resto de cabeceras.** Fuera de alcance: otra decisión; no se mezcla.
- **Admitir cualquier origen de Keycloak en `connect-src`.** Descartada: el punto 4 acota los orígenes a los dos que existen; un origen de más exige una decisión nueva.

## Consecuencias

- **ACO-054 tiene que existir como ficha antes de implementar.** Implementa solo lo aprobado: la cabecera en Caddy, las directivas, el matcher y el comando de regresión. No decide la política ni la excepción.
- **#165 es prerrequisito.** Sin el build de producción servido no hay respuesta a la que aplicar la cabecera; el trabajo de #165 es anterior al de la CSP dentro de ACO-054.
- **La demo del 21 de diciembre es interna, en local y con documentos sintéticos (#254)**, y por tanto no depende de la CSP para celebrarse. La condición no se relaja: ADR-029 §6 y este ADR la mantienen para cualquier uso con usuarios reales, y la revisión de ACO-056 confirma que no se usan sin ella.
- **La configuración de Caddy crece un matcher explícito y una cabecera.** Va en un fragmento propio y con la prueba de regresión al lado, para que no se pierda en la siguiente edición del proxy.
- **La excepción de `style-src` puede no aplicarse nunca.** Si el build funciona sin ella, la cabecera sale con `style-src 'self'` y no queda deuda; si se aplica, queda la evidencia en la PR de ACO-054.
- **La prueba de humo puede acabar en ACO-033.** Si el arnés E2E de ADR-019 está disponible, la comprobación de login, renovación y API sin violaciones se integra allí y no se duplica.
- **No hay dependencias nuevas.** La cabecera se sirve desde Caddy, que ya está decidido; la prueba se ejecuta con las herramientas que ya usa la CI.

## Fuera de esta decisión

- El dominio, el certificado, el servidor de estáticos y el despliegue: ADR-026 y ACO-054.
- La configuración del cliente OIDC para el dominio de producción (`redirect_uri`, orígenes permitidos): ACO-054.
- Las cabeceras de seguridad distintas de la CSP y la CSP de Keycloak.
- El BFF y el cambio de `sessionStorage`: fuera de #73.
- La rotación y la duración de la sesión: ADR-029 y ACO-053.
- La excepción de `style-src`: ya está aprobada en el punto 3; ACO-054 la aplica o no, pero no la reabre ni la amplía.

## Documentos afectados

- **`docs/aco/ACO-054.md`**: no existe todavía. Debe recoger esta política, el matcher, el comando de regresión y la comprobación de ACO-056, y citar este ADR como fuente de lo que implementa.
- **Documento Operativo Sprint 2 §6, fila de ACO-054**: la fila dice «VPS y frontend desde el build de producción» y no menciona la CSP. La fila de seguimientos abierta por #234 ya tiene ese vehículo; este ADR no la duplica.
- **Plan de Trabajo §9, registro de ADR**: añadir ADR-032 en la próxima revisión de fuentes, junto con ADR-029, ADR-030 y ADR-031.
- **Arquitectura del Sistema §13**: la política concreta de CSP pasa a estar decidida; la cuestión de seguridad correspondiente deja de estar abierta cuando se actualice la fuente.
- **Issue #235**: se cierra con la PR de este ADR.
