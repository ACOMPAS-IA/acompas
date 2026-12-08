# 02 — DOMINIO

> Pieza del arnés de ACOMPAS. Es una capa derivada: no decide, no es fuente de verdad y se regenera, no se edita a mano. Ante cualquier conflicto prevalece la fuente oficial. Las versiones exactas de las fuentes constan en `docs/arnes/MANIFIESTO.md`.

## Objetivo y alcance

Conceptos del dominio, entidades, identificadores y relaciones. El agente lo usa para nombrar y modelar sin inventar.

## Qué no contiene

- Las reglas de tratamiento: están en 03-REGLAS.
- Los contratos de API: están en 07-INTERCAMBIO.
- El DDL ni las migraciones: el modelo relacional definitivo lo fija ADR-022 y su implementación es de ACO-038; aquí constan las entidades, sus campos y sus relaciones.
- El diagrama E/R: consúltalo en el Modelo E/R.

## Fuentes

- **Normativas:** Arquitectura del Sistema (§4, §6, §7, §8, §9, §11, §16); ADR-001, ADR-002, ADR-003, ADR-005, ADR-006, ADR-007, ADR-009, ADR-010, ADR-011, ADR-012, ADR-013, ADR-014, ADR-017, ADR-021, ADR-022, ADR-023, ADR-024, ADR-025, ADR-026, ADR-027 y ADR-028.
- **Derivadas:** Casos de Uso (§1–§3); Modelo E/R (§1 Visión general, §2 Definición de entidades —tipos y restricciones según el MANIFIESTO—, §3 Relaciones, §4 Notas de implementación).
- **Prevalencia (Estrategia §4.6):** el Modelo E/R aporta la estructura. En identificadores, identidad y límites técnicos prevalecen los ADR y la Arquitectura.

## 1. Conceptos

| Concepto | Definición | Fuente |
|---|---|---|
| Paciente | Usuario principal. En ACOMPAS se identifica solo por un UUID; nunca se almacena su email ni su identidad real. | ADR-001; Arquitectura §9 |
| Administrador | Cuenta interna: gestiona usuarios, roles, lista blanca y desbloqueos. Su `keycloak_id` es único: una cuenta de Keycloak corresponde a un solo administrador. | ADR-002; ADR-011; ADR-022 |
| Correspondencia email↔UUID | La custodia en exclusiva Keycloak. ACOMPAS no la guarda. | ADR-001 |
| Lista blanca (piloto) | Emails autorizados por ACANPAN antes del registro. En local y demo vive en la variable de entorno `EMAILS_AUTORIZADOS` del backend (`.env` no versionado), como excepción temporal a ADR-009; no se guarda la correspondencia email↔UUID. La tabla `EMAIL_AUTORIZADO` vuelve en el Sprint 2. | ADR-009; ADR-017 |
| Documento original | Fichero clínico que sube el paciente. Se procesa en memoria o en un volumen efímero y no se persiste. | ADR-005 |
| Documento anonimizado | Resultado de la anonimización: es lo único que se guarda del documento. Su representación textual canónica es la que guarda `DOCUMENTO.ruta_almacen`, sobre la que se anclan las posiciones de las etiquetas. | ADR-005; ADR-022; Arquitectura §4 |
| Nombre genérico | Nombre del documento formado por el tipo de documento y la fecha de carga. Sustituye al nombre del fichero original. | ADR-012 |
| Hash del fichero | Hash criptográfico del fichero original, único por paciente, para detectar subidas repetidas. | ADR-012 |
| Hash del texto anonimizado | Hash del texto canónico del documento anonimizado. Es el control de integridad de las posiciones: mientras coincide, son válidas; si no, el documento no se usa. No sustituye al hash del fichero. | ADR-022 |
| Etiqueta de anonimización | Reemplazo de una entidad identificativa, numerado **por documento** (`[SANITARIO_1]` en un documento no tiene relación con `[SANITARIO_1]` en otro). No guarda el valor original. Ejemplos de la Arquitectura: `[PACIENTE]`, `[SANITARIO_1]`, `[FAMILIAR_1]`, `[PERSONA_1]`, `[HOSPITAL]`, `[FECHA_NACIMIENTO]` y `[MARCA_USUARIO]`. | ADR-012; ADR-027; Arquitectura §4 |
| Etiqueta de persona por rol | La etiqueta de una persona indica su rol (paciente, personal sanitario o familiar: `[PACIENTE]`, `[SANITARIO_n]`, `[FAMILIAR_n]`) cuando se puede determinar, sin garantía. Si el rol no está claro, se usa la etiqueta genérica de persona numerada (`[PERSONA_n]`). Un rol erróneo no es una fuga: el nombre se sustituye igualmente. | ADR-013; Arquitectura §4 |
| Propagación del rol | Dentro de un documento, una mención de una persona sin pista propia hereda el rol de otra mención del mismo nombre que sí la tiene, con las condiciones de ADR-014: solo desde una mención con pista, solo para el mismo nombre o una mención parcial de dos o más palabras, y sin propagar cuando coincide con otra persona de rol distinto o genérica. No detecta nombres nuevos, no fusiona menciones y no cambia posiciones ni puntuaciones; la etiqueta y la numeración finales son de ACO-023. | ADR-014; ACO-022 |
| Marca del paciente (Nivel 3) | Tramo del documento ya anonimizado que el paciente selecciona y marca como dato identificativo escapado. El tramo se sustituye por `[MARCA_USUARIO]` y desaparece del texto guardado; lo que se persiste es el tramo y su etiqueta, nunca el texto marcado. | ADR-027 |
| Categorías garantizadas | Se anonimizan siempre: nombres de personas (sea cual sea su rol); identificadores (DNI, NIE, número de historia clínica, tarjeta sanitaria y otros de aseguramiento, de episodio asistencial y del personal sanitario); teléfono, fax y correo electrónico; dirección (vía, número, piso, código postal y localidad); fecha de nacimiento. | ADR-013; Arquitectura §4 |
| Categorías sin garantía | Hospital, centro de salud e institución: se sustituyen si se detectan, pero no cuentan para la confianza del documento ni para las comprobaciones de fuga. | ADR-013; Arquitectura §4 |
| Datos que no se anonimizan | Las demás fechas del documento (informe, extracción, consulta), la edad, el sexo, la profesión y el país: son contexto clínico. | ADR-013; Arquitectura §4 |
| Niveles de anonimización | Nivel 1: Presidio, etiquetado y validación automática con umbral de hallazgo y umbral de documento. Nivel 2: validación reforzada sobre texto de OCR local. Nivel 3: revisión manual del paciente sobre el resultado ya anonimizado. Marcar es opcional, pero la revisión es la puerta: mientras el documento está pendiente no participa en la conversación, y cuando la revisión termina pasa a validado. | ADR-003; ADR-027; Arquitectura §4 |
| Umbral de hallazgo | Puntuación por debajo de la cual una detección se descarta como ruido. Lo que lo supera y pasa los filtros de falsos positivos se anonimiza. Configurable. | ADR-013; Arquitectura §4 |
| Umbral de documento | Confianza del documento por debajo de la cual el documento se retiene. Configurable. | ADR-013; Arquitectura §4 |
| Confianza del documento | Mide si los datos personales de las categorías garantizadas se han detectado bien. No la rebajan la duda sobre el rol (las etiquetas de persona cuentan como una sola categoría) ni las categorías sin garantía. Un documento sin entidades de categorías garantizadas tiene confianza máxima. Su fórmula la fija ACO-023 al calibrar. | ADR-013 |
| Documento retenido | Documento con confianza por debajo del umbral de documento: no se carga, no pasa a la conversación y no se guarda ni el original ni el resultado anonimizado. Solo queda un registro en `AUDITORIA_RETENCION`, sin contenido ni nombre del fichero (fecha, tipo de documento y motivo). No pasa a la revisión del Nivel 3: se descarta. | ADR-013; ADR-024; ADR-027; Arquitectura §4 |
| Documento ilegible | Documento del que no se extrae texto o cuya confianza media de OCR, ponderada por longitud y normalizada a 0–1, queda por debajo de 0,60. No se procesa y se avisa al paciente con un motivo distinto del de baja confianza. | ADR-013; ADR-023; Arquitectura §4 |
| LLM gateway | Módulo por el que pasa toda llamada a Claude API. Integra el control de gasto y el clasificador de intención. | ADR-006; ADR-028; Arquitectura §8 |
| Clasificador de intención | Antes de la llamada principal, asigna al último mensaje del paciente `en_ambito` o `fuera_de_ambito`. La duda se resuelve a favor del paciente (`en_ambito`); si falla, la conversación sigue con el prompt como barrera; si la pregunta es `fuera_de_ambito`, no hay llamada principal y se devuelve una respuesta fija. | ADR-028; Arquitectura §8, §14 |
| Motivos del desbloqueo | `MOTIVO_SOLICITUD` y `MOTIVO_RESOLUCION` son dos catálogos cerrados y separados. El paciente elige uno del primero, si quiere; el administrador elige uno del segundo, obligatorio al denegar y opcional al aprobar. No hay texto libre en ninguna de las dos pantallas ni en las dos tablas. | ADR-021; Arquitectura §2, §8, §11 |
| Crédito | Tope diario y mensual por paciente, crédito acumulado con el sobrante diario, desbloqueo manual, modo pruebas, marca de susceptible de bloqueo y de crédito infinito. | Arquitectura §8 |
| Glosario (D6) | Se construye progresivamente con el LLM, sin semilla inicial validada. Cada entrada tiene un estado de validación. | Arquitectura §6 |
| Origen de la respuesta (D7) | Fuente recuperada (documento del paciente, glosario o RAG) o conocimiento interno del LLM, indicado con claridad. | Arquitectura §6 |
| Preferencia del resumen | Ocultar o Anotar un campo o sección del resumen clínico. Vive separada del resumen y se reaplica en cada generación. | Arquitectura §7 |
| Registro de auditoría | Cinco eventos en dos tablas: `AUDITORIA` guarda los cuatro generales (`documento_cargado`, `documento_borrado`, `historial_consultado`, `cuenta_borrada`); `AUDITORIA_RETENCION` guarda el documento retenido. Lista cerrada, sin texto libre. La aplicación solo inserta; un canal de lectura separado consulta y dos funciones con privilegio propio purgan y anonimizan. | ADR-024; Arquitectura §11 |
| Derecho al olvido | Borrado completo y verificable de los datos vivos asociados a un UUID. Las copias de seguridad rotan y la supresión las alcanza en 30 días como máximo. | ADR-025; ADR-026; Arquitectura §11, §13 |

## 2. Identificadores

- **Paciente:** UUID asignado o resuelto por Keycloak. Es el único identificador del paciente en ACOMPAS. *(ADR-001, ADR-022; Arquitectura §9; Modelo E/R PACIENTE)*
- **Resto de entidades:** todas las claves primarias son UUID. Los genera la aplicación como `uuid4`, salvo los que sean clave foránea a un UUID de Keycloak. Las claves foráneas son UUID con integridad referencial, salvo `AUDITORIA.actor_id`, que es una referencia polimórfica. *(ADR-022; Modelo E/R §2)*
- **Etiquetas:** `numero` dentro de cada documento; no existe numeración global. *(ADR-012)*
- **Posiciones de las etiquetas:** `posicion_inicio` y `posicion_fin` se anclan al texto canónico del documento anonimizado, en el intervalo semiabierto `[inicio, fin)`, base 0 y en puntos de código. Nunca al documento original. *(ADR-022)*

## 3. Entidades

*(Modelo E/R §2. Se listan los atributos y las restricciones relevantes; las descripciones completas están en el Modelo E/R.)*

| Entidad | Atributos (tipo · restricción) | Notas con fuente |
|---|---|---|
| ADMINISTRADOR | administrador_id UUID PK · keycloak_id VARCHAR UNIQUE NN · nombre VARCHAR NN · email VARCHAR NN · activo BOOLEAN NN · creado_en TIMESTAMP NN | Única cuenta interna (ADR-002). Una cuenta de Keycloak corresponde a un solo administrador (ADR-022). |
| PACIENTE | paciente_id UUID PK (de Keycloak) · creado_en TIMESTAMP NN · activo BOOLEAN NN | Sin email ni datos personales (ADR-001). activo = false si se ha solicitado el derecho al olvido. |
| EMAIL_AUTORIZADO | email_autorizado_id UUID PK · email VARCHAR UNIQUE · autorizado_por VARCHAR · usado BOOLEAN · creado_en TIMESTAMP | Sin FK ni referencia al UUID (ADR-009). En el Sprint 1 la comprobación es aplicativa, en cada petición protegida, contra `EMAILS_AUTORIZADOS` (ADR-017); la tabla vuelve en el Sprint 2. |
| TIPO_DOCUMENTO | tipo_doc_id UUID PK · nombre VARCHAR NN · descripcion TEXT | Catálogo. |
| DOCUMENTO | documento_id UUID PK · paciente_id UUID FK · tipo_doc_id UUID FK · nombre VARCHAR NN (genérico) · ruta_almacen VARCHAR NN · hash_fichero VARCHAR NN · hash_texto_anonimizado VARCHAR(64) NN · posiciones_validas BOOLEAN NN · estado_anon VARCHAR NN · confianza_automatica DECIMAL (0–1) · validado_en TIMESTAMP · creado_en TIMESTAMP NN | ruta_almacen apunta al documento **anonimizado**; la tecnología de almacenamiento está abierta (ADR-005, ADR-010). Índice único (paciente_id, hash_fichero) (ADR-012). `hash_texto_anonimizado` es el control de integridad de las posiciones y `posiciones_validas` indica si siguen siendo válidas; la invalidez es del documento, no de la fila (ADR-022). `estado_anon` admite `pendiente` y `validado`. El documento retenido no se guarda: ver §5. |
| TIPO_ETIQUETA | tipo_etiqueta_id UUID PK · etiqueta VARCHAR NN · descripcion TEXT | Catálogo de tipos sin numeración (ADR-012). Ejemplos del Modelo E/R: `[PACIENTE]`, `[SANITARIO]`, `[HOSPITAL]`, `[FECHA_NACIMIENTO]` y `[MARCA_USUARIO]`; el catálogo exacto sigue abierto salvo esa marca (ADR-027). |
| ETIQUETA_ANONIMIZACION | etiqueta_id UUID PK · documento_id UUID FK · tipo_etiqueta_id UUID FK · numero INTEGER NN · tipo_entidad VARCHAR NN · fuente VARCHAR NN · confirmada BOOLEAN NN · posicion_inicio INTEGER NN · posicion_fin INTEGER NN | Sin valor original (ADR-012). `numero` numera por documento (`[SANITARIO_1]`, `[SANITARIO_2]`…). `tipo_entidad` usa códigos como `'NOMBRE'`, `'FECHA_NACIMIENTO'`, `'PERSONAL_SANITARIO'`, `'HOSPITAL'`, `'NHC'` o `'MARCA_USUARIO'`; el catálogo no está cerrado (ADR-013, ADR-027). `confirmada` es cierto si la detección superó el umbral automático; en las marcas manuales vale `false` (ADR-027). fuente ∈ {`presidio`, `paciente`} (ADR-003). Las posiciones se anclan al texto canónico, son `NOT NULL` y no se recalculan (ADR-022). |
| SESION | sesion_id UUID PK · paciente_id UUID FK · titulo · tema · iniciada_en NN · ultima_actividad NN · activa NN | Varias conversaciones temáticas por paciente (S3). |
| MENSAJE | mensaje_id UUID PK · sesion_id UUID FK · rol VARCHAR NN (`usuario`/`asistente`) · contenido TEXT NN · tokens_usados INTEGER · fragmentos_rag UUID[] · creado_en NN | Índice (sesion_id, creado_en). |
| PUBLICACION | publicacion_id UUID PK · pmcid NN · titulo NN · autores · año · doi · tipo_evidencia · curada NN · activa NN · indexada_en NN · invalidada_en · motivo_invalidacion · referencia_curaduria | RAG (Fase 1.5). Índice parcial WHERE activa = true. |
| FRAGMENTO_RAG | fragmento_id UUID PK · publicacion_id UUID FK · contenido TEXT NN · embedding VECTOR NN · posicion INTEGER NN · creado_en NN | Índice HNSW. La dimensión de 768 es **provisional**: depende del modelo de embeddings y del chunking, que están abiertos. *(Arquitectura §16 nº 14)* |
| AUDITORIA | auditoria_id UUID PK · actor_id UUID · actor_tipo VARCHAR (`paciente`/`administrador`/`sistema`) · paciente_id UUID FK · accion VARCHAR NN · entidad_afectada VARCHAR · entidad_id UUID · ip_origen VARCHAR · resultado VARCHAR NN (`exito`/`error`) · ocurrido_en TIMESTAMPTZ NN (inmutable) | Los cuatro eventos generales: `documento_cargado`, `documento_borrado`, `historial_consultado`, `cuenta_borrada`. Lista cerrada, sin `detalle` ni texto libre. `actor_id` es polimórfico, sin FK estricta. `ip_origen` es dato personal: solo se conserva aquí y cae con la retención de la fila. Retención de seis meses. La aplicación solo inserta (ADR-024). |
| AUDITORIA_RETENCION | id UUID PK · ocurrido_en DATE NN · tipo_documento VARCHAR NN · motivo VARCHAR NN (`baja_confianza`) | Evento del documento retenido por baja confianza. No lleva paciente, actor, IP ni entidad, porque no hay entidad persistida a la que apuntar (ADR-024). |
| PREFERENCIA_RESUMEN | preferencia_id UUID PK · paciente_id UUID FK · tipo VARCHAR NN (`ocultar`/`anotar`) · campo_o_seccion NN · texto TEXT · alcance NN (por defecto `siempre`) · creado_en NN | Arquitectura §7. |
| CONSUMO_LLM | consumo_id UUID PK · paciente_id UUID FK · tokens_consumidos INTEGER NN · creado_en NN | Una fila por llamada a través del gateway (ADR-006). |
| CREDITO_PACIENTE | paciente_id UUID PK/FK (1:1) · tope_diario DECIMAL NN · tope_mensual DECIMAL NN · credito_acumulado DECIMAL NN · susceptible_bloqueo NN · credito_infinito NN · modo_pruebas NN · actualizado_en NN | Arquitectura §8. |
| MOTIVO_SOLICITUD | motivo_solicitud_id UUID PK · etiqueta VARCHAR NN · descripcion TEXT · activo BOOLEAN NN | Catálogo cerrado de motivos que el paciente elige al solicitar un desbloqueo. No comparte valores con MOTIVO_RESOLUCION. Nace sin filas; la lista la fija la ficha de UC-23/UC-24 (ADR-021). Un valor referenciado no se borra: se marca inactivo. |
| MOTIVO_RESOLUCION | motivo_resolucion_id UUID PK · etiqueta VARCHAR NN · descripcion TEXT · activo BOOLEAN NN | Catálogo cerrado de motivos de la resolución. Sus etiquetas se redactan para el paciente, porque las ve en el historial; son frases neutras (ADR-021). |
| SOLICITUD_DESBLOQUEO_CREDITO | solicitud_id UUID PK · paciente_id UUID FK · fecha_solicitud NN · motivo UUID FK · estado NN (`pendiente`/`aprobada`/`denegada`) · administrador_id UUID FK · fecha_resolucion · motivo_resolucion UUID FK | Solo la resuelve un administrador. `motivo` es FK a MOTIVO_SOLICITUD, opcional; `motivo_resolucion` es FK a MOTIVO_RESOLUCION, obligatorio al denegar y opcional al aprobar. No hay texto libre (ADR-021). |
| ENTRADA_GLOSARIO | termino_id UUID PK · termino NN · definicion NN · fuente · estado_validacion NN · fecha_cambio_estado · creado_en NN | Entidad independiente. `estado_validacion` ∈ {`pendiente`, `validada`, `corregida`, `descartada`}. |

NN = NOT NULL.

## 4. Relaciones

*(Modelo E/R §3)*

- PACIENTE 1:N DOCUMENTO, SESION, PREFERENCIA_RESUMEN, CONSUMO_LLM, SOLICITUD_DESBLOQUEO_CREDITO y AUDITORIA (como paciente afectado). PACIENTE 1:1 CREDITO_PACIENTE.
- DOCUMENTO 1:N ETIQUETA_ANONIMIZACION. TIPO_DOCUMENTO 1:N DOCUMENTO. TIPO_ETIQUETA 1:N ETIQUETA_ANONIMIZACION.
- SESION 1:N MENSAJE. MENSAJE N:M FRAGMENTO_RAG. PUBLICACION 1:N FRAGMENTO_RAG.
- ADMINISTRADOR 1:N SOLICITUD_DESBLOQUEO_CREDITO (resolución). AUDITORIA.actor_id es polimórfico.
- MOTIVO_SOLICITUD 1:N SOLICITUD_DESBLOQUEO_CREDITO. MOTIVO_RESOLUCION 1:N SOLICITUD_DESBLOQUEO_CREDITO.
- EMAIL_AUTORIZADO → PACIENTE: relación lógica, sin FK; el paciente solo se crea si su email está autorizado.

## 5. Alineación de las fuentes derivadas

El Modelo E/R v0.11 ha alineado los puntos que en la generación anterior se resolvían por prevalencia o quedaban abiertos:

| Tema | Estado en las fuentes |
|---|---|
| Estados de ENTRADA_GLOSARIO | Coinciden con la Arquitectura §6 y §9: `pendiente`, `validada`, `corregida` y `descartada`. |
| Etiquetas de persona | TIPO_ETIQUETA usa `[SANITARIO]` y ETIQUETA_ANONIMIZACION, `[SANITARIO_1]` y `'PERSONAL_SANITARIO'`. Coinciden con la Arquitectura §4 y ADR-013. |
| Documento retenido | DOCUMENTO ya no guarda el documento retenido ni admite el estado `retenido_baja_confianza`: `estado_anon` solo tiene `pendiente` y `validado`, y la confianza por debajo del umbral implica que no se guarda (ADR-013). El registro vive en `AUDITORIA_RETENCION` (ADR-024) y el documento no pasa por el Nivel 3 (ADR-027). |
| Posiciones de las etiquetas | Cerradas por ADR-022: se anclan al texto canónico del documento anonimizado, en `[inicio, fin)`, base 0 y en puntos de código, y son `NOT NULL`. `DOCUMENTO` guarda el hash del texto y si las posiciones siguen siendo válidas. |
| Motivos del desbloqueo | Cerrados por ADR-021: `MOTIVO_SOLICITUD` y `MOTIVO_RESOLUCION` son dos catálogos; las dos columnas de la solicitud pasan a clave foránea y no hay texto libre. |
| Registro de auditoría | Cerrado por ADR-024: `AUDITORIA` sin `detalle`, con `ocurrido_en` y cuatro eventos de lista cerrada; `AUDITORIA_RETENCION` para el documento retenido. |
| Marca manual del Nivel 3 | Cerrada por ADR-027: `[MARCA_USUARIO]` es un tipo del catálogo, `tipo_entidad = 'MARCA_USUARIO'`, `fuente = 'paciente'` y `confirmada = false`. |

No queda ninguna discrepancia abierta entre el Modelo E/R y las fuentes normativas en estos puntos. El catálogo exacto de etiquetas y de `tipo_entidad` sigue abierto, salvo `[MARCA_USUARIO]`, y los valores concretos de los dos catálogos de motivos los fija la ficha de UC-23/UC-24 (ver Cuestiones abiertas).

## Cuestiones abiertas

| Cuestión | Fuente |
|---|---|
| Almacenamiento del documento anonimizado (tecnología de ruta_almacen) | Arquitectura §16 nº 2; ADR-010 |
| Modelo de embeddings, dimensionalidad y chunking. La dimensión de 768 del Modelo E/R es provisional. | Arquitectura §16 nº 14; ADR-007 (Fuera de esta decisión) |
| Algoritmo y longitud de `hash_fichero` y de `hash_texto_anonimizado`. ACO-038 propone SHA-256 en hexadecimal minúsculas, pendiente de confirmar en su revisión. | ADR-012 (Fuera de esta decisión); ADR-022; Modelo E/R (DOCUMENTO) |
| Momento en que se rellena `hash_texto_anonimizado`, que es `NOT NULL` mientras `estado_anon` solo distingue `pendiente` y `validado`. | Modelo E/R (DOCUMENTO) |
| Nombre exacto de la etiqueta genérica de persona, catálogo de etiquetas (TIPO_ETIQUETA) y catálogo de `tipo_entidad`, salvo `[MARCA_USUARIO]`. | ADR-013 (Fuera de esta decisión); ADR-027; Modelo E/R |
| Valores concretos de `MOTIVO_SOLICITUD` y `MOTIVO_RESOLUCION`: los fija la ficha de UC-23/UC-24; hasta entonces no se construye el selector. | ADR-021; Casos de Uso UC-23, UC-24; Wireframes 8, 9 y 10 |
| Ámbito del principio «sin textos libres»: la Arquitectura lo acota a los campos de formulario y no aclara si el historial del chat y el campo «Anotar» de las preferencias del resumen entran en él. | Arquitectura §2, §11; ADR-021 |
| Zona horaria de las fechas del Modelo E/R. `AUDITORIA.ocurrido_en` es `TIMESTAMPTZ` en UTC; el resto se escribe como `TIMESTAMP` y la aplicación usa UTC. | Modelo E/R §2 |
| Paciente con dos emails distintos en momentos diferentes | ADR-001 (Fuera de esta decisión) |
