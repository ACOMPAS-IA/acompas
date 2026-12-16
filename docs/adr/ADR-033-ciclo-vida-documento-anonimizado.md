# ADR-033 — Ciclo de vida del documento anonimizado: límite, retención y borrado

Estado: aprobado

Sustituido por: —

Origen: Issue #138, «cuántos documentos guardar por paciente, cuánto tiempo y qué pasa al superar el límite», cerrada el 18 de noviembre de 2026 con la opción A1 aprobada, vencido el plazo de 48 h sin objeción. El cierre deja encargado este ADR y lo declara dependencia de la ficha de guardado del bloque de varios documentos (#139); la Issue #257 es su vehículo. Documento Operativo Sprint 2 §6: fila ACO-043 (8–10 h, Miguel con revisión de Luis), que entra en la cadena de la demo del 21 de diciembre (#254); fila ACO-046, que muestra el estado de límite; y ACO-040, que espera esta decisión para el borrado por documento y está traspasado al Sprint 3 (#254). Este ADR no reabre el qué: recoge lo decidido en #138 y registra los pocos puntos que la decisión no fijó. No abre decisión conjunta aparte: el merge es la aprobación, con el plazo de 48 h del Plan de Trabajo §9, y la revisión de la PR hace de objeción.

Relacionados: ADR-005 (el original no se persiste), ADR-008 (sin datos reales hasta las salvaguardas), ADR-012 (qué se conserva del original y qué se va con la fila), ADR-013 (anonimización y documento retenido), ADR-022 (texto canónico, posiciones y hash; remite aquí el ciclo de vida), ADR-024 (registro de auditoría), ADR-025 (borrado por documento y derecho al olvido), ADR-026 (VPS, entornos y copias), ADR-027 (Nivel 3), ADR-030 (el texto anonimizado se guarda en PostgreSQL, en `DOCUMENTO.texto_anonimizado`); ACO-030, ACO-036, ACO-038, ACO-040, ACO-043, ACO-044, ACO-046; #138, #139, #172, #254, #256, #261.

## Contexto

El bloque de varios documentos (#139) empieza por el guardado: hoy, cuando alguien sube un segundo informe, el primero desaparece del flujo, y el paciente oncológico no tiene un informe sino una historia. El backend ya admite **tres documentos por petición** (`MAX_DOCUMENTS = 3`, ACO-030), pero eso es el contrato de la conversación, no un límite de almacenamiento. Los documentos pertenecen a `PACIENTE` y se comparten entre todas las sesiones, así que el límite es por paciente.

Guardar obliga a decidir cuánto se guarda, cuánto tiempo y qué pasa al llegar al tope. Sin esa decisión, la biblioteca del paciente no tiene techo y el coste por turno tampoco: el S2 enviará **todos** los documentos guardados y validados en cada turno (punto 7). #138 la tomó y dejó escrito que requería ADR, porque afecta a datos de pacientes y a más de un área.

Cuatro decisiones aprobadas esperaban a esta:

- **ADR-012** fija que el hash del fichero original vive en la fila del documento, que se borra con ella y que entonces el mismo fichero puede volver a subirse.
- **ADR-022 §4** fija que el texto canónico se guarda de forma estable con su hash, que se borra con el documento y que el ciclo de vida, el límite y la retención «siguen siendo suyos» (#138).
- **ADR-025 §8** fija el borrado por documento: etiquetas, fila `DOCUMENTO` y su texto, sin tocar `PACIENTE`, `SESION`, `MENSAJE` ni Keycloak.
- **ADR-030** sitúa el texto anonimizado en `DOCUMENTO.texto_anonimizado`, una columna de la fila del documento, y retira `ruta_almacen`.

Estado del repositorio al redactar este ADR: `DOCUMENTO` tiene `paciente_id`, `hash_fichero` con `UNIQUE (paciente_id, hash_fichero)`, `hash_texto_anonimizado`, `posiciones_validas`, `estado_anon` (`pendiente` y `validado`), `validado_en` y `creado_en`; no hay columna de caducidad, y no hace falta: el punto 6 no se representa en el esquema. Todavía no hay repositorios de documento (ACO-043). La conversación envía hoy un solo documento por turno, y el límite de la petición sigue en tres.

## Decisión

**1. Tres documentos por paciente, provisional para el S2.** Un paciente guarda como máximo **tres** documentos. El número no sale de `MAX_DOCUMENTS` —es una coincidencia—, sino de que en el S2 se enviarán todos los documentos guardados y validados en cada turno (punto 7) y conviene acotar el coste y el alcance. Es provisional: se reabre cuando el panel del S3 traiga biblioteca y selección, o cuando la demo o el piloto pidan más de tres (punto 9).

**2. Se aplica en el backend, y nada se sustituye en silencio.** La comprobación del límite vive en el servidor, no solo en la interfaz. El alta que dejaría al paciente con más de tres se **rechaza**; el sistema no borra ni reemplaza el documento más antiguo para hacer sitio, y el rechazo no deja fila, ni texto, ni copia del original, que tampoco se guarda (ADR-005). El rechazo es distinguible de un fallo genérico para que la interfaz pueda mostrar el estado de límite; el código de error y la forma de la respuesta son de ACO-043.

**3. Ocupa plaza toda fila de `DOCUMENTO` del paciente, sea cual sea su estado.** Un documento pendiente de la revisión manual del Nivel 3 cuenta igual que uno validado, y uno con `posiciones_validas = false` sigue contando mientras exista. El límite es de almacenamiento, no de uso: contar solo los validados dejaría sin techo las filas pendientes. La contrapartida es que el estado de límite tiene que explicar qué hay guardado y qué se puede liberar (punto 5).

**4. La comprobación y el alta, en el mismo acto.** El límite se comprueba y el documento se escribe en la misma transacción, de modo que dos altas simultáneas no puedan dejar más de tres. El mecanismo —bloqueo, restricción o comprobación serializada— es de ACO-043; lo que este ADR fija es el resultado: nunca cuatro.

**5. Al llegar al tope se pide al paciente que libere una plaza.** La interfaz muestra el estado de límite, dice cuántos documentos hay y ofrece el camino para borrar uno. Hasta que ACO-040 esté operativo (Sprint 3, #254), no hay forma de liberar una plaza; el estado de límite lo dice y remite al canal de ACANPAN. Cuando ACO-040 esté operativo, el borrado lo dispara el administrador por el servicio autenticado, porque la petición del paciente con su propia pantalla no es criterio de su sprint; cuando el borrado termina, la plaza queda libre y el mismo fichero puede volver a subirse, porque el hash se fue con la fila (ADR-012; ADR-025 §8).

**6. Sin caducidad automática en el S2.** El documento se conserva mientras la cuenta esté activa, hasta que el documento se borre (ACO-040) o el paciente ejerza el derecho al olvido (ADR-025). No hay plazo, ni TTL, ni columna de vencimiento, ni job que purgue documentos: nada que programar y nada que pueda borrar un informe por el paso del tiempo sin que nadie lo pida.

**7. En el S2 se envían en cada turno todos los documentos guardados y validados del paciente.** Hoy el frontend envía el único documento que tiene en memoria; enviar los guardados es un cambio cuyo vehículo es ACO-044 (#261); cómo cambia la petición de conversación —el nombre de cada documento, o que el servidor cargue los guardados y validados— lo fija su ficha. Por eso el tope de tres acota también el coste. Elegir hasta tres entre los guardados exige una biblioteca con selección, que es del panel del S3; no se decide aquí.

**8. RAG queda fuera del S2.** No es una alternativa de esta decisión: la fuente lo sitúa en S3+ y añadiría un componente que exige su propio ADR y su decisión conjunta. La tabla `FRAGMENTO_RAG` existe desde ACO-038 y queda vacía. La palanca de coste prevista es la caché de prompts (#172), fuera del Sprint 2 según el plan vigente, con medición antes y después; su ciclo de vida no se decide aquí.

**9. Cuándo se reabre.** Cuando el panel del S3 introduzca biblioteca y selección, o cuando la demo o el piloto pidan más de tres documentos por paciente. No por coste por conversación: eso es #172.

**10. Decisiones nuevas que este ADR registra.** #138 no fijó estos cuatro puntos; se registran aquí, con el mismo criterio que ADR-022 §5: entran en este ADR y se aprueban con él, la revisión de la PR hace de objeción con el plazo de 48 h del Plan de Trabajo §9, y si la revisión considera que alguno es una cuestión de arquitectura abierta, no se aprueba dentro del ADR y pasa a decisión conjunta antes de implementarse.

- **Los documentos pendientes y los inválidos ocupan plaza** (punto 3). Alternativa descartada: contar solo los validados, que no acota el almacenamiento.
- **El rechazo por límite es atómico con el alta y distinguible por la interfaz** (puntos 2 y 4). Alternativa descartada: comprobar en la interfaz y dejar el servidor sin red, que permite saltarse el tope.
- **En el S2 no hay forma de liberar una plaza: ACO-040 está traspasado al Sprint 3 (#254)** (punto 5). Alternativa descartada: adelantar el autoservicio del paciente al S2, que amplía el alcance de ACO-040 y necesita decisión conjunta.
- **El tres no se expone como parámetro de despliegue.** Cambiarlo es reabrir esta decisión, no tocar una variable de entorno: un valor decidido que se cambia sin pasar por la revisión deja de estar decidido. ACO-043 decide dónde vive el valor en el código.

## Alternativas consideradas

- **No poner límite por paciente en el S2 (A4 de #138).** Descartada: sin techo, el S2 enviará todos los documentos guardados y validados en cada turno (punto 7) y el coste y el tamaño de la biblioteca quedan sin control hasta el S3.
- **Sustituir el documento más antiguo al llegar al tope.** Descartada: es un borrado silencioso de un dato clínico. La historia del paciente no es una caché.
- **Límite por conversación en vez de por paciente.** Descartada: los documentos pertenecen al paciente y se comparten entre sesiones; un límite por conversación no acota lo almacenado.
- **Cinco o diez documentos.** Descartada: el modelo de envío multiplica el contexto y el coste de cada turno por el número de documentos, y el S2 no tiene selección que lo contenga.
- **Caducidad automática a un plazo fijo.** Descartada por #138: en el S2 no hay caducidad; el borrado es una acción, no el paso del tiempo. Un plazo fijo se puede decidir cuando haya biblioteca y el paciente pueda elegir qué conserva.
- **Borrado lógico, con una marca de borrado en la fila.** Descartada: ADR-025 verifica cero filas del UUID, y una fila marcada conserva el hash y bloquearía volver a subir el mismo fichero (ADR-012).
- **Comprobar el límite solo en el frontend.** Descartada por #138: la interfaz se puede saltar y el tope tiene que valer en el servidor.
- **RAG ahora (A2 de #138).** Descartada por fuentes: la interfaz lo sitúa en S3+ y añade un componente que exige ADR y decisión conjunta.
- **Autoservicio del paciente en el S2.** Descartada por alcance: ACO-040, traspasado al Sprint 3 (#254), declara que la petición del paciente con su propia pantalla no es criterio del sprint y llega después. Adelantarlo sería un cambio de alcance y una decisión conjunta, no una lectura de este ADR.

## Consecuencias

- **ACO-043 implementa el límite y el rechazo.** Comprueba y escribe en la misma transacción, guarda el texto canónico con su hash y no deja fila cuando rechaza. Su ficha concreta el código de error, el mensaje y el mecanismo de serialización.
- **ACO-040 libera la plaza cuando esté operativo (Sprint 3).** El borrado por documento de ADR-025 §8 es el único camino que devuelve el hueco; el evento `documento_borrado` queda en la auditoría (ADR-024). En el S2 no hay borrado operativo; en su sprint lo dispara el administrador según la ficha de ACO-040.
- **ACO-046 muestra el estado.** La pantalla del paciente dice cuántos documentos hay, cuál es el tope y por dónde se pide el borrado. Los textos y el diseño son suyos.
- **ACO-044 cita por el nombre genérico y distingue los nombres repetidos.** El catálogo `TIPO_DOCUMENTO` nace vacío (ACO-038) y la subida no pide el tipo, así que dos documentos del mismo día pueden llamarse igual; ACO-044 es también el vehículo del envío de todos los documentos guardados y validados (punto 7).
- **Para el límite no hay migración ni columna nueva.** El esquema de ACO-038 ya tiene lo necesario (`creado_en`, `estado_anon`, `posiciones_validas`); la retención sin caducidad no se representa en una columna y el límite es de aplicación, no de esquema. La migración de ACO-043 —añadir `texto_anonimizado` y retirar `ruta_almacen`— es de ADR-030.
- **No hay dependencias nuevas.** Nada que añadir al stack: el límite es una comprobación. El borrado por documento está en ACO-040, traspasado al Sprint 3 (#254).
- **La demo del 21 de diciembre es local y se levanta con la base vacía.** Así que no depende del borrado: basta con que su recorrido use tres documentos o menos por paciente y que el entorno se recree entre ensayos (ADR-030 §6). Si llegara al tope, el estado de límite de ACO-046 tiene que decir el canal y la revisión de ACO-056 comprobarlo.
- **El coste por turno queda acotado por el número de documentos, no por su longitud.** Acotar el tamaño de cada documento y el del contexto es otra decisión y otro ACO.
- **Los documentos retenidos por baja confianza no entran.** No se guardan: el registro vive en `AUDITORIA_RETENCION` y no pasan por el Nivel 3 (ADR-013, ADR-024, ADR-027).
- **El borrado del documento no arrastra la conversación que lo citó.** Es un límite declarado de ADR-025 §8, no una tarea pendiente de este ADR.
- **El borrado de la cuenta borra todo.** `activo = false` desemboca en la secuencia de ADR-025 §3: no quedan documentos ni hashes que retengan un UUID.

## Fuera de esta decisión

- **La implementación del límite:** transacción, serialización, código de error, mensaje y contenido de la respuesta son de ACO-043.
- **La pantalla y los textos del estado de límite**, y el aviso del documento con posiciones inválidas: ACO-046.
- **El borrado por documento y el derecho al olvido**, con su verificación y su propagación a Keycloak: ADR-025 y ACO-040.
- **Dónde se guarda el texto anonimizado y con qué tecnología:** ADR-030 (`DOCUMENTO.texto_anonimizado`, PostgreSQL); el borrado lo verifica ACO-040 sobre la fila `DOCUMENTO`.
- **El ciclo de vida del registro de auditoría** (seis meses) y **el de las copias de seguridad** (la supresión las alcanza en 30 días): ADR-024 y ADR-026.
- **El documento retenido por baja confianza:** ADR-013 y ADR-024; no se guarda y no consume plaza.
- **RAG, el troceado y el modelo de embeddings:** S3+ y la cuestión abierta de la Arquitectura; `FRAGMENTO_RAG` queda vacía.
- **La coherencia de etiquetas entre documentos y las etiquetas nombradas por el paciente:** aplazadas por ADR-012; exigirían otro ADR.
- **El autoservicio del paciente para borrar:** no está en ACO-040, que deja la petición del paciente con su propia pantalla fuera de su sprint (Sprint 3, #254); si se quiere adelantar al S2, es un cambio de alcance y una decisión conjunta.
- **El valor definitivo del límite para el piloto y el S3:** se decide al reabrir esta decisión (punto 9).

## Documentos afectados

- **`docs/aco/ACO-043.md`** (ficha pendiente): recoge el límite, el rechazo atómico y distinguible, y la retención sin caducidad como criterios de aceptación.
- **`docs/aco/ACO-040.md`**: su «Fuera de alcance» declara que la decisión del ciclo de vida está pendiente y que bloquea el ACO; se corrige en esta PR, junto con las cuatro menciones al «artefacto almacenado» que ADR-030 sustituye por la fila `DOCUMENTO`, y la línea que citaba #138 y ADR-013 pasa a citar ADR-033. El borrado por documento que ya describe es el que liberará la plaza cuando ACO-040 esté operativo (Sprint 3).
- **`docs/aco/ACO-044.md`** (ficha pendiente, #261): recibe el envío en cada turno de todos los documentos guardados y validados, la cita por el nombre genérico con nombres repetidos y cómo cambia el contrato de la petición de conversación (punto 7).
- **`docs/aco/ACO-046.md`** (ficha pendiente): estado de límite, qué hay guardado y por dónde se pide el borrado.
- **Casos de Uso UC-04 (subida y límite) y UC-18/UC-07 (gestión y borrado), y `04-INTERFAZ` (pantalla 3 y estado de límite):** encargo a `acompas-fuentes` para la próxima revisión de fuentes.
- **Documento Operativo Sprint 2 §6:** la fila de ACO-043 y la nota del bloque de borrado, que hoy remite esta decisión a la ampliación de la ficha.
- **Plan de Trabajo §9, registro de ADR:** añadir ADR-033 en la próxima revisión de fuentes.
- **#139:** el punto «Resolver #138» deja de estar abierto; queda enlazado a este ADR.
- **#138:** cerrada; este ADR la formaliza y no la reabre.
