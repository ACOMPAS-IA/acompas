# ADR-029 — Rotación y revocación de refresh tokens y duración de la sesión

Estado: aprobado

Sustituido por: —

Origen: Issue #218, vehículo del ADR, y decisión conjunta #73, adoptada el 27 de noviembre de 2026. El veredicto favorable de L0C84 (27 nov, 14:37) aceptó los puntos 1–5 y propuso el 6 (CSP), que se incorporó; la decisión se cerró el mismo día y no abre una nueva ventana de 48 h. La implementación es de ACO-053 (#186): este ADR no toca el realm, el frontend ni el backend. ACO-012 P8 usó los valores por defecto de Keycloak porque ADR-011 dejó fuera los valores de expiración; ACO-018 P4 fijó `sessionStorage` y pidió la CSP y la rotación como seguimientos del Sprint 2. El criterio de almacenamiento de ACO-053 se corrige junto con este ADR.

Relacionados: ADR-011 (autenticación y autorización; deja fuera los valores de expiración), ADR-016 (retirada de `offline_access`), ADR-018 (rol por defecto tras la importación), ADR-026 (VPS y despliegue de la demo); ACO-012 (P8), ACO-018 (P4), ACO-053 (implementación), ACO-054 (CSP), ACO-056 (demo); #73, #122 (renovación concurrente), #72 (lista negra), #186, #218 y #235 (CSP).

## Contexto

ADR-011 fijó Keycloak self-hosted con OpenID Connect, 2FA obligatorio, JWT validado en el backend y roles paciente y administrador, pero dejó fuera «valores de expiración de tokens y claims del JWT» y «flujo OIDC concreto y configuración de clientes y realms». ACO-012 P8 aprobó los valores por defecto de Keycloak —access token 300 s, inactividad 1800 s y sesión máxima 36000 s— y no activó la rotación de refresh tokens, porque fijarlos entonces sin una fuente habría sido una decisión de seguridad. El riesgo se aceptó para el Sprint 1 por el contexto: entorno local, datos sintéticos, usuarios de lista blanca y TOTP obligatorio.

ACO-018 P4 confirmó que el cliente guarda la sesión en `sessionStorage` —nada en `localStorage`, cookies ni servidor— y aceptó el riesgo residual de XSS para el piloto. Dejó dos seguimientos para el Sprint 2: la CSP y la rotación del refresh token. #73 recogió esa deuda y la decisión se adoptó el 27 de noviembre de 2026, con el punto 6 (CSP) añadido a partir de la precisión de L0C84.

El contexto previsto para diciembre cambia: la demo deja de ser local y prevé usuarios reales y documentos reales con las salvaguardas de ADR-008. De las cuatro patas que justificaban los valores del Sprint 1, la primera —el entorno local— desaparece. Sin rotación, el refresh token es un pase de hasta 10 horas que solo se corta cerrando la sesión en Keycloak; con rotación, cada renovación emite un token nuevo y el anterior deja de servir, salvo el margen de una reutilización.

Estado del repositorio en el momento de redactar este ADR: el realm importado fija `accessTokenLifespan = 300`, `ssoSessionIdleTimeout = 1800` y `ssoSessionMaxLifespan = 36000`, y no activa `revokeRefreshToken` ni fija `refreshTokenMaxReuse`; el cliente OIDC guarda `userStore` y `stateStore` en `sessionStorage`. El criterio anterior de ACO-053 decía que «el refresh token no queda en un almacenamiento inseguro», que no se puede cumplir sin un BFF; la misma PR lo reescribe con lo que fija este ADR.

La decisión no depende de que el VPS esté contratado: la rotación se puede implementar y probar en local. La condición de la CSP sí depende de ACO-054, que aún no tiene ficha; el punto 6 fija la condición y el gate, y la política concreta se decide en #235, abierta el 6 de diciembre. El supuesto de que en diciembre haya usuarios reales y de que el VPS esté listo sigue siendo lo que el revisor debe comprobar.

## Decisión

**1. Rotación de refresh tokens activada.** En el realm, `revokeRefreshToken` se activa y `refreshTokenMaxReuse` queda en `1`: cada renovación emite un token nuevo y el anterior deja de servir, salvo una reutilización tolerada. Ese margen absorbe dos renovaciones simultáneas sin cerrar la sesión; tres no, y no basta por sí solo: con rotación, el cliente debe sustituir el refresh token guardado por el más reciente. Si una respuesta antigua lo sobrescribe, la siguiente renovación puede fallar. #122 debe probar las dos cosas: que dos llamadas concurrentes comparten una sola renovación y que el cliente conserva el token más reciente. Cuando #122 esté probado, ACO-053 baja `refreshTokenMaxReuse` a `0` y el refresh token pasa a ser de un solo uso.

**Transición a `refreshTokenMaxReuse = 0`.** La ejecuta ACO-053 en la misma PR que prueba #122, y la habilitan cuatro comprobaciones: dos llamadas concurrentes ejecutan una sola renovación y reciben el mismo token; la promesa se limpia en `finally`; un fallo transitorio —red, tiempo de espera o 5xx— devuelve `null` y permite reintentar, mientras que un `invalid_grant` por token revocado, reutilizado o caducado es terminal: se descarta la sesión y se pide un login nuevo, sin reintentos; y el cliente conserva el refresh token más reciente. La evidencia incluye el test de los dos tipos de error y la comprobación de que el realm importado y el realm en marcha tienen `revokeRefreshToken: true` y `refreshTokenMaxReuse: 0`; si alguno no los tiene, la transición no está hecha.

**2. Sesión máxima de 10 horas e inactividad de 30 minutos.** Se mantienen `ssoSessionMaxLifespan = 36000` y `ssoSessionIdleTimeout = 1800`. Cubren una jornada; el límite efectivo es la inactividad, no el máximo.

**3. Access token de 5 minutos y validación stateless.** Se mantiene `accessTokenLifespan = 300`. El backend sigue validando el JWT por firma y expiración, sin introspección en cada petición: la introspección cambiaría el contrato del backend y añadiría una llamada por petición, y no corresponde a esta decisión.

**4. Logout y cambio de contraseña.** ACO-053 documenta y prueba tres casos con el comportamiento real de Keycloak: (a) un refresh con el refresh token anterior al logout falla; (b) un refresh con el refresh token anterior al cambio de contraseña se prueba y se documenta; si Keycloak lo acepta, ACO-053 se detiene y el caso se lleva a #73 antes de aceptar ese comportamiento; (c) un access token emitido antes del logout o del cambio se acepta hasta su expiración, como máximo 5 minutos, y después se rechaza. No se promete revocación inmediata de los access tokens ya emitidos.

**5. El refresh token vive solo en `sessionStorage`.** Se mantiene ACO-018 P4: `userStore` y `stateStore` en `sessionStorage`, nada en `localStorage`, cookies ni servidor. `sessionStorage` es accesible desde JavaScript, así que un XSS puede leer el refresh token; es un riesgo aceptado, no una garantía. La rotación reduce el daño de un token robado, pero no lo elimina: un access token robado sigue valiendo como máximo 5 minutos. La rotación no impide que un XSS use el token en el momento en que lo lee; limita su reutilización posterior. La CSP es la defensa principal, no la rotación. El criterio de almacenamiento de ACO-053 se lee así: «el refresh token se guarda solo en `sessionStorage` (ACO-018 P4), con el riesgo de XSS aceptado y documentado, y la CSP de ACO-054 es condición antes de usuarios reales».

**6. La CSP de ACO-054 es condición antes de usuarios reales.** La CSP es la defensa principal frente al XSS que puede leer el refresh token; la rotación es una reducción del daño, no la defensa principal. No hay usuarios reales sin la CSP operativa. La política concreta —el mínimo verificable, las directivas y las excepciones— es una decisión de seguridad aparte: se aprueba en su propio ADR o decisión conjunta antes de que ACO-054 la implemente, y ACO-054 ejecuta solo lo aprobado, sin decidirlo en su ficha. El gate lo confirman la revisión de ACO-054 —que implementa lo aprobado— y la de ACO-056 —que la demo no usa usuarios reales sin esa confirmación—. Como ACO-056 depende de ACO-054, la condición alcanza a la demo de diciembre.

## Alternativas consideradas

- **Mantener los valores por defecto y sin rotación (P8).** Descartada: la aceptación del Sprint 1 se apoyaba en un entorno local con datos sintéticos, usuarios de lista blanca y TOTP; en diciembre el entorno deja de ser local y la primera pata desaparece. Sin rotación, un refresh token robado sirve hasta que termina la sesión, como máximo 10 horas.
- **`refreshTokenMaxReuse = 0` desde el primer día.** Descartada por ahora: con dos renovaciones simultáneas, la segunda usaría un token ya rotado y cerraría la sesión. #122 todavía no está probado. El valor 1 absorbe dos renovaciones, pero no sustituye la conservación del token más reciente; cuando #122 comparte la promesa y el cliente conserva ese token, se baja a 0.
- **BFF con cookies `httpOnly`.** Es la defensa de fondo frente a XSS, pero añade un componente y cambia la arquitectura del cliente, el contrato con el backend y el despliegue. Es otra decisión y otro ACO; no entra en #73.
- **Invalidar todas las sesiones al cambiar la contraseña.** No se decide aquí: si la prueba muestra que el refresh token anterior sobrevive, el caso se lleva a #73, que puede optar por invalidar todas las sesiones. Queda fuera de esta decisión.
- **Fijar el mínimo de CSP en este ADR.** Descartada: es una decisión de seguridad que necesita su propio ADR o decisión conjunta; este ADR fija la condición y el gate, no la política.
- **Introspección del token en cada petición.** Descartada: cambia el contrato del backend, añade una llamada por petición y no es necesaria para los valores que fija este ADR. La validación stateless se mantiene.
- **Acortar la sesión máxima o la inactividad.** Descartada: 10 horas cubren una jornada y el límite efectivo son los 30 minutos de inactividad. Acortar más no aporta protección proporcionada.
- **Guardar el refresh token en `localStorage` o en cookies.** Descartada: `localStorage` persiste entre pestañas y sesiones, y las cookies exigen CSRF y un diseño que el cliente público no tiene. ACO-018 P4 fija `sessionStorage`.
- **Confiar solo en la CSP y no rotar.** Descartada: la CSP es la defensa principal, pero la rotación reduce el daño de un token ya leído. Las dos medidas son complementarias.

## Consecuencias

- **#122 pasa de mejora a requisito.** Con `refreshTokenMaxReuse = 1` se absorbe una reutilización, pero no basta: el cliente debe conservar el token más reciente y no dejar que una respuesta antigua lo sobrescriba. #122 prueba las dos cosas: la renovación única y la conservación del token. También distingue el error transitorio del terminal: un `invalid_grant` no se reintenta. Sin todo ello, la rotación puede cerrar sesiones válidas o dejar al cliente reintentando contra un token muerto. ACO-053 incluye #122 y, cuando esté probado, baja el valor a 0.
- **La estimación de ACO-053 (8–10 h) puede moverse** al entrar la rotación con #122. Es un ajuste de la matriz del Documento Operativo y lo firma la persona responsable del ACO.
- **El logout no revoca el access token ya emitido.** El backend lo acepta hasta que expira, como máximo 5 minutos. Se acepta por escrito; la revocación inmediata exigiría introspección o un BFF, que quedan fuera.
- **El cambio de contraseña puede dejar vivo el refresh token anterior.** No se acepta aquí: si la prueba lo confirma, ACO-053 se detiene y el caso se lleva a #73 antes de aceptar ese comportamiento.
- **El riesgo de XSS sigue existiendo.** El refresh token está en `sessionStorage`; la rotación limita la reutilización posterior pero no impide que un XSS use el token mientras está vigente. La CSP es la defensa principal. No hay usuarios reales sin la CSP.
- **La CSP tiene un gate y un vehículo propio.** La política concreta se aprueba en su propio ADR o decisión conjunta antes de ACO-054; ACO-054 implementa solo lo aprobado y no lo decide en su ficha. La revisión de ACO-054 confirma la implementación y la de ACO-056, que la demo no usa usuarios reales sin ella. ACO-054 debe tener ficha antes de ejecutar la parte de CSP y antes de permitir usuarios reales.
- **No hay dependencias nuevas.** La rotación y los valores se configuran en Keycloak; la promesa compartida se implementa con el cliente OIDC que ya está en el frontend.
- **ADR-011 no se toca.** Este ADR rellena el hueco que ADR-011 dejó («valores de expiración de tokens»), no la sustituye. El flujo OIDC, los clientes y el resto del realm siguen en ADR-011 y ACO-012.
- **El realm no distingue roles.** Los valores se aplican a pacientes y administradores; una duración distinta para un rol sería otra decisión.
- **La condición de la CSP depende de ACO-054.** La rotación se puede implementar y probar en local; la demo con usuarios reales no se celebra sin la CSP. El supuesto de que el entorno deja de ser local en diciembre y de que el VPS esté listo depende de ACO-054; el revisor debe comprobarlo.
- **El criterio de ACO-053 se corrige en esta PR.** `main` deja de pedir un almacenamiento seguro sin BFF: el criterio pasa a `sessionStorage`, riesgo de XSS aceptado y CSP como condición.

## Fuera de esta decisión

- **BFF con cookies `httpOnly`** y cualquier cambio del cliente que sustituya `sessionStorage`.
- **Introspección del token en cada petición** y la revocación inmediata de access tokens ya emitidos.
- **La implementación:** valores del realm, `docker-compose.yml`, `authService`, pruebas y documentación de logout y cambio de contraseña son de ACO-053 (#186), con #72 y #122.
- **La política concreta de CSP:** el mínimo verificable, las directivas, las cabeceras y las excepciones se aprueban en su propio ADR o decisión conjunta; ACO-054 solo implementa lo aprobado. Este ADR fija la condición y el gate.
- **La aceptación del riesgo si el refresh token anterior sobrevive al cambio de contraseña:** #73, si la prueba lo confirma.
- **El flujo OIDC, los clientes y el resto de la configuración del realm:** ADR-011 y ACO-012.
- **La lista negra de contraseñas y la política de contraseñas:** #72 y ACO-053.
- **Una duración de sesión distinta para administradores:** el realm aplica los mismos valores a todos los usuarios; una excepción sería otra decisión.

## Documentos afectados

- **`docs/aco/ACO-053.md`**: el criterio de almacenamiento y el de revisión, corregidos en la misma PR; incluye la comprobación conjunta de `revokeRefreshToken` y `refreshTokenMaxReuse`, la distinción entre error transitorio y terminal y la condición de parada del cambio de contraseña.
- **Plan de Trabajo §9, registro de ADR:** añadir ADR-029 en la próxima revisión de fuentes. La fila de seguimientos abierta por #192 («faltan los ADR desde el 019») ya tiene ese vehículo; este ADR no la duplica.
- **ADR o decisión conjunta de CSP:** debe aprobar el mínimo verificable, las directivas y las excepciones antes de ACO-054. Se decide en #235, abierta el 6 de diciembre; no se abre en esta PR.
- **Ficha de ACO-054:** debe existir antes de ejecutar la parte de CSP y antes de permitir usuarios reales; implementa la política que apruebe su ADR o decisión conjunta y no la decide. ACO-054 aún no tiene ficha; la fila de seguimientos correspondiente lo recuerda.
- **Issue #73:** si la prueba del cambio de contraseña muestra que el refresh token anterior sobrevive, se abre allí la decisión de aceptarlo o invalidar todas las sesiones.
- **Revisión de ACO-056:** confirma que la demo no usa usuarios reales sin la confirmación de ACO-054.
- **Documento Operativo Sprint 2 §6, fila de ACO-053:** la estimación puede moverse al entrar la rotación con #122; el ajuste lo firma la persona responsable.
