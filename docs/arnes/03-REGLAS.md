# 03 — REGLAS

> Pieza del arnés de ACOMPAS. Es una capa derivada: no decide, no es fuente de verdad y se regenera, no se edita a mano. Ante cualquier conflicto prevalece la fuente oficial. Las versiones exactas de las fuentes constan en `docs/arnes/MANIFIESTO.md`.

## Objetivo y alcance

Reglas de negocio, privacidad, seguridad, arquitectura y proceso que debe cumplir cualquier ACO. Cada regla lleva un identificador `R-NN`, su fuente y la verificación correspondiente de 09-TESTS (`T-NN`).

## Qué no contiene

- El comportamiento transversal del agente (jerarquía, bloqueo, fases): está en `AGENTS.md`.
- Las cuestiones abiertas convertidas en reglas: siguen abiertas al final de esta pieza.
- Las reglas propias de funcionalidades posteriores al Sprint 1 se incluyen solo cuando un ACO del Sprint 1 podría contradecirlas. En ese caso se marcan con *(posterior a S1)*.

## Fuentes

- **Normativas:** ADR-001 a ADR-018; Arquitectura del Sistema (§2, §3, §4, §5, §6, §8, §9, §10, §11, §13, §14, §15, §16); Plan de Proyecto (§1, §2); Plan de Trabajo (§2, §4, §5, §8, §9, §10).
- **Derivadas:** Casos de Uso (UC-05, UC-07, UC-09); Fichas ACO de docs/aco/ (restricciones, criterios y BLOQUEO de ACO-012, 014, 015, 021, 022, 023, 024, 025, 028, 031 y 051).
- **Prevalencia:** las fuentes oficiales prevalecen sobre las derivadas. Una Ficha ACO o el arnés nunca cambian una decisión del Plan de Proyecto, de la Arquitectura del Sistema ni de un ADR aprobado. *(Plan de Trabajo §4, Ejecución con agente)* El orden completo de precedencia está en `AGENTS.md`.

## 1. Privacidad y datos de pacientes

| ID | Regla | Fuente | Verificación |
|---|---|---|---|
| R-01 | No se usa ningún dato real de paciente en ningún entorno (desarrollo, pruebas ni producción) hasta que estén operativos la anonimización, el derecho al olvido básico y el registro de auditoría. En el Sprint 1 no se usan documentos reales. | ADR-008; Arquitectura §11, §13; Plan de Trabajo §2 | T-01 |
| R-02 | Las pruebas, fixtures y demos usan datos sintéticos. Ningún dato sintético puede tomarse ni adaptarse de un documento real. | Plan de Trabajo §10; ACO-051 §8, §10 | T-01, T-02 |
| R-03 | El documento original no se persiste: se procesa en memoria o en un volumen efímero, y solo se guarda el resultado anonimizado. | ADR-005; Arquitectura §4, §9; Plan de Trabajo §10 | T-03 |
| R-04 | Ni el contenido de un documento clínico original ni el nombre de su fichero aparecen en logs, mensajes de error, fixtures de prueba, commits, documentación, capturas ni ficheros temporales persistentes. | Arquitectura §11 (Protección de datos); ADR-013 | T-04 |
| R-05 | Las reglas de privacidad verificables se comprueban con tests automatizados cuando resulte razonable. | Arquitectura §11 | T-01, T-04 |
| R-06 | No se guarda el valor original de ninguna entidad detectada, ni cifrado ni de ninguna otra forma. | ADR-012 | T-05 |
| R-07 | No se conserva el nombre del fichero original: el documento lleva un nombre genérico (tipo de documento + fecha de carga). | ADR-012; Arquitectura §9 | T-06 |
| R-08 | Las etiquetas de anonimización se numeran por documento, sin coherencia entre documentos. | ADR-012; Arquitectura §4 | T-07 |
| R-09 | Se guarda un hash criptográfico del fichero original, único por paciente (no global). Ante un duplicado se avisa al paciente en lugar de reprocesarlo; si el paciente borró antes el documento, puede volver a subirlo. *(Posterior a S1: no hay persistencia de documentos en el Sprint 1.)* | ADR-012 | T-22 |
| R-10 | ACOMPAS identifica al paciente solo por UUID y nunca almacena su email. La correspondencia email↔UUID la custodia en exclusiva Keycloak. | ADR-001; Arquitectura §9, §11 | T-08 |
| R-11 | Cifrado en reposo (PostgreSQL y almacenamiento de objetos, si aplica) y en tránsito (TLS 1.2+). | Arquitectura §11, §13 | T-23 (revisión) |

## 2. Anonimización

| ID | Regla | Fuente | Verificación |
|---|---|---|---|
| R-12 | Ningún documento entra en el sistema sin pasar por el módulo de anonimización. | Arquitectura §2, §4; Plan de Proyecto §1 | T-09 |
| R-13 | La validación es automática, sin revisión humana previa que bloquee el acceso, con dos umbrales distintos y configurables. **Umbral de hallazgo** (valor inicial 0,35): por debajo, la detección se descarta como ruido; todo lo que lo supera y pasa los filtros de falsos positivos se anonimiza, aunque su puntuación no sea alta. **Umbral de documento** (valor inicial 0,85): si la confianza del documento queda por debajo, el documento se retiene (R-49). Los valores iniciales y la fórmula de la confianza del documento se calibran con el corpus sintético de ACO-051; cambiarlos no requiere un ADR nuevo mientras se respete el criterio de ADR-013, y el cambio y su justificación quedan en la PR que lo hace. | ADR-013; ADR-003; Arquitectura §4; ACO-023 | T-10, T-33 |
| R-14 | Claude API no interviene en la detección ni en la sustitución de entidades. El Nivel 3 es la revisión manual del paciente, no una segunda pasada del modelo. | ADR-003; UC-05 | T-11 |
| R-15 | En el Sprint 1 solo se implementa el Nivel 1 (Presidio, etiquetado automático y validación automática con umbral de hallazgo y umbral de documento). Los Niveles 2 y 3 son del Sprint 2. | Arquitectura §4, §14 | T-24 (revisión) |
| R-16 | El OCR es exclusivamente local (Tesseract; docTR o PaddleOCR como alternativa). Ningún documento sale del servidor propio. *(Posterior a S1.)* | ADR-004 | T-24 (revisión) |
| R-17 | Se mantiene separado lo que se detecta de lo que se decide anonimizar. La detección (ACO-021, ACO-022) no fija la política ni los umbrales: la política la fija ADR-013 y la aplica ACO-023. | ACO-021 §5, §8, §9; ACO-022; ACO-023; ADR-013 | T-12 |
| R-18 | La API de anonimización no devuelve el texto original en su respuesta. | ACO-024; ACO-025 | T-13 |
| R-44 | **Se anonimizan siempre** (categorías garantizadas): nombres de personas, sea cual sea su rol; identificadores (DNI, NIE, número de historia clínica, tarjeta sanitaria y otros identificadores de aseguramiento, de episodio asistencial y del personal sanitario: empleo y colegiación); teléfono, fax y correo electrónico; dirección (vía, número, piso, código postal y localidad); fecha de nacimiento. | ADR-013; Arquitectura §4 | T-31 |
| R-45 | **Se anonimizan si se detectan, sin garantía:** hospital, centro de salud e institución. Se sustituyen por su etiqueta cuando se detectan, pero no cuentan para la confianza del documento ni para las comprobaciones de fuga. | ADR-013; Arquitectura §4 | T-31, T-36 |
| R-46 | **No se anonimizan** las demás fechas del documento (informe, extracción, consulta), la edad, el sexo, la profesión ni el país. **Ante la duda, se anonimiza**, salvo cuando tachar oculta el propio contenido clínico (nombres de pruebas, resultados, variantes genéticas): para eso están los filtros de falsos positivos. | ADR-013; Arquitectura §4 | T-34 |
| R-47 | La etiqueta de una persona indica su rol cuando se puede determinar, sin garantía: `[PACIENTE]`, `[SANITARIO_n]`, `[FAMILIAR_n]`. El rol se toma de la etiqueta del modelo, reforzada por pistas de contexto («Dr.», «Dra.», «Solicitante:» o la firma fechada indican personal sanitario; «Paciente:», paciente); si el modelo y el contexto se contradicen, prevalece el contexto. Si el rol no está claro, se usa la etiqueta genérica de persona numerada (`[PERSONA_n]`). Un rol erróneo no es una fuga; el acierto de rol se mide como indicador de calidad, sin bloquear. | ADR-013; Arquitectura §4 | T-35 |
| R-48 | La confianza del documento mide si los datos personales de las categorías garantizadas se han detectado bien. No la rebajan la duda sobre el rol de una persona (las etiquetas de persona cuentan como una sola categoría) ni las categorías sin garantía. Un documento sin ninguna entidad de categorías garantizadas tiene confianza máxima. ACO-023 define y documenta la fórmula; para que la duda de rol no la rebaje, usa las probabilidades de todas las etiquetas de persona del modelo, no solo la ganadora. | ADR-013 | T-36 |
| R-49 | **Documento retenido** (confianza por debajo del umbral de documento): no se carga ni pasa a la conversación, y no se guarda ni el original ni el resultado anonimizado. Se informa al paciente de que el documento no se ha podido procesar con garantías y de que puede intentarlo con otra copia. Solo queda un registro para auditoría, sin contenido ni nombre del fichero (fecha, tipo de documento, motivo). Es el comportamiento mientras no exista el Nivel 3. | ADR-013; Arquitectura §4 | T-10 |
| R-50 | **Documento ilegible** (texto extraído vacío): no se procesa y se avisa al paciente con ese motivo, distinto del de baja confianza. | ADR-013; Arquitectura §4 | T-37 |
| R-53 | **Propagación del rol entre menciones.** Dentro de un documento, una mención sin pista propia hereda el rol de otra mención del mismo nombre que sí la tiene. Se consideran el mismo nombre las mismas palabras, sin contar orden, mayúsculas, tildes ni puntuación; los tratamientos se ignoran para comparar, pero la pista se evalúa antes de quitarlos. Solo se propaga el rol de una mención con pista (R-47), nunca el que el modelo asigna sin ella. Una mención parcial hereda si tiene al menos dos palabras tras quitar los tratamientos, todas contenidas en el nombre con pista y más corta que él, y no coincide con otra persona distinta de la que hereda, cualquiera que sea su rol, incluida la genérica (no cuentan las menciones del mismo nombre ni las que están contenidas en él). La palabra suelta y la mención más larga no heredan. Una mención con pista propia conserva su rol. Si coincide con dos o más personas y todas tienen el mismo rol, se propaga ese rol sin agrupar; si son de roles distintos o alguna es genérica, no se propaga y queda `[PERSONA_n]`. La propagación no detecta nombres nuevos, no fusiona hallazgos y no cambia posiciones ni puntuaciones; la etiqueta final y la numeración son de ACO-023. No se guardan nombres ni valores originales. | ADR-014; ACO-022 P12, B9 | T-38 |

## 3. Identidad y acceso

| ID | Regla | Fuente | Verificación |
|---|---|---|---|
| R-19 | Keycloak self-hosted es el proveedor de identidad (OpenID Connect sobre OAuth 2.0). El 2FA es obligatorio para todos los usuarios. No se implementa un sistema de autenticación paralelo ni se guardan credenciales en la base de datos de ACOMPAS. | ADR-011; Arquitectura §11 | T-14 |
| R-20 | Las peticiones al backend llevan un JWT firmado y con expiración. El backend lo valida y aplica la autorización: rechaza los tokens ausentes o inválidos. | ADR-011; Arquitectura §3, §11; ACO-014 | T-15 |
| R-21 | Roles: paciente y administrador. Un paciente solo accede a sus recursos. | ADR-002; ADR-011 | T-16 |
| R-22 | Durante el piloto, solo pueden darse de alta los emails de la lista blanca autorizada por ACANPAN. La lista no enlaza con el UUID y no se guarda la correspondencia email↔UUID. Keycloak solo resuelve o crea el UUID de un email autorizado. La lista blanca no sustituye a la autenticación. En local y demo, la lista vive en una variable de entorno (R-56) como excepción temporal a ADR-009; la tabla `EMAIL_AUTORIZADO` vuelve en el Sprint 2. | ADR-009; ADR-017; ADR-001; Arquitectura §11; ACO-015 | T-17 |
| R-55 | **Sin tokens offline.** `offline_access` no forma parte del rol por defecto del realm (`default-roles-acompas`); se conservan `uma_authorization`, `view-profile` y `manage-account`, y el rol `offline_access` sigue existiendo en el realm por si se asigna de forma expresa. `scripts/check-realm.sh` comprueba el rol por defecto **efectivo** y sus composites. Una petición con `scope=openid offline_access` no devuelve un refresh token offline. | ADR-016; ADR-018; ACO-012 P16, P18 | T-40 |
| R-56 | **Mecanismo de la lista blanca en el Sprint 1.** La lista vive en `EMAILS_AUTORIZADOS` (`.env` local no versionado, direcciones separadas por comas); `.env.example` solo lleva un ejemplo con dominio `example.com`. Se aplica `strip()` y minúsculas a la lista y al email del token, y la comparación es exacta, sin comodines ni patrones de dominio. Se comprueba en el backend en **cada petición protegida**, después de validar el JWT y el rol de aplicación. Un token sin email, un email fuera de la lista o una lista ausente o vacía producen **403** con cuerpo genérico (`forbidden`), sin distinguir el motivo. Un usuario retirado pierde el acceso en la siguiente petición. Al arrancar se registra solo el número de direcciones, nunca sus valores; un rechazo no deja registro del email ni del `sub`. La lista no se devuelve por ningún endpoint. | ADR-017; ACO-015 §8 | T-41 |
| R-57 | **El email del usuario solo lo puede editar el administrador.** En el perfil de usuario del realm, `email.permissions.edit` es exactamente `["admin"]`. Como el perfil no viaja en el JSON del realm, se aplica después de la importación con `scripts/apply-user-profile.sh`, idempotente, limitado al endpoint del perfil del realm `acompas`, solo contra `localhost` o `127.0.0.1` y sin opción de forzarlo. `scripts/check-realm.sh` verifica el valor y no imprime credenciales ni `.env`. | ADR-017 | T-42 |
| R-58 | **Configuración del realm tras la importación.** El JSON declara `"defaultRole": {"name": "default-roles-acompas"}` para que el rol por defecto efectivo sea el declarado. Tras una importación limpia se ejecuta `scripts/apply-realm-config.sh`, que llama en orden a `scripts/apply-user-profile.sh` (R-57) y `scripts/apply-default-role.sh`; después, `scripts/check-realm.sh`. Los dos scripts son idempotentes, no admiten argumentos ni `--force`, no eliminan roles ni tocan otros composites y fallan con código distinto de cero si no pueden aplicar el cambio. Cualquier importación limpia posterior borra el perfil y exige volver a ejecutar el wrapper. | ADR-018; ADR-016; ACO-012 P16, P18 | T-43 |

## 4. Modelo de lenguaje y conversación

| ID | Regla | Fuente | Verificación |
|---|---|---|---|
| R-23 | Toda llamada a Claude API pasa por el LLM gateway. Ningún módulo llama a Claude API directamente. | ADR-006; Arquitectura §8 | T-18 |
| R-24 | Los secretos y credenciales nunca se almacenan en Git. La API key del proveedor LLM no aparece en el código fuente, en las respuestas HTTP, en los logs ni en el navegador. | Plan de Trabajo §10; ADR-015; ACO-028 | T-19, T-39 |
| R-25 | Prompt de sistema restringido al ámbito oncológico: el modelo declina educadamente las preguntas fuera de ese ámbito. | Arquitectura §3, §11 | T-20 |
| R-26 | Control de prompt injection: el prompt de sistema se estructura para rechazar instrucciones incrustadas en los documentos o en las preguntas, separando las instrucciones del sistema del contenido del usuario. | Arquitectura §11, §15 | T-20 |
| R-27 | Disclaimer permanente en la interfaz y en las respuestas: ACOMPAS no diagnostica ni sustituye al médico. Su texto literal y el punto de montaje los fija ACO-031 y se recogen en 04-INTERFAZ. | Arquitectura §11; Plan de Proyecto §1–2; ACO-031 | T-21 |
| R-28 | La respuesta indica su origen: la fuente recuperada en que se basa o, si no la hay, que procede del conocimiento interno del LLM (D7). Esta vía no amplía el ámbito permitido. | Arquitectura §6, §11; UC-09 | T-20 |
| R-29 | Control de gasto en el gateway: tope diario y mensual, crédito acumulado, uso del crédito con aviso, desbloqueo solo manual del administrador, modo pruebas (contabiliza sin bloquear, con crédito infinito) y marcas individuales. *(Posterior a S1: no lo exige ninguna ficha del Sprint 1.)* | Arquitectura §8; ADR-006 | T-25 (revisión) |
| R-54 | **Gestión de la API key de Claude.** En local y en la demo, `ANTHROPIC_API_KEY` se inyecta solo en el servicio `backend` desde un `.env` local no versionado (permisos 600 en Linux/WSL2), y `.env.example` recoge solo los nombres, con valores vacíos. La demo usa una clave del proyecto, con titular, cuenta y límite de gasto definidos; las claves personales son solo para desarrollo; Docker secrets y los gestores externos quedan para producción (Sprint 2). El proveedor construye el cliente con `api_key`, `base_url` explícito, `open_telemetry=False` y `DefaultHttpxClient(trust_env=False)`, y `load_settings()` rechaza cualquier variable `ANTHROPIC_*` distinta de `ANTHROPIC_API_KEY`, registrando solo el nombre y nunca el valor. Los loggers del SDK que puedan emitir contenido (`anthropic`, `httpx2`, `httpcore2` y sus hijos) quedan en nivel efectivo INFO o superior. La rotación es manual y el procedimiento se documenta en el README. | ADR-015; ACO-028 | T-39 |

## 5. Arquitectura y tecnología

| ID | Regla | Fuente | Verificación |
|---|---|---|---|
| R-30 | Una sola base de datos de aplicación: PostgreSQL con pgvector, SQLAlchemy como capa de acceso y Alembic para migraciones. Añadir otra base de datos o un motor vectorial requiere una decisión explícita (ADR). | ADR-007; Arquitectura §10 | T-26 (revisión) |
| R-31 | No se usa MinIO para ningún almacenamiento. El almacenamiento de objetos está pendiente de decisión. | ADR-010 | T-26 (revisión) |
| R-32 | Stack aprobado: Python + FastAPI, React, Keycloak, Microsoft Presidio, Claude API, LlamaIndex, sentence-transformers locales y Tesseract. No se introducen Kubernetes, microservicios, colas ni almacenamiento S3 sin una necesidad demostrada y un ADR. | Arquitectura §10; Plan de Trabajo §2, §5, §8 | T-26 (revisión) |
| R-33 | Docker Compose es el entorno común; nadie depende del VPS para desarrollar. | Plan de Trabajo §5; Arquitectura §13 | T-27 |
| R-34 | Los embeddings se generan localmente: ningún contenido del paciente sale del servidor para vectorizarse. *(Posterior a S1.)* | Arquitectura §5, §11 | T-26 (revisión) |

## 6. Proceso de trabajo

| ID | Regla | Fuente | Verificación |
|---|---|---|---|
| R-35 | Ningún cambio directo sobre main. Flujo: Issue → rama → desarrollo local → tests → PR → revisión de la otra persona → CI verde → merge. | Plan de Trabajo §2, §4; Arquitectura §13 | T-28 |
| R-36 | Ramas `feature/ACO-XXX-descripcion` y `fix/ACO-XXX-descripcion`. La PR enlaza su ficha y su Issue; la Issue es solo un puntero. | Plan de Trabajo §4, §10 | T-28 |
| R-37 | Merge siempre squash, con título «ID: título» y cuerpo breve. Si ha intervenido un agente de IA, el commit final lleva una sola línea Co-Authored-By. El revisor aprueba o rechaza sin modificar el contenido y hace el merge, salvo que el autor pida esperar. | Plan de Trabajo §4 | T-28 |
| R-38 | Requieren decisión conjunta (Issue «decisión conjunta» con 48 h para objetar): mover ACOs entre sprints, nuevas dependencias, componentes o cambios de stack (para las dependencias que nombra la ficha ejecutable, ver R-52), cambios de seguridad o privacidad, cambios de contratos de API entre áreas, reasignaciones, reestimaciones de más del 50%, cambios que afecten a lo acordado con ACANPAN y las cuestiones abiertas de arquitectura. | Plan de Trabajo §8 | T-29 (revisión) |
| R-39 | Puede decidirlo la persona responsable, informando en la PR: refactors internos del ACO, corrección de bugs, ampliación de tests y documentación, dividir un ACO en Issues sin cambiar su alcance y ajustes menores de estimación. | Plan de Trabajo §8 | T-29 (revisión) |
| R-40 | Hace falta un ADR cuando la decisión es difícil de revertir, afecta a la seguridad, la privacidad o los datos de pacientes, cambia el stack, afecta a más de un área o se aparta del Plan o de la Arquitectura. Un ADR aprobado no se edita: se sustituye. | Plan de Trabajo §9 | T-29 (revisión) |
| R-41 | Las APIs se documentan antes de integrar frontend y backend. Los cambios en los contratos de API entre áreas requieren decisión conjunta. Los puntos de entrega del Sprint 1 están en 08-PLAN. | Plan de Trabajo §8, §10 | T-30 |
| R-42 | Las funciones críticas tienen tests antes de darse por terminadas, y la CI está verde antes del merge. | Plan de Trabajo §10 | T-28 |
| R-43 | No se desactivan controles de seguridad para facilitar una prueba. | Plan de Trabajo §4 (Ejecución con agente) | T-29 (revisión) |
| R-51 | La ficha de alcance (`docs/aco/ACO-XXX.md`) contiene el objetivo, el alcance y los criterios de aceptación, sin responsable, estimación ni dependencias. La ficha ejecutable es la ficha de alcance ampliada con la plantilla `docs/aco/PLANTILLA.md`: el responsable del ACO la amplía al empezarlo, a mano o con un agente de IA, y la ampliación es el primer commit de la PR. El revisor revisa primero la ficha ampliada y después el código. | Plan de Trabajo §4 | T-28 |
| R-52 | La ficha ejecutable puede delegar decisiones técnicas acotadas si nombra explícitamente la decisión y sus límites; la delegación nunca cubre decisiones que requieren ADR, decisiones conjuntas ni cuestiones de seguridad o privacidad. Una dependencia que la ficha ejecutable nombra expresamente queda autorizada por la revisión de la ficha; si añade, retira o sustituye un componente del stack, sigue haciendo falta un ADR. | Plan de Trabajo §4 (Ejecución con agente), §9 | T-29 (revisión) |
| R-59 | Los hallazgos y las advertencias que no tengan decisión propia no abren Issue: se anotan como fila en el fichero de la PR que los encuentra, en `docs/seguimientos/` (`pr-<n>.md`), y anotar la fila no amplía el alcance de la ficha. Solo abren Issue el bloqueo, lo que queda fuera de alcance y el hallazgo o la advertencia que exijan una decisión. La fila pasa por abierta, en PR y cerrada, no se borra al cerrarse, lleva el sprint en que nació y se edita donde vive. El registro es un directorio con un fichero por PR y no se parte por sprints; la tabla completa la imprime `scripts/seguimientos.py` y `--check` valida columnas, estado, fecha, filas repetidas, líneas sueltas y nombre del fichero. Si el hallazgo aparece en una PR de otro repositorio, la fila va en la PR de `acompas` que encargó el cambio, o entra en la primera PR de `acompas` posterior si esa PR ya está mergeada. | Plan de Trabajo §4 (Ejecución con agente) | T-44 |
| R-60 | La descripción de la PR abre con «Qué se hace y por qué» y una línea «Qué conviene mirar», recoge después las cuatro categorías y se ofrece a revisión con la CI en verde, los tests ejecutados y la evidencia en el cuerpo. La revisión usa tres bloques —«Bloquea», «No bloquea» y «Dudas»— y dos rondas como máximo; a la tercera, la decisión se toma en una conversación de quince minutos. | Plan de Trabajo §4 | T-45 |
| R-61 | Las decisiones se lanzan por lotes, en dos carriles: la que bloquea algo —un BUILD, una demo, la matriz o una PR detenida— se abre sola y el mismo día; la que no bloquea se acumula y se lanza cuando hay dos o tres, y si lleva más de una semana en cola se lanza aunque vaya sola. El lote concede 48 h para objetar, cada decisión lleva su propia línea de veredicto dirigida a quien debe responder y lo acumulado no se implementa hasta que el lote queda aprobado. | Plan de Trabajo §8 (Mecánica) | T-46 |

## 7. Derecho al olvido y auditoría (posterior a S1)

Están previstos para el Sprint 2 *(Arquitectura §11, §14)*, y ningún ACO del Sprint 1 debe impedirlos:

- El borrado es completo y verificable para todos los datos asociados a un UUID, incluida la cuenta en Keycloak (Admin API). *(ADR-001; Arquitectura §11; UC-07)*
- El hash del fichero se borra con el documento (ADR-012). La secuencia de borrado de referencia del modelo de datos está en 02-DOMINIO y 07-INTERCAMBIO; el diseño definitivo está abierto.
- Registro de auditoría de accesos y operaciones sensibles (carga de documentos, borrados, accesos al historial). *(Arquitectura §11)*

## Cuestiones abiertas (no son reglas)

| Cuestión | Fuente |
|---|---|
| Objetivo de cobertura de Presidio. Más del 85% es objetivo de los Niveles 1–2, no criterio del Sprint 1. | ADR-003 (Fuera de esta decisión); Arquitectura §4 |
| Lista concreta de reconocedores, filtros de falsos positivos y términos permitidos: la fijan las fichas de ACO-022 y ACO-023 al ampliarse. | ADR-013 (Fuera de esta decisión); ACO-022; ACO-023 |
| Texto de los avisos al paciente (documento retenido e ilegible). | ADR-013 (Fuera de esta decisión) |
| Comprobación de que el documento es de tipo clínico antes de procesarlo. | Arquitectura §16 nº 8 |
| Uso de la confianza del OCR para detectar documentos ilegibles, y si los umbrales cambian en los Niveles 2 y 3 o con documentos reales. | Arquitectura §16 nº 9 |
| Diseño del Nivel 3 (marcado y ocultación en el momento de la carga, almacenamiento temporal durante la revisión, marcado posterior). Cuando exista, el documento retenido pasará a revisión obligatoria en lugar de descartarse. | Arquitectura §16 nº 10 |
| Gestión de secretos en producción, rotación automática y escáner de secretos en CI. | ADR-015 (Fuera de esta decisión) |
| Entorno de desarrollo: Docker Compose como base común y VPS solo cerca de la demo de diciembre. Decisión adoptada; falta redactar el ADR. | Arquitectura §16 nº 11 |
| Encaje mínimo y alcance del LLM gateway en el Sprint 1. | Arquitectura §16 nº 12; ACO-027 |
| Modelo de Claude y política de actualización de versiones. | Arquitectura §16 nº 13 |
| Sprint del clasificador de intención. | Arquitectura §16 nº 1 |
| Alternativa de almacenamiento de objetos. | Arquitectura §16 nº 2; ADR-010 |
| Modelo de datos definitivo (UUID como identificador, ETIQUETA_ANONIMIZACION). | Arquitectura §16 nº 5 |
| Calendario y corpus del RAG en S3–S4. | Arquitectura §16 nº 6 |
| Modelo de embeddings, dimensionalidad y chunking. | Arquitectura §16 nº 14; ADR-007 (Fuera de esta decisión) |
| Motor de OCR definitivo (solo si Tesseract no rinde). | Arquitectura §16 nº 15 |
| Regla de cálculo del crédito y de los topes. | Arquitectura §16 nº 16 |
| Contratación y configuración del VPS. | Arquitectura §16 nº 17 |
| Diseño del derecho al olvido y modelo del registro de auditoría. | Arquitectura §16 nº 3–4 |
| Valores de expiración y claims del JWT, flujo OIDC concreto, política de contraseñas y recuperación. | ADR-011 (Fuera de esta decisión) |
| Tono del LLM (D9). | Plan de Proyecto §1 |
| Contenido y límites de los campos de texto libre `motivo` y `motivo_resolucion` de la solicitud de desbloqueo: pueden contener datos identificativos y ninguna fuente fija validación, límite ni anonimización. | Modelo E/R (SOLICITUD_DESBLOQUEO_CREDITO); Wireframes, pantallas 8 y 9 |
