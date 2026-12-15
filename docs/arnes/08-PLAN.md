# 08 — PLAN

> Pieza del arnés de ACOMPAS. Es una capa derivada: no decide, no es fuente de verdad y se regenera, no se edita a mano. Ante cualquier conflicto prevalece la fuente oficial. Las versiones exactas de las fuentes constan en `docs/arnes/MANIFIESTO.md`.

## Objetivo y alcance

Orden de ejecución por ACO, dependencias y aceptación. El Sprint 1 se cerró el 12 de noviembre de 2026; el Sprint 2 le sigue, con ventana del 10 de noviembre al 23 de diciembre de 2026 y la matriz cerrada por el Documento Operativo Sprint 2 v0.6 (§7). La unidad mínima es el ACO. La Ficha ACO define el alcance y la aceptación. El Documento Operativo organiza el sprint, y **su matriz prevalece sobre las fichas** en responsable, revisión, estimación y dependencias. Cuando una cita dice «Documento Operativo §N» sin más, se refiere al del Sprint 1; el del Sprint 2 se cita siempre con su nombre.

## Qué no contiene

- El contenido íntegro de las fichas: el agente debe leer siempre la ficha de su ACO en `docs/aco/ACO-XXX.md`.
- La planificación de sprints posteriores al Sprint 2; de los bloques del Sprint 2 sin ficha se dice solo lo que dice el Documento Operativo §6.
- Cargas por persona, salvo lo que condiciona el orden.

## Fuentes

- **Normativas:** Plan de Proyecto (§4: S1 y su hito); Plan de Trabajo (§4, §6, §9, §10); Documento Operativo del Sprint 1 (§2, §6, §9, §10, §11, §12, §13, §14) y del Sprint 2 (§5, §6, §8, §9, §11, §12, §13, §14); Arquitectura del Sistema (§14, §16); ADR-013, ADR-014, ADR-015, ADR-021 a ADR-028 y ADR-030, los que nombran las dependencias de la matriz y el registro del Plan de Trabajo §9; ADR-033 (en revisión, #258) se cita como la decisión que espera ACO-043.
- **Derivadas:** Fichas ACO de docs/aco/ para el Sprint 1: ACO-011 a ACO-033, ACO-051 y ACO-052. Para el Sprint 2, la matriz del Documento Operativo y las fichas que existan: ACO-033, 034, 035, 036, 037, 038, 039, 040, 041, 047, 053 y 057; las demás filas se citan solo como las nombra la matriz.

## 1. Objetivo e hito del Sprint 1

- **Objetivo:** primera versión funcional, con conversación con Claude sobre un informe oncológico sintético, autenticación y anonimización básica. *(Plan de Proyecto §4)*
- **Hito, 9 de noviembre de 2026 (demo interna):** un usuario autorizado accede, usa la interfaz mínima, aporta un documento oncológico sintético, el sistema lo procesa con el flujo de anonimización previsto y obtiene una respuesta de Claude basada en el documento. Sin datos reales de pacientes. *(Documento Operativo §14)* El ensayo general fue el 6 de noviembre, y la demo se ejecutó el 9 desde un commit etiquetado.
- **Cierre del Sprint 1, 12 de noviembre de 2026** *(Documento Operativo §14)*: la demo se ejecutó y el sprint se cierra con la decisión conjunta #137 (opción A1). Los criterios D-01 a D-06 quedan cumplidos, con su evidencia en el acta #150. El criterio de ingeniería (D-07) queda **no cumplido**: la CI está verde y no hay secretos en Git, pero los tests E2E de ACO-033 no existen. El cierre con esa excepción lo autoriza la decisión #137 y no cambia el criterio oficial de la demo. ACO-033 pasa al Sprint 2 y ese criterio se traslada como criterio heredado.
- **Criterios de la demo** *(Documento Operativo §14; derivan del hito del Sprint 1)*. La demo se supera si se cumplen todos. Su verificación está en 09-TESTS §1.

| ID | Criterio | Qué debe ocurrir |
|---|---|---|
| D-01 | Reproducibilidad | Una persona nueva clona el repositorio, ejecuta `docker compose up -d --build` y obtiene en `/health` la respuesta `{"status":"ok"}`. |
| D-02 | Acceso | Un usuario de la lista blanca inicia sesión con 2FA vía Keycloak y uno no autorizado es rechazado. Las peticiones al API llevan un JWT validado. |
| D-03 | Documento sintético | Se sube desde la interfaz mínima y pasa por Presidio (Nivel 1) con etiquetado automático y los dos umbrales de ADR-013: el de hallazgo, por debajo del cual la detección se descarta como ruido, y el de documento, por debajo del cual el documento se retiene. Un documento con confianza baja se retiene y no se carga. Un documento ilegible (texto extraído vacío) no se procesa y se avisa al paciente con un motivo distinto del de baja confianza. |
| D-04 | No persistencia del original | Se verifica que el documento original no queda guardado; solo el resultado anonimizado. |
| D-05 | Conversación | Claude responde a partir del documento anonimizado, con el disclaimer visible y sin datos reales de pacientes en ningún punto. |
| D-06 | Calidad mínima | El conjunto de casos de prueba sintéticos (ACO-051/052) pasa en el flujo completo. Objetivo de detección: no se escapa ninguna entidad de las categorías que ADR-013 garantiza (nombres de personas, identificadores, teléfono, fax y correo electrónico, dirección y fecha de nacimiento), en los casos definidos. |
| D-07 | Ingeniería | CI verde, tests E2E (ACO-033) pasando, sin secretos en Git y todos los cambios integrados por PR revisada. **No cumplido en el cierre**: faltan los tests E2E de ACO-033, traspasado al Sprint 2. |

Quedan fuera de la demo: los Niveles 2 y 3, el RAG, el historial, el VPS, y el derecho al olvido y la auditoría completos. *(Documento Operativo §14; Arquitectura §14)* Los criterios de las demos siguientes se definen en cada Documento Operativo. *(Documento Operativo §14)*
- **Situación de partida:** GitHub con flujo de PR, Docker/WSL2, PostgreSQL + pgvector local, FastAPI con `/health`, CI con pytest en GitHub Actions, sin VPS. *(Documento Operativo §2)*

## 2. Matriz operativa (fuente única de responsable, revisión, estimación y dependencias)

*(Documento Operativo §6)*

| ACO | Trabajo | Responsable | Soporte / revisión | Estimación | Dependencias |
|---|---|---|---|---|---|
| 011 | Keycloak local | Miguel | Luis | 3–4 h | — |
| 012 | Realm/configuración | Miguel | Luis | 3–4 h | 011 |
| 013 | OAuth2/OIDC | Miguel | Luis | 4–5 h | 012 |
| 014 | Validación JWT | Miguel | Luis | 4–5 h | 013/007 |
| 015 | Whitelist piloto | Miguel | Luis | 2–3 h | 012/013 |
| 016 | React bootstrap | Miguel | — | 3–4 h | — |
| 017 | Layout | Miguel | Luis | 3–4 h | 016 |
| 018 | Login | Miguel | Luis | 4–5 h | 013/016 |
| 019 | API client | Miguel | Luis | 4–5 h | 014/018 |
| 020 | Servicio anonimización | Miguel | Luis | 8–10 h | — |
| 021 | Presidio + MEDDOCAN | Miguel | Luis | 10–12 h | 020 |
| 022 | Etiquetado automático | Miguel | Luis | 6–8 h | 021 |
| 023 | Umbral de confianza | Miguel | Luis | 6–8 h | 022 |
| 024 | API anonimización | Miguel | Luis | 6–8 h | 020–023 |
| 025 | No persistencia del original | Miguel | Luis | 4–6 h | 024 |
| 026 | Tests anonimización | Miguel | Luis | 8–10 h | 021–025 |
| 027 | LLM Gateway v0 / encaje | Luis | Miguel (define el encaje y revisa) | 6–8 h | — |
| 028 | Seguridad de API key | Miguel | Luis | 3–4 h | 027 |
| 029 | System prompt v0 | Luis | Miguel (revisa seguridad) | 5–6 h | — |
| 030 | Conversación sobre documento | Luis | Miguel | 8–10 h | 027/029 |
| 031 | Disclaimer | Luis | Miguel | 2–3 h | 030 |
| 032 | Flujo E2E | Miguel | Luis | 8–10 h | 019/024/030 |
| 033 | Tests E2E — **traspasado al Sprint 2** (#137): no llegó al Sprint 1; su estimación y dependencia están en la matriz del Sprint 2 (§7) | Miguel | Luis | 6–8 h en el Sprint 1; 12–16 h en el Sprint 2 (§7) | 032 |
| 051 | Datos sintéticos para demo | Luis | Miguel | 4–6 h | — |
| 052 | Casos de prueba | Luis | Miguel | 4–6 h | 030/032 |

ACO-007 («esqueleto del backend», FastAPI) se entregó en la PR #1 (merge `4f5e360`). Su ficha es histórica (`docs/aco/ACO-007.md`, #167): se añadió después y no reconstruye criterios de aceptación, estimación, responsable, revisión ni dependencias. La dependencia «013/007» del ACO-014 remite a ese trabajo, ya integrado en `main`, y no a un ACO pendiente del Sprint 1. *(Documento Operativo §6)*

## 3. Cadenas de dependencias y puntos de entrega

*(Documento Operativo §11)*

- Identidad: 011 → 012 → 013 → 014 → 015.
- Frontend/API: 016 → 017/018 → 019.
- Anonimización: 020 → 021 → 022 → 023 → 024 → 025 → 026.
- Conversación: 027 → 028/030; 029 → 030 → 031.
- E2E: 019 + 024 + 030 → 032 → 033.
- Demo: 051 + 052 alimentan la validación del flujo 032/033.
- **Puntos de entrega entre personas:** el cliente de API (019, Miguel) y la conversación (030, Luis) acuerdan el contrato de API antes de integrarse en 032. Lo mismo ocurre con la API de anonimización (024) y la conversación.

**Planificación semanal orientativa** *(Documento Operativo §9)*. Las semanas 1–2, del 15 al 28 de septiembre, se dedicaron a la base técnica; S3 a S6 recogen lo integrado en `main` y S7 y S8, lo que queda hasta la demo:

| Semana | Miguel | Luis |
|---|---|---|
| **S3** 29 sep–5 oct | ACO-020 y 021 | — |
| **S4** 6–12 oct | ADR-013, fichas ACO y arnés (documentación) | ACO-051 |
| **S5** 13–19 oct | ACO-011, 016 y 022 | ACO-027 y 029 |
| **S6** 20–27 oct | ACO-012 y 017 | ACO-030 |
| **S7** 28 oct–2 nov | ACO-013 (#90), 022 (#89) y 021 (#94), pendientes de merge; #85 (ADR-014 en el Plan de Trabajo y cierre de la cuestión 7 en la Arquitectura); ACO-014, 015, 018 y 023 | ACO-031 y revisión de las PR de Miguel |
| **S8** 3–9 nov | ACO-019, 024, 025, 026 y 032; ACO-028 si ADR-015; ensayo general el 6. **ACO-033 no llegó y pasa al Sprint 2 (#137)** | ACO-052, revisión de 019–033 y ensayo |

Checkpoint del 3 de noviembre: ACO-019 y ACO-024 integrados o en revisión; sin ellos no arranca ACO-032. Ensayo general el 6 de noviembre, con el mismo guion y la misma checklist que la demo, y congelación de `main` esa noche; la demo del 9 se ejecutó desde un commit etiquetado. **No hay recorte de alcance:** ACO-052 y ACO-026 se mantuvieron completos. La única flexibilidad era ACO-028, que depende de ADR-015 y no es criterio de demo. *(Documento Operativo §9)*

## 4. Alcance del Sprint 1

**Fuera de alcance del Sprint 1** *(Documento Operativo §12; Arquitectura §14)*: documentos reales de pacientes; anonimización de Niveles 2 y 3; RAG completo; VPS y despliegue de producción; persistencia e historial de conversaciones; derecho al olvido y auditoría completos (Sprint 2); cambios de alcance no aprobados.

**Traspaso al Sprint 2** *(Documento Operativo §6, §14)*: ACO-033 (tests E2E) no llegó al Sprint 1 y pasa al Sprint 2 con su criterio de demo como criterio heredado. Su estimación y dependencia están en la matriz del Sprint 2 (§7).

**LLM gateway** *(Documento Operativo §13)*: ACO-027 fija el encaje mínimo que permite el flujo conversacional del Sprint 1, con el encaje arquitectónico definido y revisado por Miguel. **No debe convertirse en un desarrollo de plataforma completo.** El sprint de la implementación completa es provisional.

**Sprint 2** *(Plan de Trabajo §6; Documento Operativo Sprint 2 §6)*: la matriz vigente cierra trece filas —ACO-034 a ACO-039, ACO-041, ACO-043, ACO-044, ACO-046, ACO-047, ACO-056 y ACO-057— con estimación, responsable, revisión y dependencias (§7). Tienen ficha ACO-033, 034, 035, 036, 037, 038, 039, 040, 041, 047, 053 y 057; las demás se citan solo como las nombra la matriz. **No se implementan en el Sprint 1.**

## 5. Estado de las fichas y aceptación por ACO

La ficha es la fuente del alcance y de los criterios de aceptación *(Plan de Trabajo §4)*:

- **Ficha de alcance:** la de `docs/aco/ACO-XXX.md`, con objetivo, alcance y criterios de aceptación, sin responsable, estimación ni dependencias (están en la matriz de §2).
- **Ficha ejecutable:** la ficha de alcance ampliada con la plantilla `docs/aco/PLANTILLA.md`. El responsable del ACO la amplía al empezarlo, a mano o con un agente de IA, y la ampliación es el **primer commit de la PR** del ACO. El revisor revisa primero la ficha ampliada y después el código. Un agente no empieza BUILD sobre una ficha sin ampliar (`AGENTS.md`).

Estado de las fichas en el commit del manifiesto:

| Estado de la ficha | ACO |
|---|---|
| Ficha ejecutable con criterios confirmados en la revisión de su PR | 011, 012, 013, 014, 016, 017, 018, 019, 022, 023, 024, 025, 026, 027, 028, 029, 030, 031, 032 (con la presentación del resultado, P8, revisada en #149), 034 (#208), 035 (#210), 041 (#232), 047 (#213), 051, 052 |
| Ficha revisada, con puntos confirmados y la ejecución de P9 y P10 anotada | 015 |
| Ficha ejecutable (criterios AC-01…AC-09, tests, componentes y BLOQUEO), sin indicación expresa de estado | 021 |
| Ficha con criterios propuestos por el responsable, pendientes de confirmar en la revisión de su PR | 038 |
| Ficha de alcance | 020, 033, 036, 039, 040, 053, 057 |
| Ficha histórica: entregada antes de las fichas; no reconstruye criterios de aceptación, estimación, responsable, revisión ni dependencias | 001, 006, 007 |

Las fichas del Sprint 2 que no figuran en la tabla no existen todavía: su fila de la matriz (§7) da la estimación, el responsable, la revisión y las dependencias, pero el alcance y los criterios de aceptación se fijan al ampliar la ficha. El resumen de alcance que sigue es el del Sprint 1; el del Sprint 2 está en cada ficha y en la matriz de §7.

Resumen de alcance de cada ACO *(fichas, §Objetivo, §Incluye y §Fuera de alcance; el texto completo está en cada ficha)*:

| ACO | Debe quedar hecho | Fuera de alcance |
|---|---|---|
| 011 | Keycloak ejecutable en local, reproducible y preparado para el realm | Realm y OIDC (012–013) |
| 012 | Realm reproducible, con configuración base para clientes y usuarios del piloto, `defaultRole` explícito y sin `offline_access` en el rol por defecto; configuración posterior a la importación con scripts; documentado | Flujo OIDC de la app (013) |
| 013 | Cliente y protocolo OIDC; login verificable en local; configuración documentada | JWT (014), whitelist (015) |
| 014 | El backend rechaza tokens ausentes o inválidos y acepta uno válido; pruebas de autorización | Redefinir Keycloak/OIDC |
| 015 | Acceso del usuario autorizado; rechazo del no autorizado con 403 genérico; lista en `EMAILS_AUTORIZADOS` (local/demo); sin correspondencia email↔UUID en ACOMPAS | Sustituir Keycloak; gestión completa de usuarios |
| 016 | React ejecutable en local con la estructura inicial | Layout y login (017–018) |
| 017 | Layout navegable para el login y la conversación, sin funciones fuera del Sprint 1 | Autenticación (018) |
| 018 | Login sobre `AuthShell` (sin cabecera, navegación, pie ni disclaimer) con el flujo configurado; resultado compatible con el backend; errores básicos; utilizable a 360 px sin scroll horizontal | Cliente de API (019); layout y `AuthShell` (017) |
| 019 | Cliente centralizado con autenticación; contrato documentado para 032 | API de anonimización (024) |
| 020 | Contrato de entrada y salida sobre texto, invocable desde Python, sin persistencia del original, con tests unitarios | Presidio, reconocedores, umbral, API HTTP |
| 021 | `AnalyzerEngine` en español con MEDDOCAN y puntuaciones; mapeo explícito | Reconocedores propios, política, umbral, anonimización, API, persistencia |
| 022 | Reconocedores específicos para identificadores clínicos españoles; cobertura de los identificadores del Sprint 1; asignación de rol por pistas de contexto y propagación entre las menciones del mismo nombre (R-53); separación detección/decisión | Umbral y política (023) |
| 023 | Umbral configurable y documentado; filtros de falsos positivos; separación detectado/anonimizado; no pasan documentos que no validen | API HTTP (024); persistencia; olvido |
| 024 | Endpoint interno documentado; texto → anonimizado según 020; errores; no devuelve el original | Persistencia del original (025) |
| 025 | Original fuera de la BD, del almacenamiento y de los logs; respuesta mínima; tests de ausencia de persistencia | Olvido y auditoría completos |
| 026 | Tests de detección, anonimización, umbral y falsos positivos, API y no persistencia, en CI | Niveles 2 y 3; cobertura de producción |
| 027 | Contrato mínimo entre conversación y proveedor; integración mínima con Claude; secretos compatibles con 028; encaje revisado | Plataforma completa; RAG |
| 028 | Clave por configuración segura del backend; fuera del código, de las respuestas HTTP y del navegador; pruebas o revisión | Gateway completo (027) |
| 029 | Prompt versionado: comprensión, no diagnóstico; restricciones de seguridad; control inicial de prompt injection | Flujo conversacional (030) |
| 030 | Consulta sobre el documento; contexto controlado; respuesta visible; sin documentos reales | Disclaimer (031); RAG |
| 031 | Disclaimer en el pie permanente de `AppShell`, slot `disclaimer` (el punto definido por UX); aclara que no sustituye al profesional; respuestas no presentadas como diagnóstico; legible a 360 px | Cambiar el contenido clínico, los controles técnicos, el layout o `AppShell` |
| 032 | Login → acceso autorizado → subida (pantalla 3) → anonimización → resultado de la validación (pantalla 4) → conversación → respuesta, todo dentro de `AppShell`; utilizable a 360 px; contratos integrados; ejecutable en local | Funciones de producción; datos reales; revisión manual de la pantalla 4 (S2); contenido del disclaimer (031) |
| 033 | E2E: caso feliz, usuario no autorizado y documento que no valida (si el flujo lo contempla); CI o dependencia documentada. **Traspasado al Sprint 2** (#137): no llegó al Sprint 1 | Sustituir los tests de 026 |
| 051 | Corpus sintético y manifiesto (ver 06-SEMILLA) | Ver ficha §5 |
| 052 | Casos de consulta, fuera de alcance, disclaimer y seguridad conversacional, preparados para la demo | Ampliar el alcance funcional |

**Política de anonimización del Nivel 1** (ADR-013, en el registro del Plan de Trabajo §9, que resuelve el umbral y el documento retenido de ACO-023): las reglas que aplican ACO-022, ACO-023 y ACO-026 están en 03-REGLAS (R-13, R-44…R-50, R-53), y sus verificaciones, en 09-TESTS. La propagación del rol entre menciones del mismo nombre la fija ADR-014; la gestión de la API key, ADR-015 (R-54).

**Criterio de revisión común de las fichas de alcance:** la persona revisora comprueba que el código implementa el objetivo de la ficha, que se respetan las dependencias, que hay pruebas cuando el comportamiento es verificable y que no se introducen datos reales, persistencia ni secretos fuera del alcance. *(Fichas ACO, §Criterio de revisión)*

## 6. Definition of Done

*(Plan de Trabajo §10; Documento Operativo §10)*

La Definition of Done es **única**: la del Plan de Trabajo §10. El Documento Operativo no la repite y añade un solo criterio propio del Sprint 1.

- Criterios de aceptación de la ficha cumplidos.
- Código implementado y revisado.
- Tests correspondientes ejecutados y CI verde.
- Documentación actualizada cuando corresponda.
- Sin secretos ni datos reales de pacientes.
- Integraciones afectadas comprobadas.
- PR enlazada a su ficha e Issue.
- *(Criterio propio del Sprint 1)* Funciona en Docker/local o deja documentada cualquier dependencia adicional.

## 7. Sprint 2 — matriz vigente

*(Documento Operativo Sprint 2 §5, §6, §8, §9, §11, §12, §13; Plan de Trabajo §6)*

**Ventana y capacidad.** Del 10 de noviembre al 23 de diciembre de 2026 (#254): 44 días naturales, de los que 32 son laborables de lunes a viernes. Se descuentan dos días no laborables —7 de diciembre, traslado del 6, que cae en domingo, y 8 de diciembre, festivo— y quedan 30 días laborables útiles. Capacidad teórica ≈293 h —Miguel ≈240 h a 40 h/semana; Luis ≈53 h, con 10 h/semana hasta el 8 de diciembre y 7 h/semana desde el 9 (#168)—; techo al 80 % ≈235 h (Miguel ≈192 h, Luis ≈43 h), con el tiempo de revisión dentro del 80 % (decisión #144, punto A). *(§5)*

**Carga comprometida.** Las trece filas de la matriz suman 83–112 h de ACO: 45–60 h ya hechas —ACO-034, 035, 037, 038 y 047 mergeados, ACO-041 mergeado el 14 de diciembre (#232) y ACO-039 con el BUILD en revisión (#259)— y 38–52 h por hacer: 34–46 de Miguel y 4–6 de Luis (ACO-044). Del 15 al 21 quedan cinco días laborables: 32 h al 80 % para 34–46 h de trabajo, así que el plan no cabe en el tiempo que queda al 80 % y el miércoles 16 se decide qué cae con el orden de recorte; desde el 15 Luis tiene unas 7 h para 4–6 h de ACO propios (ACO-044) y las revisiones de seis ACO. Frente al techo de ≈235 h, que cubre la ventana entera, el conjunto del sprint queda holgado. Siete filas —56–74 h— pasan al Sprint 3: ACO-033, 040, 042, 045, 053, 054 y 055. *(§6, §8)*

**Regla de fila.** Un ACO entra en la matriz cuando tiene estimación, responsable, revisión y dependencias. La ficha puede estar en curso si la decisión que crea el ACO ya lo nombra y le fija el número. Una fila con la estimación en blanco no es una fila.

**Regla de numeración.** Un ACO recibe número cuando entra en la matriz aprobada, no antes; la reserva de un número no crea el ACO.

**La matriz.** Trece filas, una por ACO, con estimación, responsable, revisión y dependencias. Las veinte filas de la v0.5 se recortan a trece por la decisión conjunta #254 (12 de diciembre de 2026): siete pasan al Sprint 3 y ACO-039 se queda en el sprint con el BUILD en revisión (#259), como enmienda del 14 de diciembre. ACO-056 deja de depender de ACO-053, 054 y 055 —lo confirma ADR-032, aprobado el 14 de diciembre: la demo del 21 no depende de la CSP—, y ACO-036 añade ACO-043. *(§6)*

| ACO | Trabajo | Responsable | Soporte / revisión | Estimación | Dependencias |
|---|---|---|---|---|---|
| 034 | Imagen del backend con PyTorch en CPU y modelos precargados (#159) | Miguel | Luis | 6–8 h | ADR-020 |
| 035 | OCR local y Nivel 2: validación reforzada de entidades y documento ilegible | Miguel | Luis | 12–16 h | ADR-023 |
| 036 | Nivel 3: marcado de datos escapados por el paciente | Miguel | Luis | 10–14 h | ADR-027; ACO-035; ACO-043 |
| 037 | Métricas de cobertura de la anonimización | Miguel | Luis | 6–8 h | ACO-035, ACO-026 |
| 038 | Modelo de datos definitivo: UUID y `ETIQUETA_ANONIMIZACION` | Miguel | Luis | 6–8 h | ADR-022 |
| 039 | Auditoría de accesos y operaciones sensibles | Miguel | Luis | 8–10 h | ADR-024; ACO-038 |
| 041 | Prompt injection: C13 de ACO-052 en ejecución real | Luis | Miguel | 6–8 h | ADR-006; ACO-052 |
| 043 | Guardado del documento anonimizado | Miguel | Luis | 8–10 h | #138; ADR-012; ACO-038; ADR-030; ADR-033 (#258) |
| 044 | Cita del documento en la respuesta | Luis | Miguel | 4–6 h | ACO-043 |
| 046 | Interfaz del paciente: portada, textos y estados | Miguel | Luis | 6–8 h | ACO-043, ACO-044; #156; #149 y #146 mergeadas |
| 047 | Fixture `authenticated_user`: una sola definición en `conftest.py` (#110) | Miguel | Luis | 1–2 h | Sin dependencias; no es criterio de demo |
| 056 | Demo ACANPAN: recorrido, textos y ensayo | Miguel | Luis | 6–8 h | ACO-036, ACO-043, ACO-044, ACO-046, ACO-057; #161 |
| 057 | Subida de PDF, JPG y PNG desde la interfaz | Miguel | Luis | 4–6 h | ACO-035; #209 |

**Traspasados al Sprint 3** (desde el 7 de enero de 2027, #254): ACO-033 (12–16 h), 040 (12–16 h), 042 (8–10 h), 045 (4–6 h), 053 (8–10 h), 054 (8–10 h) y 055 (4–6 h); 56–74 h. Nada se tira: ACO-033 es lo primero del S3; 040, 053 y 054 son salvaguardas de documentos reales y vuelven cuando vuelvan los reales; 045 es el multi-documento; 042 es el clasificador de intención. ACO-039 se queda en el S2 con el BUILD en revisión (#259): sus horas ya están consumidas y no cuentan como carga pendiente de Miguel, y su revisión sale de las 7 h/semana de Luis, por delante de la ficha de ACO-044. *(§6)*

**Cadena de la demo.** #249/#258 → 043 → 044 y 036 → 046 → 056. ACO-043 depende de ADR-030 (#249, mergeado el 14 de diciembre) y de ADR-033 (#258, en revisión). Si 043 no está mergeado el miércoles 16, ACO-044 no llega a la demo y se dice ese día. *(§6)*

**Dependencias de ADR.** Ninguna fila del Sprint 2 espera a un ADR salvo ACO-043, que espera a ADR-033 (#258, en revisión); ADR-030 ya está aprobado (#249). Las demás decisiones están aprobadas. La tabla deja qué decisión bloquea cada fila, dentro y fuera del sprint. *(§6)*

| ADR | Lo escribe | Bloquea |
|---|---|---|
| ADR-022 · Modelo de datos definitivo | Miguel | ACO-038, ACO-043 |
| ADR-023 · Motor de OCR y su confianza | Miguel | ACO-035 |
| ADR-024 · Registro de auditoría | Miguel | ACO-039 |
| ADR-025 · Derecho al olvido | Miguel | ACO-040 (S3) |
| ADR-026 · Contratación del VPS | Miguel | ACO-054 (S3) |
| ADR-027 · Nivel 3 | Miguel, con Luis en el criterio clínico | ACO-036 |
| ADR-028 · Clasificador de intención | Luis | ACO-042 (S3) |
| ADR-029 · Rotación y revocación de refresh tokens y duración de la sesión (#234) | Miguel | ACO-053 (S3) |
| ADR-030 · El texto anonimizado se guarda en PostgreSQL (#249, mergeado el 14-D) | Miguel | ACO-043, ACO-036 |
| ADR-031 · Lista negra de contraseñas en Keycloak (#247, en revisión) | Miguel | ACO-053 (S3) |
| ADR-032 · Política de CSP del frontend (#252, aprobado el 14 de diciembre) | Miguel | ACO-054 (S3) |
| ADR-033 · Ciclo de vida del documento anonimizado (#258, en revisión) | Miguel | ACO-043 |

**Si el cuadre se rompe.** Se aplica #144 (punto B) y el criterio de recorte, empezando por lo que más dependencias externas tenga. Con el corte de #254 ya hecho y ACO-041 mergeado, lo primero que cae es lo que fija la cadena de la demo: ACO-044 si 043 no llega el miércoles 16, y después lo que más dependencias externas tenga. ACO-036, Nivel 3 (10–14 h), es lo último que se toca porque es el centro de la demo. *(§6)*

**Cómo se decide esta matriz.** El Plan de Trabajo §8 pide acuerdo de los dos para añadir, quitar o mover un ACO o una ficha entre sprints, para reasignar y para superar la disponibilidad acordada. Repartir los bloques que el Plan ya asigna al Sprint 2 no es ninguno de los tres: es la planificación del sprint, y la hace su responsable. Sacar una fila, moverla de sprint o pasar de la disponibilidad acordada sí requiere acuerdo; el corte de esta versión lo fue (#254).

**Fuera del Sprint 2.**

- La caché de prompts del gateway (#172): cambia el contrato interno de ACO-027 y la construcción del mensaje de ACO-030 §8.4, así que se ejecuta como ACO con ficha ampliada y se decide en la planificación del Sprint 3. No es criterio de la demo.
- La cuarta ficha de #139, contradicciones entre documentos: fuera por decisión del responsable del sprint el 18 de noviembre. Su parte difícil es criterio clínico y lo tiene que responder ACANPAN (#183).
- El diseño preparatorio del RAG: la Arquitectura lo sitúa en el Sprint 2, pero esta matriz no lo incluye y deja libres ACO-048, ACO-049 y ACO-050. Si entra, es una fila de 4–6 h; la v0.6 se cierra sin él y la discrepancia con la Arquitectura queda abierta para la planificación del Sprint 3.
- La conversación sin documento (#170): Sprint 3, y no antes de que existan el clasificador y los topes.
- La coherencia de identidades entre documentos y las etiquetas nombradas por el paciente: aplazadas por ADR-012; exigirían un ADR nuevo.

**Colchón y recorte** *(§8)*: si el colchón se consume a mitad de sprint, se aplica la regla de recorte de #144 (punto B); las fechas de la demo y de ACANPAN no se mueven.

**Planificación y seguimiento** *(§9)*. Revisión de mitad de sprint: 15 minutos, una vez, el viernes 4 de diciembre de 2026, anotada como comentario en la Issue de seguimiento (#168); el semáforo es por ACO. La revisión del 8 de diciembre y el corte del 9 quedaron en #168, y la decisión conjunta, en #254 (12 de diciembre). El registro de seguimientos vive en `docs/seguimientos/`, con un fichero por PR y una fila por hallazgo o advertencia; la tabla completa la imprime `scripts/seguimientos.py`. El ciclo de la fila y la fila nacida en otro repositorio los fija el Plan de Trabajo §4 (R-59), y el registro no sustituye a la revisión de mitad de sprint. El plan semanal sigue la ruta crítica #249/#258 → 043 → 044 y 036 → 046 → 056, con ACO-057 en paralelo y ACO-039 en revisión (#259). Cierre del sprint: 23 de diciembre de 2026; el Sprint 3 empieza el 7 de enero de 2027.

**Demo del 21 de diciembre** *(§13)*. La decisión conjunta #254 cambia el alcance de la demo del 21: es interna, en local y con documentos sintéticos, y el plan B queda descartado. No se decide si habrá una demo con ACANPAN: no hay fecha, formato ni decisión (#92). El Plan de Proyecto §4 sigue describiendo la Demo ACANPAN 1 con documentos reales y plan B; esta pieza no modifica el Plan de Proyecto y la discrepancia queda abierta. El recorrido y el guion se fijan en #161.

## Cuestiones abiertas

| Cuestión | Fuente |
|---|---|
| Lista concreta de reconocedores, filtros de falsos positivos y términos permitidos de ACO-022 y ACO-023: la fijan sus fichas al ampliarse. | ADR-013 (Fuera de esta decisión); ACO-022; ACO-023 |
| Encaje del gateway y modelo de Claude: cuestiones abiertas de la Arquitectura §16 nº 12–13, pendientes de ADR. | Arquitectura §16 nº 12–13 |
| Valores concretos de `MOTIVO_SOLICITUD` y `MOTIVO_RESOLUCION`: los fija la ficha de UC-23/UC-24; hasta entonces no se construye el selector. | ADR-021; Wireframes 8, 9 y 10 |
| Demo con ACANPAN: si habrá, cuándo y en qué formato. La demo del 21 de diciembre es interna y con sintéticos (#254); el hito del Plan de Proyecto sigue escrito con documentos reales. | Documento Operativo Sprint 2 §12, §13; #92, #254 |
| ADR-033, ciclo de vida del documento anonimizado: en revisión (#258); bloquea ACO-043. | Documento Operativo Sprint 2 §6, §12; #258 |
| Diseño preparatorio del RAG: la Arquitectura lo sitúa en el Sprint 2, pero la matriz no lo incluye y deja libres ACO-048 a ACO-050. Si entra, es una fila de 4–6 h; la v0.6 se cierra sin él y la discrepancia queda abierta para la planificación del Sprint 3. | Documento Operativo Sprint 2 §6; Arquitectura §14 |
