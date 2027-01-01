# ADR-034 — Borrado autoservicio del paciente, reintento acotado y textos de interfaz

Estado: aprobado

Sustituido por: —

Origen: Issue #278, decisión conjunta abierta el 22 de diciembre de 2026 con el plazo de 48 h del Plan de Trabajo §8. Recoge las decisiones tomadas al revisar el wireframe idealizado para enseñar a ACANPAN: el paciente elimina por sí mismo documentos y cuenta, con una vía administrativa que se conserva; un fallo de Keycloak se avisa y se reintenta en la propia aplicación, sin remitir al canal de ACANPAN; y los textos de límite dejan de mostrar el contador y el canal externo. El merge de esta PR es la aprobación.

Relacionados: ADR-001 (Keycloak custodia email↔UUID), ADR-005 (el original no se persiste), ADR-008 (sin datos reales hasta las salvaguardas), ADR-009 (lista blanca del piloto), ADR-011 (autenticación y roles), ADR-012 (qué se conserva del original), ADR-013 (anonimización y documento retenido), ADR-024 (registro de auditoría), ADR-025 (sustituido por este ADR), ADR-026 (VPS, copias y retención), ADR-030 (texto anonimizado en PostgreSQL), ADR-033 (límite, retención y borrado; se revisa su punto 5); ACO-033, ACO-040, ACO-044, ACO-046, ACO-058, ACO-059; #138, #196, #206, #254, #256, #258, #278.

## Contexto

ADR-025 fijó el borrado por documento y el derecho al olvido sobre un UUID, pero lo describió como una petición del paciente que en el Sprint 3 dispara el administrador; si falla el borrado de la cuenta en Keycloak, la respuesta decía «incompleto, pendiente» y remitía al canal de ACANPAN. ADR-033 §5 mantiene esa misma remisión al canal externo y reserva el borrado que libera una plaza al administrador.

Al preparar el wireframe idealizado para enseñar a ACANPAN se decidió que la aplicación futura no tenga que pasar por un canal externo ni por un administrador para que el paciente elimine sus propios documentos o su cuenta. Esto afecta a privacidad y seguridad, al contrato de API entre frontend y backend y a varios documentos, así que requiere decisión conjunta y ADR propios.

El repositorio todavía no tiene endpoints de borrado de documentos ni de cuenta. El modelo ya tiene `PACIENTE.activo` y el registro de auditoría tiene los eventos `documento_borrado` y `cuenta_borrada` (ADR-024). No hace falta añadir tablas ni columnas para las decisiones de este ADR.

## Decisión

**1. Dos operaciones autoservicio, además de la vía del administrador.** El paciente autenticado puede eliminar por sí mismo un documento propio por UUID y su propia cuenta por UUID. El administrador conserva además la capacidad de ejecutar las mismas dos operaciones sobre documentos y cuentas. El servicio comprueba la propiedad del UUID cuando actúa el paciente y el rol de administrador cuando actúa el administrador; la API y el contrato exactos son de ACO-040.

El borrado por documento sigue sin arrastrar la conversación que citó el documento: los mensajes solo caen con la cuenta. Los límites declarados en ADR-025 §1 y §2 se mantienen: `EMAIL_AUTORIZADO` no se toca; `PUBLICACION` y `FRAGMENTO_RAG` son corpus documental; `PACIENTE` no se borra y queda con UUID, `activo` y `creado_en`; `AUDITORIA` no se borra, se anonimiza; y un paciente con dos emails sigue siendo dos cuentas y dos UUID.

**2. La secuencia, la verificación y la auditoría no cambian.** Se mantiene la secuencia de ADR-025 §3: hijos antes que padres; por cada documento, `ETIQUETA_ANONIMIZACION` y el artefacto o texto anonimizado antes que la fila `DOCUMENTO` con sus hashes; después `PREFERENCIA_RESUMEN`, `CONSUMO_LLM`, `SOLICITUD_DESBLOQUEO_CREDITO` y `CREDITO_PACIENTE`; `PACIENTE.activo = false`; Keycloak mediante la Admin API; evento final en `AUDITORIA`; y anonimización de las filas de auditoría del UUID. La verificación de ADR-025 §5 sigue siendo la misma y la operación no se da por completada sin evento final con resultado `exito`.

Las dos operaciones siguen siendo idempotentes y el reintento se hace desde el principio, no por paso (ADR-025 §4). No hay cola ni máquina de estados. Cada intento puede dejar su `cuenta_borrada` con `resultado` real; ADR-024 §5 no deduplica y se acepta. El `actor_tipo` de los eventos de auditoría es `paciente` o `administrador` según quién ejecute la operación, y el registro no cambia (ADR-024).

**3. Fallo de Keycloak: aviso y reintento acotado mientras la operación siga pendiente.** Si el borrado de los datos locales termina y el borrado del usuario en Keycloak falla, la respuesta indica que la operación está incompleta y pendiente, no que se haya borrado. La aplicación muestra el aviso dentro de la propia aplicación y ofrece reintentar; no remite al canal de ACANPAN.

Para hacer posible ese reintento se añade una excepción acotada al rechazo de ADR-025 §6. Una petición autenticada de un UUID con `PACIENTE.activo = false` sigue rechazándose para cualquier operación, salvo la llamada al endpoint de reintento de la eliminación de la cuenta pendiente. Esa llamada:

- solo se admite con un JWT válido del mismo UUID mientras la cuenta siga con `activo = false` y el borrado en Keycloak siga pendiente (el usuario existe o su borrado devolvió 404 y falta cerrar la operación);
- solo puede ejecutar el reintento idempotente de la secuencia de borrado y el evento final; no permite leer datos, subir documentos, conversar ni ninguna otra operación;
- deja de estar disponible cuando el borrado termina; si se pierde la sesión o caduca el token antes de completar, el administrador termina el borrado por la vía administrativa.

No se añade cola, tabla, columna ni estado persistente nuevo: el estado pendiente se reconoce con `PACIENTE.activo = false` y la comprobación de Keycloak. A efectos de autorización, el backend no necesita distinguir una sesión concreta: cualquier JWT vigente de ese UUID, también el de un inicio de sesión posterior mientras el usuario exista en Keycloak, solo puede invocar el reintento idempotente, que no expone datos. Si el paciente vuelve a entrar mientras la cuenta está pendiente, la interfaz muestra el aviso de borrado pendiente con «Reintentar»; ACO-040 fija un código de rechazo propio para distinguirlo de una cuenta ya borrada. La autenticación y los roles de ADR-011 no cambian.

**4. Confirmación en la aplicación.** El borrado de un documento exige confirmación explícita antes de ejecutarse y advierte de que desaparece el documento y su texto anonimizado y de que la conversación que lo citó no se borra. La eliminación de la cuenta exige confirmación irreversible explícita en la aplicación: enumera lo que se elimina y no pide reautenticación con Keycloak ni una palabra escrita. La interfaz y sus literales exactos son de ACO-058.

Tras completar el borrado de la cuenta, la sesión se cierra. Si falla Keycloak, la interfaz mantiene el aviso y el botón de reintento mientras la sesión siga vigente, y los muestra de nuevo si el paciente vuelve a iniciar sesión con la cuenta pendiente; el resto de operaciones sigue rechazado por `activo = false`. No hay confirmación por correo: ACOMPAS no guarda el email (ADR-001).

**5. Límite de documentos y textos de interfaz.** El aviso de límite muestra exactamente «Has alcanzado el máximo de documentos que puedes guardar. Para liberar una plaza, elimina un documento desde Mi panel.», con el botón «Ir a Mi panel». No muestra «3 de 3» ni otro contador de plazas y no menciona el canal de ACANPAN. Desaparecen las menciones al canal de ACANPAN para borrar documentos o cuentas en todos los avisos de la interfaz, incluidas las posiciones inválidas y cualquier estado de error.

La cifra 3 y la regla de que toda fila de `DOCUMENTO` ocupa plaza siguen en ADR-033 §1–4; el rechazo atómico es de ACO-043. Lo que cambia es que el paciente puede liberar la plaza por sí mismo cuando quiera desde Mi panel, y que el aviso no le remite a un canal externo.

**6. Relación con ADR-025 y ADR-033.**

- **ADR-025 queda sustituido por este ADR.** Se mantienen su contexto, las definiciones de las dos operaciones y los límites de los puntos 1 y 2, la secuencia y verificación de los puntos 3 y 5, la propagación a Keycloak del punto 6, el registro de auditoría del punto 7 y el borrado por documento del punto 8. Cambian la titularidad de la iniciativa, el fallo de Keycloak y la remisión al canal de ACANPAN: el paciente puede iniciar y ejecutar el borrado, y el reintento se hace en la aplicación según el punto 3. En la PR de este ADR, `ADR-025` solo cambia sus campos «Estado» y «Sustituido por».
- **ADR-033 no queda sustituido.** Siguen vigentes el límite de tres, la retención sin caducidad, el rechazo atómico y el resto de sus puntos. Quedan sin efecto su punto 5 y las consecuencias que atribuyen el borrado al administrador, remiten al canal de ACANPAN o exigen mostrar cuántos documentos hay. El punto 5 se lee conforme a este ADR: el paciente elimina el documento o la cuenta por sí mismo desde la aplicación, con la vía administrativa también disponible, y la plaza queda libre al terminar. El aviso de que su punto 5 queda sin efecto se recoge en el registro de ADR del Plan de Trabajo §9 y en #279.
- **ADR-024, ADR-012, ADR-011 y ADR-026 no se editan.** La auditoría no cambia; el hash y el nombre genérico siguen en la fila del documento; la autenticación mantiene su flujo y solo recibe la excepción acotada del punto 3; las copias de seguridad mantienen la rotación y la supresión en 30 días como máximo.

## Alternativas consideradas

- **Mantener la petición con remisión al canal de ACANPAN.** Descartada: obliga al paciente a salir de la aplicación para algo que puede hacer dentro de ella y contradice el wireframe revisado para la demo.
- **Reintento automático en segundo plano con cola o estado persistente.** Descartada: el Plan de Trabajo §2 descarta colas mientras no haya una necesidad demostrada; el volumen del piloto no lo exige y añadiría esquema y máquina de estados.
- **Mantener la sesión completa tras borrar los datos locales.** Descartada: permitiría acceso a datos y operaciones después de que la cuenta esté desactivada; el reintento acotado solo puede completar el borrado.
- **Exigir reautenticación con contraseña y 2FA para eliminar la cuenta.** Descartada: añade un flujo y una dependencia con Keycloak que no se ha querido introducir; basta la confirmación irreversible explícita en la aplicación.
- **Retirar la vía del administrador.** Descartada: el administrador conserva la capacidad de borrar documentos y cuentas para operar el piloto y completar un pendiente si se pierde la sesión.
- **Contar cuántos documentos hay en el aviso de límite.** Descartada: el aviso debe decir que se ha alcanzado el límite y cómo liberar una plaza, sin «3 de 3» ni otro contador.

## Consecuencias

- **ACO-040** implementa el borrado de documento y de cuenta por paciente y por administrador, la autorización por propiedad o rol, la verificación, la auditoría, la propagación a Keycloak y la excepción acotada del reintento. Su ficha deja de decir que en el sprint lo dispara solo el administrador y que el fallo remite a ACANPAN.
- **ACO-058** implementa la interfaz y los textos: botón «Eliminar» por documento en Mi panel, pantalla 9 «Eliminar documentos y cuenta», confirmaciones, aviso y reintento, cierre de sesión, mensaje exacto de límite y retirada de menciones al canal de ACANPAN. Al borrar un documento reinicia la conversación en curso o avisa de que los ordinales se recalculan en cada turno (ACO-044 P4), para que una cita guardada en el cliente no pase a señalar otro documento. Sustituye los literales antiguos de ACO-046 y ACO-056 sin reabrir esas fichas.
- **ACO-033** amplía su recorrido E2E con el borrado de documento y cuenta, el fallo de Keycloak con aviso y reintento (también tras un inicio de sesión posterior), y la finalización por el administrador cuando se pierde la sesión.
- **Transición.** ACO-040 y ACO-058 entran juntos; hasta que exista el borrado autoservicio siguen los textos actuales y «Ir a Mi panel» no aparece en la interfaz.
- **Fuentes que hay que actualizar tras la aprobación:** Casos de Uso (UC-07, para que el paciente pueda ejecutar el borrado y no solo solicitarlo), Arquitectura del Sistema §11 si mantiene la remisión al administrador, Wireframes (pantallas 2 y 9 y sus móviles, que pasan a la próxima versión oficial mediante encargo a `acompas-fuentes`) y el registro de ADR del Plan de Trabajo §9. El Modelo E/R no cambia en esquema ni en secuencia; el arnés se regenera desde las fuentes y no se edita a mano.
- **Riesgo residual aceptado.** Sin reautenticación con Keycloak, una sesión abierta en un dispositivo compartido (familia, hospital) puede eliminar la cuenta de forma irreversible; se acepta a cambio de no introducir un flujo de reautenticación, y el paciente debe cerrar sesión en dispositivos ajenos.
- **No hay migración ni dependencias nuevas.** Se reutilizan `PACIENTE.activo`, las tablas y eventos de auditoría existentes y la Admin API de Keycloak que ya prevé ADR-025 §6.
- **No cambian** el límite de tres (ADR-033), la retención sin caducidad, la anonimización (ADR-013), la lista blanca (ADR-009), la autenticación (ADR-011) ni las copias de seguridad (ADR-026).

## Fuera de esta decisión

- La forma exacta de la API, los códigos HTTP y las rutas: ACO-040.
- El diseño visual y los literales completos de cada pantalla: ACO-058.
- El tema visual de Keycloak para las pantallas de acceso y 2FA: decisión visual separada y ACO-059; no cambia autenticación, 2FA, roles ni OIDC.
- La pantalla «Mis preferencias del resumen» y los nombres personalizados: quedan fuera de esta decisión; los alias no entran en el MVP y se consideran mejora futura.
- Las preferencias del resumen y su pantalla 7 siguen en el alcance del MVP; solo se omiten en el wireframe de demostración.
- La estrategia de copias de seguridad y la retención de sus copias: ADR-026.
- El borrado de datos ya enviados al proveedor del modelo: ADR-025 y Arquitectura §10.

## Documentos afectados

Casos de Uso UC-07; Arquitectura del Sistema §11; Wireframes pantallas 2 y 9 y sus móviles; Plan de Trabajo §9 (registro de ADR); `docs/aco/ACO-040.md`, `docs/aco/ACO-033.md` y las fichas nuevas `docs/aco/ACO-058.md` y `docs/aco/ACO-059.md`; arnés `03-REGLAS`, `04-INTERFAZ`, `07-INTERCAMBIO`, `08-PLAN` y `09-TESTS` (regenerado).
