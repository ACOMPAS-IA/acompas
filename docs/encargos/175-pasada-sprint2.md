# Encargo 175 — Pasada de documentación del Sprint 2

| Campo | Valor |
|---|---|
| Encargo | #175, pasada de documentación del Sprint 2 |
| Destinatario | La IA externa que edita los `.docx` de `acompas-fuentes` |
| Autoriza | La persona responsable de #175 |
| Repositorio de trabajo | `acompas-fuentes` (no `acompas`) |
| Entrega | Los seis ficheros de la sección 2, con la versión nueva |
| Fecha | 30 de noviembre de 2026 |

## 1. Qué se encarga y qué no

Se encarga aplicar, documento a documento, los cambios que ya están decididos en los ADR aprobados y en las Issues que se citan. Cada cambio lleva su texto de partida y su texto final. **El encargo no deja margen para redactar**: la IA externa aplica lo escrito, no decide, no amplía, no corrige de paso y no toca nada que no esté aquí.

Reglas de trabajo:

1. **Un documento cada vez, en el orden de la sección 3.** El orden no es indiferente: la Arquitectura fija el vocabulario y las demás lo reflejan.
2. **Si un texto de partida no aparece literalmente**, o aparece más de una vez y no se puede distinguir por el contexto indicado, se para ese documento y se devuelve sin tocar, señalando dónde falla. No se improvisa una equivalencia.
3. **No se toca ningún otro documento.** Quedan fuera el Plan de Proyecto, el Documento Operativo, el Inventario de Lecciones, los ADR, las fichas ACO y el arnés. Los ADR aprobados no se editan nunca.
4. **No se abre ningún frente nuevo.** Si al aplicar un cambio aparece una contradicción con otro punto del mismo documento, se anota en la entrega y se aplica solo lo encargado.
5. **Formato.** Se conservan estilos, tablas, figuras, saltos y numeración. No se dejan comentarios, control de cambios de Word, marcas de revisión ni texto resaltado. Se actualiza la versión en portada, en los pies y en el título del documento, allí donde aparezca.
6. **Control de cambios.** Cada documento gana una fila nueva al principio de su tabla, con la versión nueva y el resumen de la sección correspondiente. La fila nueva se escribe en el estilo de las anteriores.
7. **El `.md` no se escribe a mano.** La exportación la hace el agente después, con `pandoc`, y comprueba el diff contra este encargo.

## 2. Documentos y versiones

| Documento | Versión actual | Versión nueva | Fichero de entrega |
|---|---|---|---|
| Arquitectura del Sistema | v0.10 | **v0.11** | `ACOMPAS - Arquitectura del Sistema v0.11.docx` |
| Casos de Uso | v0.7 | **v0.8** | `ACOMPAS - Casos de Uso v0.8.docx` |
| Modelo Entidad-Relación | v0.10 | **v0.11** | `ACOMPAS - Modelo ER v0.11.docx` |
| Wireframes MVP | v0.6 | **v0.7** | `ACOMPAS - Wireframes MVP v0.7.html` |
| Plan de Trabajo | v0.15 | **v0.16** | `ACOMPAS - Plan de Trabajo v0.16.docx` |
| Estrategia de Actualización Documental | v0.10 | **v0.11** | `ACOMPAS - Estrategia de Actualizacion Documental v0.11.docx` |

El fichero anterior no se sobrescribe: se entrega uno nuevo con el nombre y la versión nuevos.

La Estrategia entra por #212, que asigna a esta pasada la frase de su §3. Es el quinto `.docx`: la tabla de #175 contaba cuatro y no la incluía.

## 3. Orden de trabajo

1. Arquitectura del Sistema.
2. Casos de Uso.
3. Modelo Entidad-Relación.
4. Wireframes.
5. Plan de Trabajo.
6. Estrategia de Actualización Documental.

---

# 4. Arquitectura del Sistema — v0.10 → v0.11

## 4.1. Control de cambios

Añadir al principio de la tabla:

| **Versión** | **Fecha** | **Cambios** |
|---|---|---|
| **v0.11** | Nov 2026 | Sección 2: principio de que no se recogen ni se persisten textos libres. Sección 4: la revisión del Nivel 3 precede al uso del documento y la marca sustituye el tramo por `[MARCA_USUARIO]` (ADR-027). Sección 8: los motivos del desbloqueo son dos catálogos cerrados (ADR-021). Sección 10: la no retención del proveedor del modelo es contractual. Sección 11: sin textos libres y modelo del registro de auditoría (ADR-021, ADR-024). Sección 13: reparto de entornos, copias con retención de 30 días y verificación de la garantía del proveedor (ADR-025, ADR-026). Sección 16: se retiran las cuestiones 1, 3, 4, 5, 9, 10, 11, 15 y 17, resueltas por los ADR-022 a ADR-028. Sección 17: la remisión al Documento Operativo deja de fijar sprint. Cambio de contenido. |

## 4.2. Sección 2, «Principios de arquitectura»

Después de este punto:

> - **Privacidad por diseño:** pseudoanonimización asistida, cifrado en reposo y en tránsito, derecho al olvido garantizado.

añadir:

> - **Sin textos libres:** no se recogen ni se persisten textos libres que escriba el paciente ni textos libres escritos sobre él, con independencia de cualquier tratamiento posterior. No hay nada que anonimizar porque no hay entrada. Lo que se protege no es la etiqueta de un catálogo, que es pública, sino la elección concreta de una persona o de una solicitud, que no aparece en logs, mensajes de error, fixtures, commits, documentación ni capturas (ADR-021).

## 4.3. Sección 4, «Etapas», revisión manual del Nivel 3

Sustituir este punto:

> - **Revisión manual del paciente (Nivel 3):** el paciente ve el documento ya anonimizado por los Niveles 1 y 2 y, si detecta algún dato que se haya escapado, puede marcarlo él mismo. Es un paso posterior y opcional sobre el documento ya anonimizado, no una segunda pasada del modelo.

por:

> - **Revisión manual del paciente (Nivel 3):** el paciente ve el documento ya anonimizado por los Niveles 1 y 2 y, si detecta algún dato que se haya escapado, puede marcarlo él mismo; el tramo marcado se sustituye por `[MARCA_USUARIO]` y desaparece del texto guardado. Marcar es opcional, pero la revisión es la puerta: mientras el documento está pendiente no participa en la conversación, y cuando la revisión termina pasa a validado. No es una segunda pasada del modelo (ADR-027).

## 4.4. Sección 8, «Control de gasto»

Al final de la lista de puntos, después del punto del clasificador de intención y antes del bloque «Implantación progresiva», añadir:

> - Los motivos de la solicitud y de su resolución son dos catálogos cerrados, `MOTIVO_SOLICITUD` y `MOTIVO_RESOLUCION`: el paciente elige uno de la primera lista, si quiere, y el administrador elige uno de la segunda, obligatorio al denegar. No hay campo de texto libre en ninguna de las dos pantallas ni en las dos tablas (ADR-021).

## 4.5. Sección 10, tabla de stack, fila del LLM principal

En la columna «Justificación», sustituir:

> Sin retención de datos; superior en conversación y español médico

por:

> Sin retención de datos por contrato; superior en conversación y español médico

## 4.6. Sección 11, «Protección de datos»

Después de este punto:

> - **Pseudoanonimización:** los documentos clínicos nunca entran en el sistema con identificación directa. Keycloak custodia en exclusiva la correspondencia email↔UUID (ADR-001); ACOMPAS nunca almacena el email del paciente.

añadir:

> - **Sin textos libres:** los textos que escribe el paciente o que se escriben sobre él no se recogen ni se persisten; los motivos de desbloqueo son catálogos cerrados. Lo que se protege es la elección concreta, que no aparece en logs, mensajes de error, fixtures, commits, documentación ni capturas (ADR-021).

## 4.7. Sección 11, «Operación y auditoría»

Sustituir este punto:

> - **Registro de auditoría** de accesos y operaciones sensibles (carga de documentos, borrados, accesos al historial), adelantado al Sprint 2.

por:

> - **Registro de auditoría** de accesos y operaciones sensibles (carga de documentos, borrados, accesos al historial), adelantado al Sprint 2. Se registran cinco eventos en dos tablas, `AUDITORIA` y `AUDITORIA_RETENCION`, con lista cerrada y sin texto libre. La aplicación solo inserta; un canal de lectura separado consulta y dos funciones con privilegio propio purgan y anonimizan. La retención es de seis meses (ADR-024).

## 4.8. Sección 13, «Infraestructura y despliegue»

### 4.8.1. Entornos

Sustituir:

> - **Entornos:** desarrollo, pruebas y producción en instancias separadas. Ningún entorno usa datos reales de pacientes hasta que la anonimización, el derecho al olvido básico y el registro de auditoría estén operativos.

por:

> - **Entornos:** desarrollo en local con Docker Compose. El VPS aloja el entorno de pruebas con dos proyectos Compose, `ensayo` y `demo`, en la misma instancia, cada uno con su red, sus volúmenes y su fichero de entorno; comparten servidor y proxy, no datos. La producción tendrá instancia propia cuando exista, de modo que las «instancias separadas» se cumplen sin haberlas incumplido antes. Ningún entorno usa datos reales de pacientes hasta que la anonimización, el derecho al olvido básico y el registro de auditoría estén operativos (ADR-026).

### 4.8.2. Copias de seguridad

Sustituir:

> - **Copias de seguridad:** backups cifrados periódicos en proveedor europeo.

por:

> - **Copias de seguridad:** backups cifrados diarios, fuera del servidor y en proveedor europeo, con restauración probada. Retención rotatoria de 30 días: las copias vencidas se purgan, de modo que el derecho al olvido alcanza lo copiado en ese plazo como máximo y se le puede decir al paciente. La operación de borrado no toca las copias: rotan solas y el borrado se verifica sobre los datos vivos (ADR-025, ADR-026).

### 4.8.3. LLM

Sustituir:

> - **LLM:** Claude API (Anthropic), con garantía contractual de no retención ni uso de datos para entrenamiento.

por:

> - **LLM:** Claude API (Anthropic), con garantía contractual de no retención ni uso de datos para entrenamiento. La garantía se comprueba antes del primer uso con datos reales y la comprobación queda registrada; el procedimiento del derecho al olvido no alcanza lo que ya se envió al proveedor, cuya retención rige el contrato (ADR-025).

## 4.9. Sección 16, «Cuestiones abiertas»

### 4.9.1. Introducción

Sustituir el bloque de introducción completo, desde «> Puntos pendientes…» hasta «…fuente única de las cuestiones técnicas abiertas.», por:

> Puntos pendientes de decisión o de confirmación. Las cuestiones sobre el motor de OCR y sobre qué recibía Claude API como NER, abiertas en la v0.2, quedaron resueltas por los cambios del Plan v0.17 (ver sección 12) y se retiraron de esta lista. Las cuestiones 1, 3, 4, 5, 9, 10, 11, 15 y 17 quedan resueltas por ADR-028, ADR-025, ADR-024, ADR-022, ADR-023, ADR-027, ADR-026, ADR-023 y ADR-026, respectivamente, y se retiran de la lista. El umbral de confianza y el tratamiento del documento retenido quedan resueltos por ADR-013, y la agrupación de variantes de un nombre dentro de un documento, por ADR-014. Se conserva la numeración de las demás cuestiones para no romper las referencias. Siguen abiertas las cuestiones 2, 6, 8, 12, 13, 14 y 16. Esta sección es la fuente única de las cuestiones técnicas abiertas.

### 4.9.2. Filas que se retiran

Eliminar de la tabla las filas 1, 3, 4, 5, 9, 10, 11, 15 y 17. Las demás no cambian.

## 4.10. Sección 17, «Documentos relacionados»

Sustituir:

> - **Documento Operativo del sprint en curso** (actualmente, Documento Operativo Sprint 1): reparto de responsables, dependencias y carga de trabajo.

por:

> - **Documento Operativo del sprint en curso** (versión vigente en el repositorio de documentación): reparto de responsables, dependencias y carga de trabajo.

---

# 5. Casos de Uso — v0.7 → v0.8

## 5.1. Control de cambios

Añadir al principio de la tabla:

| **Versión** | **Fecha** | **Cambios** |
|---|---|---|
| **v0.8** | Nov 2026 | Sección 2: UC-08 recoge el clasificador de intención como validación previa, la duda a favor del paciente y el fallo que no bloquea (ADR-028), y el modo de conversación sin documento a partir del Sprint 3 (decisión #145). UC-09 indica que la respuesta sin documento solo puede proceder del conocimiento interno del LLM. UC-23 y UC-24: los motivos son listas cerradas y no hay texto libre (ADR-021). Portada y cierre pasan a v0.8. Cambio de contenido en la sección 2; de forma en el resto. |

## 5.2. UC-08

Sustituir la descripción:

> El paciente formula una pregunta en lenguaje natural sobre su propio historial clínico. Un clasificador de intención valida que la pregunta es relevante para el ámbito oncológico antes de enviarla al LLM.

por:

> El paciente formula una pregunta en lenguaje natural sobre su propio historial clínico. Un clasificador de intención valida que la pregunta es relevante para el ámbito oncológico antes de enviarla al LLM: la duda se resuelve a favor del paciente y, si el clasificador falla, la pregunta continúa con el prompt como barrera (ADR-028). A partir del Sprint 3, y solo cuando existan el clasificador y los topes de gasto por paciente, el paciente puede preguntar también sin haber cargado ningún documento; en ese caso la respuesta se limita a explicar términos o conceptos médicos y nunca afirma nada sobre su caso (#145).

## 5.3. UC-09

Sustituir la descripción:

> El sistema genera una respuesta citando el fragmento del documento del paciente, del glosario o la publicación RAG en que se basa. Si no hay fuente fiable disponible, recurre al conocimiento interno del LLM e indica con claridad que la respuesta no procede de una fuente recuperada. Incluye disclaimer.

por:

> El sistema genera una respuesta citando el fragmento del documento del paciente, del glosario o la publicación RAG en que se basa. Si no hay fuente fiable disponible, recurre al conocimiento interno del LLM e indica con claridad que la respuesta no procede de una fuente recuperada; es lo único que puede hacer cuando la conversación es sin documento. Incluye disclaimer.

## 5.4. UC-23

Sustituir la descripción:

> Cuando el paciente agota su límite diario y el crédito acumulado del mes, el sistema le ofrece solicitar un desbloqueo, que queda pendiente de aprobación manual del administrador.

por:

> Cuando el paciente agota su límite diario y el crédito acumulado del mes, el sistema le ofrece solicitar un desbloqueo, que queda pendiente de aprobación manual del administrador. El paciente elige el motivo de una lista cerrada, y puede no elegir ninguno; no hay campo de texto libre (ADR-021).

## 5.5. UC-24

Sustituir la descripción:

> El administrador revisa las solicitudes de desbloqueo de crédito de los pacientes y las aprueba o deniega manualmente.

por:

> El administrador revisa las solicitudes de desbloqueo de crédito de los pacientes y las aprueba o deniega manualmente. Al denegar elige obligatoriamente un motivo de una lista cerrada; al aprobar, puede elegirlo o no. El motivo se le muestra al paciente con una redacción neutra y no hay campo de texto libre en ninguna de las dos pantallas (ADR-021).

---

# 6. Modelo Entidad-Relación — v0.10 → v0.11

## 6.1. Control de cambios

Añadir al principio de la tabla:

| **Versión** | **Fecha** | **Cambios** |
|---|---|---|
| **v0.11** | Nov 2026 | Sección 1: el modelo pasa a veinte entidades. Sección 2: nuevas entidades MOTIVO_SOLICITUD y MOTIVO_RESOLUCION, y los campos `motivo` y `motivo_resolucion` de SOLICITUD_DESBLOQUEO_CREDITO pasan a clave foránea a ellas (ADR-021). ADMINISTRADOR.keycloak_id pasa a `UNIQUE NOT NULL` (ADR-022). DOCUMENTO gana `hash_texto_anonimizado` y `posiciones_validas`; ETIQUETA_ANONIMIZACION fija el anclaje de sus posiciones, las declara `NOT NULL` y alinea la nota de `confirmada` con la marca manual (ADR-022, ADR-027). AUDITORIA pierde `detalle`, `creado_en` pasa a `ocurrido_en`, su enumeración se cierra y se añade AUDITORIA_RETENCION (ADR-024). Sección 3: dos relaciones nuevas. Sección 4: índices de auditoría y secuencia del derecho al olvido corregida (ADR-025). Portada, pies y cierre pasan a v0.11. Cambio de contenido en las secciones 1, 2, 3 y 4. |

## 6.2. Sección 1, «Visión general»

Sustituir:

> El modelo cuenta con 17 entidades, entre ellas PREFERENCIA_RESUMEN, CONSUMO_LLM, CREDITO_PACIENTE, SOLICITUD_DESBLOQUEO_CREDITO y ENTRADA_GLOSARIO, derivadas de la Arquitectura del Sistema.

por:

> El modelo cuenta con 20 entidades. Esta versión añade MOTIVO_SOLICITUD, MOTIVO_RESOLUCION y AUDITORIA_RETENCION a las diecisiete de la v0.10.

## 6.3. ADMINISTRADOR

En la fila `keycloak_id`, sustituir la restricción `**NOT NULL**` por `**UNIQUE NOT NULL**`, y la descripción:

> Identificador en Keycloak (OAuth2/OIDC)

por:

> Identificador en Keycloak (OAuth2/OIDC). Único: una cuenta de Keycloak corresponde a un solo administrador (ADR-022).

## 6.4. DOCUMENTO

En la tabla, después de `validado_en` y antes de `creado_en`, añadir dos filas:

| **Atributo** | **Tipo** | **Restricción** | **Descripción** |
|---|---|---|---|
| hash_texto_anonimizado | VARCHAR(64) | **NOT NULL** | Hash del texto canónico del documento anonimizado, en hexadecimal minúsculas. Es el control de integridad de las posiciones: mientras coincide, son válidas; si no, el documento no se usa. No sustituye a `hash_fichero` (ADR-022). |
| posiciones_validas | BOOLEAN | **NOT NULL** | True mientras el hash del texto canónico coincide con el guardado. La invalidez es del documento, no de la fila: las posiciones siguen `NOT NULL` (ADR-022). |

Añadir al final de la nota de la entidad:

> Se guarda el hash del texto canónico anonimizado, que invalida las posiciones si el texto cambia, y no el del fichero original, que detecta subidas repetidas (ADR-022).

## 6.5. TIPO_ETIQUETA

En la descripción del campo `etiqueta`, añadir al final:

> Incluye `[MARCA_USUARIO]`, la etiqueta de la marca manual del paciente en el Nivel 3 (ADR-027).

## 6.6. ETIQUETA_ANONIMIZACION

Sustituir la nota de la entidad:

> *El campo etiqueta_reemplazo (VARCHAR libre) se sustituye por tipo_etiqueta_id (FK a TIPO_ETIQUETA). Se mantiene posicion_fin por compatibilidad directa con la salida de Presidio. No se guarda el valor original de ninguna entidad detectada, ni cifrado ni de otra forma (ADR-012).*

por:

> *El campo etiqueta_reemplazo (VARCHAR libre) se sustituye por tipo_etiqueta_id (FK a TIPO_ETIQUETA). Las posiciones se anclan al texto canónico del documento anonimizado que guarda `DOCUMENTO.ruta_almacen`, en el intervalo semiabierto `[inicio, fin)`, base 0 y en puntos de código; nunca al documento original. No se guarda el valor original de ninguna entidad detectada, ni cifrado ni de otra forma (ADR-012, ADR-022).*

Sustituir las tres filas `confirmada`, `posicion_inicio` y `posicion_fin` por:

| **Atributo** | **Tipo** | **Restricción** | **Descripción** |
|---|---|---|---|
| confirmada | BOOLEAN | **NOT NULL** | True si la detección superó el umbral de confianza automático. En las marcas manuales vale false: una marca no supera ningún umbral, y la cobertura y la auditoría deben filtrar por `fuente` antes de leerla (ADR-027). |
| posicion_inicio | INTEGER | **NOT NULL** | Posición de inicio de la entidad en el texto canónico del documento anonimizado. Intervalo semiabierto, base 0, en puntos de código; se escribe al crear la fila y no se recalcula después (ADR-022). |
| posicion_fin | INTEGER | **NOT NULL** | Posición de fin de la entidad en el mismo texto canónico. Mismas reglas que `posicion_inicio` (ADR-022). |

En la descripción de `tipo_entidad`, añadir al final:

> `MARCA_USUARIO` identifica la marca manual del paciente (ADR-027).

## 6.7. AUDITORIA

Sustituir la nota de la entidad:

> *Se sustituye mediador_id por actor_id + actor_tipo, ya que ahora la acción puede corresponder a un paciente o a un administrador (decisión ACANPAN, 10/9/2026).*

por:

> *Registra los cuatro eventos generales, con actor polimórfico, lista cerrada y sin texto libre. La aplicación solo inserta; `audit_reader` solo lee y `audit_erasure` la anonimiza mediante función con privilegio propio. El evento de retención vive en AUDITORIA_RETENCION porque no admite paciente (ADR-024).*

Sustituir la tabla completa por:

| **Atributo** | **Tipo** | **Restricción** | **Descripción** |
|---|---|---|---|
| **auditoria_id** | UUID | **PK** | Identificador interno, generado por el servidor; nunca se expone ni se reutiliza en otro sistema. |
| actor_id | UUID |  | ID del paciente o administrador que realizó la acción (null si es acción del sistema). No es FK estricta: es polimórfico según `actor_tipo`. |
| actor_tipo | VARCHAR |  | 'paciente', 'administrador' o 'sistema'. Indica a qué tabla se refiere `actor_id`. |
| paciente_id | UUID | **FK** | Paciente afectado (null si no aplica). |
| accion | VARCHAR | **NOT NULL** | 'documento_cargado', 'documento_borrado', 'historial_consultado' o 'cuenta_borrada'. Lista cerrada; el evento de retención no entra aquí (ADR-024). |
| entidad_afectada | VARCHAR |  | 'documento', 'historial' o 'paciente'. |
| entidad_id | UUID |  | ID del registro afectado. |
| ip_origen | VARCHAR |  | IP desde la que se realizó la acción. Dato personal: solo se conserva aquí y cae con la retención de la fila. |
| resultado | VARCHAR | **NOT NULL** | 'exito' o 'error'. |
| ocurrido_en | TIMESTAMPTZ | **NOT NULL** | Fecha y hora en UTC (inmutable). |

No hay campo `detalle`: admitía texto libre con contenido clínico (ADR-024).

## 6.8. Nueva entidad AUDITORIA_RETENCION

Insertar inmediatamente después de AUDITORIA:

### AUDITORIA_RETENCION

*Evento del documento retenido por baja confianza. No lleva paciente, actor, IP ni entidad, porque no hay entidad persistida a la que apuntar (ADR-024).*

|  |  |  |  |
|----|----|----|----|
| **Atributo** | **Tipo** | **Restricción** | **Descripción** |
| **id** | UUID | **PK** | Identificador interno, no expuesto. |
| ocurrido_en | DATE | **NOT NULL** | Fecha en UTC, sin hora. |
| tipo_documento | VARCHAR |  | Tipo del documento retenido; 'desconocido' mientras no se pida. |
| motivo | VARCHAR | **NOT NULL** | Solo 'baja_confianza'. |

## 6.9. Nuevas entidades MOTIVO_SOLICITUD y MOTIVO_RESOLUCION

Insertar inmediatamente antes de SOLICITUD_DESBLOQUEO_CREDITO:

### MOTIVO_SOLICITUD

*Catálogo cerrado de motivos que el paciente elige al solicitar un desbloqueo. No comparte valores con MOTIVO_RESOLUCION: son dos entidades distintas, como TIPO_DOCUMENTO y TIPO_ETIQUETA. Nace sin filas; la lista la fija la ficha de UC-23/UC-24 (ADR-021).*

|  |  |  |  |
|----|----|----|----|
| **Atributo** | **Tipo** | **Restricción** | **Descripción** |
| **motivo_solicitud_id** | UUID | **PK** | Identificador único del motivo. |
| etiqueta | VARCHAR | **NOT NULL** | Texto que ve el paciente. |
| descripcion | TEXT |  | Descripción opcional del motivo. |
| activo | BOOLEAN | **NOT NULL** | False si el valor se ha retirado: un valor referenciado no se borra, para que el historial siga siendo legible (ADR-021). |

### MOTIVO_RESOLUCION

*Catálogo cerrado de motivos de la resolución. Sus etiquetas se redactan para el paciente, porque las ve en el historial: son frases neutras, en segunda persona o impersonales (ADR-021).*

|  |  |  |  |
|----|----|----|----|
| **Atributo** | **Tipo** | **Restricción** | **Descripción** |
| **motivo_resolucion_id** | UUID | **PK** | Identificador único del motivo. |
| etiqueta | VARCHAR | **NOT NULL** | Texto que ve el paciente; redactado para él. |
| descripcion | TEXT |  | Descripción opcional del motivo. |
| activo | BOOLEAN | **NOT NULL** | False si el valor se ha retirado: un valor referenciado no se borra (ADR-021). |

## 6.10. SOLICITUD_DESBLOQUEO_CREDITO

Sustituir la nota de la entidad:

> *Entidad derivada de la Arquitectura del Sistema. Se crea cuando el paciente agota el límite diario y el crédito acumulado; solo un administrador puede aprobarla o denegarla. Recoge el motivo del paciente y el de la resolución.*

por:

> *Entidad derivada de la Arquitectura del Sistema. Se crea cuando el paciente agota el límite diario y el crédito acumulado; solo un administrador puede aprobarla o denegarla. Los dos motivos son claves foráneas a catálogos cerrados; no hay texto libre (ADR-021).*

Sustituir las filas `motivo` y `motivo_resolucion` por:

| **Atributo** | **Tipo** | **Restricción** | **Descripción** |
|---|---|---|---|
| motivo | UUID | **FK** | FK a MOTIVO_SOLICITUD. Opcional. Sustituye al campo `TEXT` libre (ADR-021). |
| motivo_resolucion | UUID | **FK** | FK a MOTIVO_RESOLUCION. Obligatorio al denegar y opcional al aprobar; el paciente lo ve en el detalle de su solicitud. Sustituye al campo `TEXT` libre (ADR-021). |

## 6.11. Sección 3, «Relaciones entre entidades»

Añadir dos filas al final de la tabla:

| **MOTIVO_SOLICITUD** | **SOLICITUD_DESBLOQUEO_CREDITO** | **1 : N** | Clasificación | Un motivo puede aparecer en múltiples solicitudes. Sustituye al campo `motivo` de texto libre (ADR-021). |
| **MOTIVO_RESOLUCION** | **SOLICITUD_DESBLOQUEO_CREDITO** | **1 : N** | Clasificación | Un motivo de resolución puede aplicarse a múltiples solicitudes. Sustituye al campo `motivo_resolucion` de texto libre (ADR-021). |

## 6.12. Sección 4, «Índices recomendados»

Sustituir:

> - AUDITORIA.paciente_id + creado_en: índice para auditorías por paciente ordenadas cronológicamente.

por:

> - AUDITORIA.paciente_id + ocurrido_en: índice para auditorías por paciente ordenadas cronológicamente.
> - AUDITORIA.ocurrido_en: índice para la purga por retención.
> - AUDITORIA_RETENCION.ocurrido_en: índice para la purga por retención.

## 6.13. Sección 4, «Derecho al olvido»

Sustituir la secuencia completa por:

> Secuencia de borrado para el derecho al olvido (UC-07): 1. Borrar MENSAJE → 2. Borrar SESION → 3. Por cada documento, borrar las ETIQUETA_ANONIMIZACION y el artefacto almacenado, y después la fila DOCUMENTO, con `hash_fichero` y `hash_texto_anonimizado` → 4. Borrar PREFERENCIA_RESUMEN → 5. Borrar CONSUMO_LLM → 6. Borrar SOLICITUD_DESBLOQUEO_CREDITO → 7. Borrar CREDITO_PACIENTE → 8. No borrar AUDITORIA: anonimizarla → 9. Marcar PACIENTE.activo = false → 10. Borrar la cuenta del paciente en Keycloak (Admin API) → 11. Registrar el evento final en AUDITORIA con el UUID → 12. Anonimizar las filas de AUDITORIA del UUID, incluida la del evento final (ADR-024, ADR-025).

## 6.14. Cierre del documento

Sustituir el párrafo de novedades:

> *Novedades v0.10: motivo y motivo_resolucion en SOLICITUD_DESBLOQUEO_CREDITO; el documento retenido no se guarda y desaparece retenido_baja_confianza (ADR-013); etiquetas de persona \[SANITARIO_n\] (Arquitectura §4); estados de ENTRADA_GLOSARIO alineados con la Arquitectura §6 y §9; dimensionalidad del embedding marcada como provisional (Arquitectura §16, cuestión 14).*

por:

> *Novedades v0.11: catálogos MOTIVO_SOLICITUD y MOTIVO_RESOLUCION (ADR-021); UUID y anclaje de las posiciones, con `hash_texto_anonimizado` y `posiciones_validas` (ADR-022); registro de auditoría con AUDITORIA_RETENCION y sin texto libre (ADR-024); secuencia del derecho al olvido corregida (ADR-025); marca manual `[MARCA_USUARIO]` (ADR-027).*

Y actualizar «v0.10» por «v0.11» en la portada, en los dos pies y en el título del documento.

---

# 7. Wireframes MVP — v0.6 → v0.7

El fichero es el `.html`. Los cambios son de marcado: se conservan clases, estilos y estructura.

## 7.1. Cabecera y control de cambios

En la etiqueta `<title>`, sustituir `ACOMPAS — Wireframes v0.6 MVP` por `ACOMPAS — Wireframes v0.7 MVP`.

En el comentario de control de cambios, añadir al principio, antes de «v0.6 | Nov 2026 |»:

```
  v0.7 | Nov 2026 | Alineado con ADR-021:
      1. Pantalla 8 (Solicitar desbloqueo): el motivo del paciente pasa de campo de texto libre a
         selector de una lista cerrada, opcional. No hay texto libre.
      2. Pantalla 9 (Administrador · Desbloqueos): el motivo de la resolución pasa a selector de
         una lista cerrada, obligatorio al denegar y opcional al aprobar; las etiquetas se
         redactan para el paciente.
      3. Pantalla 10 (vista móvil): las pantallas 8 y 9 replican los dos selectores.
      Los valores de las dos listas no se fijan aquí: los fija la ficha de UC-23/UC-24 y hasta
      entonces no hay selector que construir (ADR-021 §3). En el wireframe se muestra el selector
      cerrado y una etiqueta genérica, sin inventar valores.
```

## 7.2. Pantalla 8, motivo del paciente

Sustituir este bloque:

```html
      <div class="box">
        <div class="box-label">Motivo (opcional)</div>
        <div class="placeholder-line w90"></div>
        <div class="placeholder-line w60"></div>
        <div style="font-size:10px; color:var(--gray-light); margin-top:4px;">Opcional. El administrador lo verá junto con la solicitud.</div>
      </div>
```

por:

```html
      <div class="box">
        <div class="box-label">Motivo (opcional)</div>
        <div style="border:1px solid var(--border); border-radius:4px; padding:8px 10px; font-size:12px; color:var(--gray); display:flex; justify-content:space-between; align-items:center;">Elige un motivo de la lista <span style="color:var(--gray-light);">▾</span></div>
        <div style="font-size:10px; color:var(--gray-light); margin-top:4px;">Opcional. Elige uno de la lista; no se puede escribir texto libre. Los valores los fija la ficha de UC-23/UC-24 (ADR-021).</div>
      </div>
```

## 7.3. Pantalla 8, bloque «Cuando se resuelve»

Sustituir:

```html
        <div style="font-size:12px; color:var(--gray); margin-top:2px;">Motivo del administrador: «Ampliación por consulta programada».</div>
```

por:

```html
        <div style="font-size:12px; color:var(--gray); margin-top:2px;">Motivo de la resolución: <span style="font-family:monospace;">&lt;etiqueta del catálogo&gt;</span>.</div>
```

## 7.4. Pantalla 9, campo del motivo de la resolución

Sustituir:

```html
            <div style="font-size:10px; color:var(--gray); margin-bottom:4px;">Motivo de la resolución</div>
            <div class="placeholder-line" style="height:7px; margin-bottom:6px;"></div>
            <div style="font-size:9px; color:var(--gray-light); margin-bottom:6px;">Obligatorio al denegar; opcional al aprobar.</div>
```

por:

```html
            <div style="font-size:10px; color:var(--gray); margin-bottom:4px;">Motivo de la resolución</div>
            <div style="border:1px solid var(--border); border-radius:4px; padding:4px 6px; font-size:10px; color:var(--gray); margin-bottom:6px; display:flex; justify-content:space-between; align-items:center;">Elige un motivo de la lista <span style="color:var(--gray-light);">▾</span></div>
            <div style="font-size:9px; color:var(--gray-light); margin-bottom:6px;">Obligatorio al denegar; opcional al aprobar. Lista cerrada, sin texto libre (ADR-021).</div>
```

## 7.5. Pantalla 9, fila pendiente

Sustituir:

```html
          <td style="font-size:11px; color:var(--gray);">"Necesito revisar varios informes antes de la consulta de mañana"</td>
```

por:

```html
          <td style="font-size:11px; color:var(--gray);"><span style="font-family:monospace;">&lt;etiqueta del catálogo&gt;</span></td>
```

## 7.6. Pantalla 9, filas resueltas

Sustituir:

```html
          <td style="font-size:11px; color:var(--gray);">Resuelto por admin<br><span style="font-size:10px;">«Ampliación por consulta programada»</span></td>
```

por:

```html
          <td style="font-size:11px; color:var(--gray);">Resuelto por admin<br><span style="font-size:10px; font-family:monospace;">&lt;etiqueta del catálogo&gt;</span></td>
```

y

```html
          <td style="font-size:11px; color:var(--gray);">Resuelto por admin<br><span style="font-size:10px;">«No procede: aún tiene crédito acumulado»</span></td>
```

por:

```html
          <td style="font-size:11px; color:var(--gray);">Resuelto por admin<br><span style="font-size:10px; font-family:monospace;">&lt;etiqueta del catálogo&gt;</span></td>
```

## 7.7. Pantalla 9, nota

Sustituir:

```html
        <div style="font-size:11px; color:var(--gray);">El desbloqueo es siempre manual: no existe aprobación automática. Cada resolución queda registrada en el historial del paciente, con su motivo: obligatorio si se deniega, opcional si se aprueba.</div>
```

por:

```html
        <div style="font-size:11px; color:var(--gray);">El desbloqueo es siempre manual: no existe aprobación automática. Cada resolución queda registrada en el historial del paciente, con su motivo: obligatorio si se deniega, opcional si se aprueba. Los dos motivos se eligen de listas cerradas y no admiten texto libre (ADR-021).</div>
```

## 7.8. Pantalla 10, móvil 8

Sustituir:

```html
          <div class="box">
            <div class="box-label">Motivo (opcional)</div>
            <div class="placeholder-line"></div>
            <div style="font-size:9px; color:var(--gray-light);">Opcional. El administrador lo verá junto con la solicitud.</div>
          </div>
```

por:

```html
          <div class="box">
            <div class="box-label">Motivo (opcional)</div>
            <div style="border:1px solid var(--border); border-radius:4px; padding:6px 8px; font-size:10px; color:var(--gray); display:flex; justify-content:space-between; align-items:center;">Elige un motivo de la lista <span style="color:var(--gray-light);">▾</span></div>
            <div style="font-size:9px; color:var(--gray-light);">Opcional. Lista cerrada, sin texto libre (ADR-021).</div>
          </div>
```

y

```html
            <div style="font-size:9px; color:var(--gray);">Motivo del administrador: «Ampliación por consulta programada».</div>
```

por:

```html
            <div style="font-size:9px; color:var(--gray);">Motivo de la resolución: <span style="font-family:monospace;">&lt;etiqueta del catálogo&gt;</span>.</div>
```

## 7.9. Pantalla 10, móvil 9

Sustituir:

```html
            <div style="font-size:10px; color:var(--gray);">Hoy, 11:20 · «Necesito revisar varios informes antes de la consulta de mañana»</div>
```

por:

```html
            <div style="font-size:10px; color:var(--gray);">Hoy, 11:20 · <span style="font-family:monospace;">&lt;etiqueta del catálogo&gt;</span></div>
```

Sustituir:

```html
            <div class="placeholder-line" style="height:7px; margin:4px 0 6px;"></div>
```

por:

```html
            <div style="border:1px solid var(--border); border-radius:4px; padding:4px 6px; font-size:9px; color:var(--gray); margin:4px 0 6px; display:flex; justify-content:space-between; align-items:center;">Elige un motivo de la lista <span style="color:var(--gray-light);">▾</span></div>
```

Sustituir las dos filas resueltas:

```html
            <div style="font-size:9px; color:var(--gray);">Ayer, 18:05 · <span style="color:#2E9E4F;">Aprobado</span> · «Ampliación por consulta programada»</div>
```

por:

```html
            <div style="font-size:9px; color:var(--gray);">Ayer, 18:05 · <span style="color:#2E9E4F;">Aprobado</span> · <span style="font-family:monospace;">&lt;etiqueta del catálogo&gt;</span></div>
```

y

```html
            <div style="font-size:9px; color:var(--gray);">Ayer, 09:40 · <span style="color:var(--red);">Denegado</span> · «No procede: aún tiene crédito acumulado»</div>
```

por:

```html
            <div style="font-size:9px; color:var(--gray);">Ayer, 09:40 · <span style="color:var(--red);">Denegado</span> · <span style="font-family:monospace;">&lt;etiqueta del catálogo&gt;</span></div>
```

Sustituir la nota:

```html
            <div style="font-size:9px; color:var(--gray);">El desbloqueo es siempre manual. El motivo es obligatorio al denegar y opcional al aprobar.</div>
```

por:

```html
            <div style="font-size:9px; color:var(--gray);">El desbloqueo es siempre manual. El motivo se elige de una lista cerrada: obligatorio al denegar y opcional al aprobar (ADR-021).</div>
```

---

# 8. Plan de Trabajo — v0.15 → v0.16

## 8.1. Control de cambios

Añadir al principio de la tabla:

| **Versión** | **Fecha** | **Cambios** |
|---|---|---|
| **v0.16** | Nov 2026 | Sección 4: el registro de seguimientos pasa a un directorio con un fichero por PR (#212); se recupera «como historial» en el ciclo de una fila; la fila nacida en otro repositorio cubre hallazgos y advertencias; una revisión con «No bloquea» se resuelve antes del merge. Sección 8: regla de agrupar en la PR abierta. Sección 9: el registro de ADR incorpora ADR-019 a ADR-023 y ADR-024 a ADR-028. Cambio de contenido. |

## 8.2. Sección 4, «Registro de seguimientos»

Sustituir:

> **Registro de seguimientos:** los hallazgos y las advertencias que no tengan decisión propia no abren Issue. Se anotan como fila en docs/seguimientos.md, el registro de seguimientos, que se actualiza en la misma PR que los encuentra; anotar una fila no amplía el alcance de la ficha. Solo abren Issue el bloqueo, lo que queda fuera de alcance y el hallazgo o la advertencia que exijan una decisión.

por:

> **Registro de seguimientos:** los hallazgos y las advertencias que no tengan decisión propia no abren Issue. Se anotan como fila en el registro de seguimientos, que se actualiza en la misma PR que los encuentra; anotar una fila no amplía el alcance de la ficha. El registro es un directorio, `docs/seguimientos/`, con un fichero por PR (`pr-NNN.md`) que contiene las filas que esa PR encontró; la tabla completa la imprime `scripts/seguimientos.py`. Así dos PRs simultáneas no compiten por el mismo punto de inserción. Solo abren Issue el bloqueo, lo que queda fuera de alcance y el hallazgo o la advertencia que exijan una decisión.

## 8.3. Sección 4, «Ciclo de una fila»

Sustituir:

> **Ciclo de una fila:** abierta, en PR y cerrada. Al cerrarse no se borra: queda con la PR que la cerró. El registro es un solo fichero y no se parte por sprints: cada fila lleva el sprint en que nació, y la que sobrevive al cierre se queda y se vuelve a repasar en el sprint siguiente.

por:

> **Ciclo de una fila:** abierta, en PR y cerrada. Al cerrarse no se borra: queda con la PR que la cerró, como historial. El registro no se parte por sprints: cada fila lleva el sprint en que nació, y la que sobrevive al cierre se queda y se vuelve a repasar en el sprint siguiente.

## 8.4. Sección 4, «Fila nacida en otro repositorio»

Sustituir:

> **Fila nacida en otro repositorio:** si el hallazgo aparece en una PR de otro repositorio, la fila va en la PR de acompas que encargó el cambio; si esa PR ya está mergeada, la PR de origen la escribe en su cuerpo y entra en el registro en la primera PR de acompas posterior.

por:

> **Fila nacida en otro repositorio:** si el hallazgo o la advertencia aparece en una PR de otro repositorio, la fila va en la PR de acompas que encargó el cambio; si esa PR ya está mergeada, la PR de origen la escribe en su cuerpo y entra en el registro en la primera PR de acompas posterior.

## 8.5. Sección 4, «Lenguaje y contexto»

Al final del párrafo, después de:

> Dos rondas como máximo; a la tercera, la decisión se toma en una conversación de quince minutos entre las dos personas.

añadir:

> Lo que queda en «No bloquea» se resuelve antes del merge: el revisor no mergea al aprobar mientras el autor tenga que aplicarlo, porque el merge cierra la PR y las filas del registro se quedarían sin escribir.

## 8.6. Sección 8, regla de agrupar en la PR abierta

Al final de la sección, después del párrafo que empieza «**Mecánica:** las decisiones van por lotes…», añadir:

> **Agrupar en la PR abierta.** Antes de abrir una PR se miran las abiertas. Si el cambio comparte asunto, fuente o fichero con una y no hace más difícil su revisión, entra en ella; una PR nueva se justifica cuando tiene asunto propio, fuente propia o mezclaría criterios de revisión distintos. Cada PR es una revisión, y el papeleo que se ahorra es el de quien revisa.

## 8.7. Sección 9, registro de ADR

Añadir diez filas al final de la tabla del registro, después de ADR-018:

| **ADR** | **Decisión** | **Origen** | **Estado** |
|---|---|---|---|
| ADR-019 | Estrategia de tests de extremo a extremo de ACO-033: Playwright con Chromium, Keycloak real, LLM simulado y credenciales generadas en cada ejecución | Decisión conjunta #134 y #137 §D; #160 | aprobado |
| ADR-020 | Entorno de ejecución del backend: PyTorch desde el índice CPU y modelos horneados en la imagen | Decisión conjunta #137 §B1 y §D; #63 y #159 | aprobado |
| ADR-021 | Motivos de la solicitud y de la resolución del desbloqueo: dos catálogos cerrados, sin texto libre | Decisión conjunta #166 | aprobado |
| ADR-022 | Modelo de datos definitivo: UUID como identificador y anclaje de las etiquetas al texto canónico anonimizado | #189; cuestión 5 de la Arquitectura | aprobado |
| ADR-023 | Motor de OCR, criterio de sustitución, confianza del documento y formatos de entrada | #191; cuestiones 9 y 15 de la Arquitectura | aprobado |
| ADR-024 | Registro de auditoría: eventos, identificadores, dos tablas y retención de seis meses | #193; cuestión 4 de la Arquitectura; #81 | aprobado |
| ADR-025 | Derecho al olvido: qué se borra, cómo se verifica y cómo se propaga a Keycloak | #196; cuestión 3 de la Arquitectura | aprobado |
| ADR-026 | Contratación y configuración del VPS: reparto de entornos, red, dominio, copias y acceso | #198; cuestiones 11 y 17 de la Arquitectura | aprobado |
| ADR-027 | Diseño del Nivel 3: la marca del paciente sustituye el tramo y la revisión precede al uso | #200; cuestión 10 de la Arquitectura | aprobado |
| ADR-028 | Clasificador de intención previo a la llamada al LLM, dentro del gateway | Decisión conjunta #169; cuestión 1 de la Arquitectura | aprobado |

---

# 9. Estrategia de Actualización Documental — v0.10 → v0.11

## 9.1. Control de cambios

Añadir al principio de la tabla:

| **Versión** | **Fecha** | **Cambios** |
|---|---|---|
| **v0.11** | Nov 2026 | Sección 3, cuarta regla: la lista de pendientes pasa de un solo fichero a un directorio con un fichero por PR, y la tabla completa la imprime `scripts/seguimientos.py` (#212). Cambio de contenido. |

## 9.2. Sección 3, cuarta regla

Sustituir:

> La lista de pendientes es el registro de seguimientos (Plan de Trabajo, sección 4), en docs/seguimientos.md dentro del repositorio; hay una fila por pendiente, con el documento afectado, lo que falta y la revisión o la PR en la que se resuelve.

por:

> La lista de pendientes es el registro de seguimientos (Plan de Trabajo, sección 4), en `docs/seguimientos/` dentro del repositorio, con un fichero por PR y una fila por pendiente, con el documento afectado, lo que falta y la revisión o la PR en la que se resuelve. La tabla completa la imprime `scripts/seguimientos.py`.

---

# 10. Lo que no entra

- **El Documento Operativo del Sprint 2.** Su revisión va por su cuenta en `acompas-fuentes` y ya está en `main` (v0.5). Aquí solo se lee.
- **El Plan de Proyecto y el Inventario de Lecciones.** No cambian.
- **Los ADR.** Un ADR aprobado no se edita. Este encargo los cita, no los corrige.
- **El arnés.** No se toca a mano; se regenera después, una sola vez, desde las fuentes nuevas.
- **Código y fichas ACO.** No hay código en esta pasada.
- **Los valores de los catálogos de motivo.** No se inventan ni se escriben en el wireframe: los fija la ficha de UC-23/UC-24 (ADR-021). Hasta entonces, 06-SEMILLA los registra como cuestión abierta.

# 11. Después de la entrega

Estos pasos no son de la IA externa. Los hace el agente cuando recibe los seis ficheros:

1. Exportar cada `.docx` a `.md` con `pandoc`, con las mismas opciones que la instantánea anterior.
2. Comprobar que el diff del `.md` solo contiene lo de este encargo; si hay algo más, devolver el documento.
3. Comprobar que el `.html` solo cambia en los puntos de la sección 7.
4. Retirar los ficheros de la versión anterior y actualizar `SHA256SUMS` y `README.md`.
5. Regenerar el arnés una sola vez con las fuentes nuevas, incluidas las piezas que muevan el Documento Operativo v0.5 y #212. El inventario de piezas está en #175, «Piezas del arnés afectadas».
6. Cerrar en `docs/seguimientos` las filas que esta pasada arregla, incluidas las de la Arquitectura §16 nº 9 y nº 15 y las del arnés que cita ADR-023.

## Hallazgos que el agente deja anotados en la PR

- **ADR-023 fuera de la tabla de #175.** La tabla de la Issue enumera nueve ADR y deja fuera ADR-023, aprobado el 22 de noviembre, y sus dos cuestiones de la Arquitectura (§16 nº 9 y nº 15). Entra en esta pasada porque el registro de ADR es único y un ADR aprobado entra en él al mergearse.
- **La Estrategia es el quinto `.docx`.** La tabla de #175 contaba cuatro `.docx` y un `.html`; #212 asigna a esta pasada una frase de la Estrategia, que también es un `.docx`. La entrega pasa a cinco `.docx` y un `.html`.
- **`posiciones_validas` no estaba en la tabla de #175.** ADR-022 delega en ACO-038 cómo se representa la invalidez; ACO-038 la fija con una columna `posiciones_validas`. El E/R la recoge para no contradecir el esquema que se está construyendo.
- **ADR-022 dice «diecisiete entidades».** Es anterior a la aplicación de ADR-021 y ADR-024 al E/R, que añaden tres entidades. El E/R v0.11 dice veinte; el ADR no se edita.
- **`§16.4` de la tabla de #175.** La Arquitectura v0.10 no tiene un apartado §16.4: la única pieza es la fila 4 de la tabla, que se retira. El contenido actualizado se pone en §11 (cambio 4.7), que es donde #81 quería el modelo del registro.
- **La pantalla 4 de los Wireframes ya cumple.** La v0.6 ya muestra los datos sustituidos sin confianza, umbral ni códigos internos. #158 solo deja pendiente el hueco de `04-INTERFAZ`, que se cierra al regenerar el arnés.
- **El §17 de la Arquitectura decía «Documento Operativo Sprint 1».** Falso desde la v0.4 y contrario a la regla de no fijar versión en las remisiones; se corrige en 4.10.
