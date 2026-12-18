# INFORME DE GENERACIÓN DEL ARNÉS

Primera generación (modo A) según la Estrategia de Actualización Documental §4 y el Anexo B. Fuentes, versiones y commit: `MANIFIESTO.md`.

## 1. Resumen

| Paso (Anexo B) | Resultado |
|---|---|
| 1. Condiciones previas (§4.3) | Se cumplen las tres (ver MANIFIESTO §3) |
| 2. Generación de las piezas (§4.5, §4.1, §4.6) | 01–09 en `docs/arnes/` y `AGENTS.md` en la raíz. **Ninguna pieza detenida** |
| 3. Manifiesto (§4.2) | `docs/arnes/MANIFIESTO.md` |
| 4. Auditoría (§4.4) | Dos rondas. Cerrada: los cambios de la segunda ronda se aplicaron y lo que queda abierto pasa a pendientes (§4) |
| 5. Criterios de aceptación (§4.9) | Se cumplen (§6) |
| Calibración (ejecución de un ACO con el arnés) | ACO-021 repetido en un worktree desechable. Dos hallazgos sobre el arnés, que pasan a pendientes (§8) |

No se ha modificado ninguna fuente. Los SHA-256 de `~/projects/acompas-fuentes` coinciden antes y después, y en git solo cambian `AGENTS.md` (sustituido) y `docs/arnes/` (nuevo). El resultado se sube en la rama `docs/arnes-primera-generacion` para su revisión en PR.

## 2. Decisiones del usuario tomadas en el PLAN

| Tema | Decisión |
|---|---|
| Las tablas de entidades del Modelo E/R en .md perdieron las columnas Tipo, Restricción y Descripción | Se leen del .docx de la misma versión (constan en el MANIFIESTO). Resuelto en la fuente por `acompas-fuentes#4` (PD-04): el `.md` de la instantánea `f7eff22` conserva las cuatro columnas |
| Los Wireframes muestran nombres de fichero originales, frente a ADR-012 | Prevalece la fuente normativa (Estrategia §9 y §4.6). 04 se genera y la discrepancia pasa a pendientes |
| Documento retenido: UC-06, el wireframe 4 y el ADR pendiente no coinciden | Cuestión abierta, no contradicción. Las piezas solo fijan «se retiene y no se carga» |

Con el mismo criterio de prevalencia se trató la discrepancia de los estados de ENTRADA_GLOSARIO (Modelo E/R frente a Arquitectura).

## 3. Auditoría

### Ronda 1

Se revisaron las contradicciones, los huecos, las referencias obsoletas y los desajustes entre reglas y tests. Comprobaciones automáticas: versiones fuera del manifiesto, citas fuera de las fuentes de cada pieza (§4.5), secciones obligatorias y trazabilidad entre R y T en los dos sentidos.

Cambios necesarios aplicados:

1. Algunas piezas citaban en el cuerpo fuentes que la §4.5 no les asigna: 01 citaba ADR; 03 y 05 citaban el Documento Operativo; 04 citaba ADR, el Plan de Trabajo y fichas. Se sustituyeron por la cita a la fuente propia de la pieza o por una remisión a la pieza correspondiente. Se fijó la convención de que las cuestiones abiertas sí pueden citar la fuente donde constan como abiertas (MANIFIESTO §4).
2. Los criterios de la demo, cuya fuente es el Plan de Trabajo, no son fuente de 09. Pasan a 08-PLAN como D-01…D-07, y 09 los verifica por remisión.
3. Las cabeceras de fuentes de 01, 02, 03, 04, 05, 07, 08 y 09 se alinearon con las secciones citadas realmente y con el manifiesto.
4. En 04, la asignación de partes de pantalla al Sprint 1 se marcó como inferencia.

Trazabilidad tras la ronda: las 43 reglas (R-01…R-43) tienen al menos una verificación, las 32 verificaciones (T-01…T-32) cubren una regla o un criterio de la demo, y D-01…D-07 tienen verificación. No hay versiones fuera del manifiesto.

### Ronda 2

Se repitieron las comprobaciones. Solo hizo falta un cambio: en 04, una remisión desactualizada tras mover los criterios de la demo («criterios de la demo, en 09-TESTS» pasa a «en 08-PLAN, y su verificación, en 09-TESTS»). Aplicado. **La auditoría queda cerrada**: lo restante no requiere cambiar el arnés, sino las fuentes, y pasa a la lista de pendientes.

## 4. Lista de pendientes documentales

Las Issues **no se han creado**; se crearán cuando se apruebe la PR del arnés. Se proponen con la etiqueta «pendiente documental» (regla 4 de la Estrategia), indicando el documento afectado y la revisión planificada en que se resuelven. Ninguna bloquea el arnés.

| Nº | Documento afectado | Descripción | Tipo | Revisión propuesta |
|---|---|---|---|---|
| PD-01 | Wireframes MVP | Las pantallas 2, 4 y 5 muestran nombres de fichero originales («analitica_junio.pdf», «informe_patologia.pdf»…), frente a ADR-012 (nombre genérico). Falta además el aviso de documento duplicado. | Discrepancia con un ADR (prevalece ADR-012) | Pasada B, paso 5 (amplía el paso previsto para el aviso de duplicado) |
| PD-02 | Modelo E/R | Los estados de ENTRADA_GLOSARIO (`pendiente_de_validacion`, `consolidada`) no coinciden con la Arquitectura §6 y §9 (pendiente, validada). | Discrepancia con la Arquitectura (prevalece la Arquitectura) | Pasada B, paso 6 |
| PD-03 | Modelo E/R | La nota de ETIQUETA_ANONIMIZACION mantiene «posicion_fin… (decisión confirmada)», mientras que las descripciones de los campos y el control de cambios la dan como cuestión abierta. | Incoherencia interna | Pasada B, paso 6 |
| PD-04 | Modelo E/R (exportación a .md) | La conversión a Markdown pierde las columnas Tipo, Restricción y Descripción. En la próxima regeneración del arnés las tablas tendrían que volver a leerse del .docx. | ADVERTENCIA de proceso | Antes de la siguiente regeneración |
| PD-05 | Plan de Trabajo (ADR pendiente) → Casos de Uso, Wireframes y Modelo E/R | Tratamiento del documento retenido: UC-06 («para que lo revise el paciente»), el wireframe 4 («en vez de mostrarse») y el Modelo E/R («revisión posterior», `retenido_baja_confianza`) adelantan aspectos de una decisión que el Plan de Trabajo §9 tiene pendiente de ADR (ACO-023). Además, revisar un documento retenido parece chocar con que el original no se persiste (ADR-005): es una **inferencia** que debe valorar el ADR. | Decisión pendiente | ADR del Sprint 1 (ACO-023); después, alinear los documentos derivados |
| PD-06 | Modelo E/R o Wireframes | El wireframe 8 pide un «Motivo (opcional)» que no existe en SOLICITUD_DESBLOQUEO_CREDITO. | Hueco | Pasada B (paso 5 o 6), por decisión de producto |
| PD-07 | Fichas ACO-020, 024 y 032 / Documento Operativo | No está definido qué formato acepta la interfaz mínima del Sprint 1: el wireframe 3 admite PDF, JPG y PNG, pero el pipeline del Sprint 1 trabaja sobre texto. | Hueco que afecta al Sprint 1 | Ficha de ACO-024 o de ACO-032, al ampliarse |
| PD-08 | Documento Operativo Sprint 1 | La matriz hace depender ACO-014 de «007», que no tiene ficha en docs/aco/. | Hueco | Cierre del Sprint 1 o siguiente revisión |
| PD-09 | Plan de Trabajo | El procedimiento para pasar de ficha de alcance a ficha ejecutable (puntos a confirmar y aclaraciones del responsable, confirmados en la revisión de la PR) solo existe en `docs/aco/PLANTILLA.md`, que no es fuente. | Hueco de gobernanza | Siguiente revisión del Plan de Trabajo |
| PD-10 | Plan de Trabajo | El AGENTS.md anterior tenía reglas que **no tienen fuente** en el Plan de Trabajo y, por tanto, no pasan al arnés: las categorías HALLAZGO y ADVERTENCIA, las decisiones técnicas delegadas por la ficha, la separación entre decisión delegada y hallazgos, la regla de prioridad ante situaciones ambiguas y el registro del baseline de git durante PLAN (integridad del repositorio). Si el equipo quiere conservarlas, deben incorporarse al Plan de Trabajo §4 y regenerar AGENTS.md. | Cambio de gobernanza a decidir | Siguiente revisión del Plan de Trabajo |
| PD-11 | Repositorio / Plan de Trabajo | El Plan de Trabajo §4 y AGENTS.md remiten a la «Guía rápida de revisión de PR», que no está en el repositorio. | Referencia sin destino | Siguiente revisión del Plan de Trabajo |
| PD-12 | Plan de Proyecto | El riesgo «Concentración de carga en una persona» atribuye al Plan de Trabajo la mitigación (recortar ACO-052 y aplazar parte de ACO-026), pero esa mitigación está en el Documento Operativo §9. | Referencia obsoleta | Pasada B, paso 3 |
| PD-13 | Modelo E/R | FRAGMENTO_RAG.embedding fija VECTOR(768), cuando el modelo de embeddings y la dimensionalidad siguen pendientes (ADR-007, Plan de Trabajo §9). | Detalle adelantado a una decisión abierta | Pasada B, paso 6 (marcarlo como provisional) |
| PD-14 | Plan de Trabajo §8 → AGENTS.md | En la calibración, el agente declaró BLOQUEO por el modelo de spaCy que necesita MEDDOCAN, aunque la ficha de ACO-021 incluye «las dependencias necesarias para utilizar Presidio Analyzer y el motor NLP requerido». La regla de que una dependencia nueva es BLOQUEO no distingue las que autoriza la propia ficha. | Sobrebloqueo (hallazgo de calibración) | Siguiente revisión del Plan de Trabajo; después, regenerar AGENTS.md |
| PD-15 | Ficha de ACO-021 o ADR del entorno de desarrollo | La decisión de usar PyTorch estándar y aplazar la variante solo CPU (tomada en la #5) no consta en ninguna fuente del arnés; en la calibración hubo que darla de palabra. Está relacionada con el tamaño de la imagen del backend (9,66 GB). | Decisión sin fuente (hallazgo de calibración) | ADR del entorno de desarrollo (Plan de Trabajo §9) o ampliación de la ficha de ACO-022 |

Ya previstos en la pasada B, y sin Issue nueva: integrar en la Arquitectura §16 los ADR pendientes del Sprint 1 del Plan de Trabajo §9, y retirar la referencia a la «Propuesta de Plan de Trabajo» (paso 1); el Documento Operativo duplica la Definition of Done del Plan de Trabajo, con criterios adicionales no contradictorios (paso 4; 08-PLAN recoge la unión de ambas).

## 5. Hallazgos que no requieren cambios

- **Lista blanca y email:** ADR-001 y la Arquitectura §11 dicen que ACOMPAS nunca almacena el email del paciente, pero EMAIL_AUTORIZADO guarda emails autorizados antes del registro. ADR-009 lo decide de forma explícita (sin referencia al UUID), así que no es contradicción. El arnés lo recoge así en 02, 03 y 07. Convendría aclarar la redacción de la Arquitectura en su siguiente revisión.
- **Nivel 3, ¿confirmación u opción?:** UC-20 dice, en las relaciones, que «el paciente confirma el resultado», y la Arquitectura y el wireframe 4 lo presentan como opcional. Es compatible («No he encontrado nada más» funciona como confirmación opcional), y es posterior al Sprint 1.
- **Fichas con datos de la matriz:** ACO-021 §6 repite su dependencia, que coincide con la matriz. Es una duplicación tolerada (regla 5).

## 6. Criterios de aceptación (§4.9)

| Criterio | Comprobación | Resultado |
|---|---|---|
| Las piezas 01–09 y AGENTS.md tienen un objetivo y un alcance inequívocos | Cada pieza abre con «Objetivo y alcance» y «Qué no contiene» (comprobado automáticamente) | Cumple |
| Cada pieza identifica sus fuentes normativas y derivadas, y el manifiesto registra sus versiones exactas | Sección «Fuentes» en cada pieza; MANIFIESTO §2 y §4 | Cumple |
| No se incorporan documentos antiguos ni decisiones nuevas | Solo las fuentes congeladas; ninguna versión fuera del manifiesto; las inferencias están marcadas (04 §2, 06 §2 y las cuestiones abiertas de 06); las reglas del AGENTS.md anterior sin fuente se retiraron (PD-10) | Cumple |
| Las cuestiones abiertas no se convierten en requisitos | Umbral, documento retenido, gateway, secretos, formato de entrada, D9 y demás están en «Cuestiones abiertas» y en MANIFIESTO §5; los tests no fijan valores (09) | Cumple |
| Los ACO pueden ejecutarse sin reconstruir decisiones del proyecto | 08 da orden, matriz, alcance y estado por ACO; 03 y 09 dan reglas y verificaciones; AGENTS.md da el comportamiento. Lo que falta está identificado como cuestión abierta, y AGENTS.md lo convierte en BLOQUEO cuando impide ejecutar | Cumple, con las cuestiones abiertas de MANIFIESTO §5 |

## 7. Verificación de integridad

Estado del repositorio al terminar la generación, antes del commit de esta PR.

- Antes y después: rama `docs/arnes-primera-generacion`, HEAD = `2cc2f5ac92413f88b5275e8b7964a8845a12b6d6`, sin cambios staged.
- `git status --porcelain` final: `M AGENTS.md` y `?? docs/arnes/`. Sin cambios en `docs/adr/`, `docs/aco/` ni en el código.
- `~/projects/acompas-fuentes`: los SHA-256 de todos los ficheros coinciden antes y después de la generación.

## 8. Calibración con ACO-021

Antes de la revisión en PR, el arnés se probó ejecutando con él un ACO ya implementado, para comparar el resultado con lo fusionado. Los fallos del arnés se corrigen en sus fuentes y regenerando, no editando las piezas.

### 8.1 Planteamiento

- **ACO:** ACO-021 (Presidio + MEDDOCAN), implementado en `main` por la PR #5.
- **Entorno:** worktree desechable `~/projects/calib-aco021`, rama local `calib/aco-021` desde el commit anterior a la #5 (`a15bc9f^1`), con el arnés nuevo (sin este informe), la ficha actual de ACO-021 y los ADR vigentes.
- **Bloqueos del agente:** declaró BLOQUEO por el mapeo de MEDDOCAN, el modelo de spaCy, PyTorch y la CI. Se respondieron con las decisiones que tomó la #5 (PyTorch estándar, sin tocar el Dockerfile ni la CI).
- **Resultado:** implementación commiteada en `calib/aco-021`; 14 tests pasan en Docker.

### 8.2 Hallazgos sobre el arnés

| Nº | Hallazgo | Tratamiento |
|---|---|---|
| H-01 | Sobrebloqueo por el modelo de spaCy: la ficha ya autoriza las dependencias del motor NLP. | PD-14 |
| H-02 | La decisión sobre PyTorch (estándar, aplazar la variante solo CPU) no tiene fuente en el arnés. | PD-15 |

El resto de bloqueos (mapeo de MEDDOCAN, CI) eran legítimos: son decisiones que la ficha no fija.

### 8.3 Comparación con la PR #5

| Aspecto | PR #5 (en `main`) | Calibración |
|---|---|---|
| Mapeo MEDDOCAN → Presidio | Paciente, sanitarios y familiares a `PERSON` | El mismo |
| `DEFAULT_ENTITIES` | Fija qué se anonimiza e incluye `ES_DNI`, sin reconocedor que lo emita | Eliminado |
| `MIN_SCORE_THRESHOLD` | Definido (0,35) y sin usar | Eliminado |
| Reconocedores registrados | Los predefinidos de Presidio, además de MEDDOCAN | Solo MEDDOCAN |
| Modelo de spaCy | No fijado en dependencias | `es_core_news_sm` fijado en `pyproject.toml` |
| `aggregation_strategy` / `alignment_mode` | `simple` / `expand` | No fijados (valores por defecto) |

La calibración se ajusta mejor al alcance de la ficha (sin política ni umbral, que son de ACO-023). Sobre el código de la #5 se observa además:

- Al agrupar a todas las personas en `PERSON` se pierden las etiquetas por rol ([PACIENTE], [MÉDICO_n]) que usan la Arquitectura §4 y ADR-012.
- Con los reconocedores predefinidos de Presidio registrados, los tests de la #5 podrían pasar gracias a ellos y no a MEDDOCAN.

**Decisión:** el código de la #5 no se corrige con una PR aparte; lo corrige ACO-022. La política de anonimización, el umbral y las etiquetas por rol se proponen en un ADR propio (ADR-013).

### 8.4 Hallazgos de producto (para ACO-022 y ACO-023)

- Un DNI se detectó como persona (puntuación 0,80): hace falta un reconocedor de DNI con letra de control.
- El número de historia clínica no se detectó: hace falta un reconocedor por contexto.
- Algunos fragmentos salen mal delimitados (entidades cortadas o ampliadas).
- La imagen Docker del backend ocupa 9,66 GB (relacionado con PD-15).
- No se comprobó la ejecución en la CI.

### 8.5 Siguiente paso

Calibración con ACO-022, una vez aprobado ADR-013 y ampliada su ficha.


## Regeneración (modo B)

Regeneración según la Estrategia de Actualización Documental §4.10 y el Anexo B, modo B, con las reglas del modo A. Fecha: 2026-10-11. Rama: `docs/arnes-regeneracion-adr013`. Fuentes, versiones y commit: `MANIFIESTO.md`.

### B.1 Fuentes cambiadas y piezas regeneradas

| Fuente | Cambio (control de cambios o diff) | Secciones con cambio de contenido |
|---|---|---|
| Plan de Trabajo v0.9 → v0.10 | Ficha de alcance y ficha ejecutable; decisiones delegadas y dependencias nombradas; HALLAZGO y ADVERTENCIA; ADR-013 en el registro; criterios de la demo con los dos umbrales, el documento ilegible y las categorías garantizadas | §4, §9, §11, §13 |
| Arquitectura del Sistema v0.7 → v0.8 | Qué se anonimiza; umbral de hallazgo y umbral de documento; documento retenido e ilegible; etiquetas por rol y genérica de persona; nombre del fichero original; cuestiones 7 a 10 | §4, §11, §14, §16 |
| `docs/adr/` (`2cc2f5a` → `22004f1`) | ADR-013, nuevo y aprobado | — |

Las demás fuentes conservan la versión y el SHA-256 del manifiesto anterior. `docs/aco/` no cambia entre los dos commits.

| Pieza | Regenerada | Motivo (cruce con el MANIFIESTO §4) | Cambios principales |
|---|---|---|---|
| 01-PRODUCTO | No | Sus fuentes no cambian; la Arquitectura §16 nº 1 y nº 6 tampoco | — |
| 02-DOMINIO | Sí | Arquitectura §4; ADR-013 | Etiquetas por rol y genérica; categorías; los dos umbrales; confianza del documento; documento retenido e ilegible; dos discrepancias resueltas por prevalencia (§5) |
| 03-REGLAS | Sí | Arquitectura §4, §11, §14, §16; Plan de Trabajo §4, §9; ADR-013 | R-04, R-13, R-15, R-17 y R-38 actualizadas; nuevas R-44 a R-50 (ADR-013), R-51 (ficha de alcance y ficha ejecutable) y R-52 (decisiones y dependencias delegadas) |
| 04-INTERFAZ | Sí | Arquitectura §4, §11, §14 | Flujo del Sprint 1 con los dos umbrales, el retenido y el ilegible; etiquetas, umbrales y documento retenido por prevalencia frente a UC-05, UC-06 y el wireframe 4 |
| 05-DISEÑO | Sí | Arquitectura §4, §11, §14; ADR-013 | Pipeline del módulo de anonimización; pista B; cuestiones 8 a 10 |
| 06-SEMILLA | Sí | Arquitectura §11; ADR-013 | Valores iniciales configurables de los umbrales; sin nombres de ficheros originales; catálogo de etiquetas |
| 07-INTERCAMBIO | Sí | Arquitectura §4, §11; ADR-013 | Analizador, política y umbrales, etiquetas y DOCUMENTO del documento retenido |
| 08-PLAN | Sí | Plan de Trabajo §4, §9, §11 | D-03 y D-06; ficha de alcance y ficha ejecutable; remisión a 03 para ADR-013 |
| 09-TESTS | Sí | Arquitectura §4, §11; ADR-013; D-03 y D-06 | T-04, T-10, T-28, T-29, T-31 y T-32 actualizadas; nuevas T-33 a T-37; los tests leen los umbrales de la configuración |
| AGENTS.md | Sí | Plan de Trabajo §4, §9 | Ficha ejecutable y BUILD (§3); decisiones delegadas y dependencias nombradas (§5); BLOQUEO, FUERA DE ALCANCE, HALLAZGO y ADVERTENCIA en la PR, y solo BLOQUEO detiene (§6) |

Los identificadores R y T del modo A se conservan, y los nuevos continúan la numeración. 04 y 08 no tienen ADR entre sus fuentes (§4.5): lo que procede de ADR-013 se remite a 03 y 09, salvo en las cuestiones abiertas y en el texto de D-03 y D-06, que reproduce el Plan de Trabajo §11. Las etiquetas de persona siguen la Arquitectura §4: `[PACIENTE]`, `[SANITARIO_n]`, `[FAMILIAR_n]` y `[PERSONA_n]`. `[MÉDICO_n]` solo aparece al citar las discrepancias.

Cuestiones abiertas (MANIFIESTO §5):

- **Salen:** «Valor del umbral de confianza» y «Tratamiento del documento retenido» (los resuelve ADR-013), y «Paso de ficha de alcance a ficha ejecutable» (lo resuelve el Plan de Trabajo v0.10).
- **Entran:**
  - las cuestiones 7 a 10 de la Arquitectura §16;
  - el «Fuera de esta decisión» de ADR-013: el texto de los avisos y el nombre de la etiqueta genérica con el catálogo; los demás puntos coinciden con las cuestiones 7 a 10 o con la fila de reconocedores;
  - dos huecos detectados al derivar 09 (PD-21 y PD-22).
- **Se reformula:** «Identificadores del Sprint 1 y filtros sin enumerar» pasa a ser «Lista concreta de reconocedores, filtros y términos permitidos», porque ADR-013 enumera los reconocedores mínimos de ACO-022 y deja la lista concreta a las fichas.

### B.2 Auditoría (solo piezas regeneradas)

**Ronda 1.** Se comprobaron:

- que no hay versiones fuera del manifiesto;
- que `[MÉDICO_n]` no aparece fuera de las discrepancias;
- que no se cita «T-31 del arnés»;
- que no quedan las cuestiones abiertas que salen;
- que 04 y 08 no citan ADR en el cuerpo;
- la trazabilidad entre R y T en los dos sentidos;
- que no queda redacción de umbral único.

Cambios necesarios aplicados:

1. T-28 y T-29 no cubrían R-51 ni R-52. Se añadieron, y se precisó su comprobación (primer commit con la ficha ampliada; decisiones delegadas dentro de sus límites y anotadas en la PR).
2. R-02 indicaba solo T-02, aunque T-01 la cubre y la trazabilidad inversa ya lo recogía. Venía del modo A. Se corrigió a «T-01, T-02».

**Ronda 2.** Se repitieron las comprobaciones y se revisaron a mano los cambios de 02, 04, 05 y 08. No hizo falta ningún cambio. **La auditoría queda cerrada**:

- 52 reglas (R-01…R-52) y 37 verificaciones (T-01…T-37), todas trazadas en los dos sentidos;
- D-01…D-07 con verificación;
- ninguna pieza detenida.

Criterios de aceptación (§4.9): se cumplen como en el modo A (§6). Las piezas regeneradas mantienen «Objetivo y alcance», «Qué no contiene», «Fuentes» y «Cuestiones abiertas». No incorporan contenido de ramas sin fusionar (la ficha de ACO-022 de la PR #47 no se ha leído como fuente) y no convierten cuestiones abiertas en reglas: los valores 0,35 y 0,85 los fija ADR-013 como valores iniciales configurables, y los tests no los fijan.

### B.3 Pendientes del modo A que cierran las fuentes

| Nº | Situación |
|---|---|
| PD-05 | La decisión la toma ADR-013. Queda alinear los documentos derivados: PD-16, PD-17 y PD-18 |
| PD-09 | Cerrado por el Plan de Trabajo v0.10 §4 (ficha de alcance y ficha ejecutable). Recogido en AGENTS.md §3, 03 R-51 y 08 §5 |
| PD-10 | Cerrado por el Plan de Trabajo v0.10 §4: HALLAZGO, ADVERTENCIA y decisiones delegadas, recogidos en AGENTS.md §5 y §6. La regla de prioridad ante situaciones ambiguas y el registro del baseline de git siguen sin fuente y no pasan a AGENTS.md |
| PD-14 | Cerrado por el Plan de Trabajo v0.10 §4 (dependencias nombradas por la ficha). Recogido en AGENTS.md §5 y 03 R-52. Ver PD-20 |

PD-04 se aplicó: las tablas de entidades del Modelo E/R se volvieron a leer del .docx v0.9, cuyo SHA-256 no cambia.

### B.4 Pendientes nuevos

Se proponen con la etiqueta «pendiente documental», igual que en §4. Las Issues no se han creado. Ninguno bloquea el arnés.

| Nº | Documento afectado | Descripción | Tipo | Revisión propuesta |
|---|---|---|---|---|
| PD-16 | Modelo E/R | TIPO_ETIQUETA usa `[MÉDICO]` como ejemplo, y ETIQUETA_ANONIMIZACION usa `[MÉDICO_1]` en `numero` y `'MEDICO'` en `tipo_entidad`, frente a las etiquetas de la Arquitectura §4 (`[SANITARIO_n]`, `[FAMILIAR_n]`, `[PERSONA_n]`). DOCUMENTO dice que el documento retenido se guarda «para revisión posterior», con el estado `retenido_baja_confianza`, frente a ADR-013 (no se guarda; solo queda un registro de auditoría). | Discrepancia con un ADR y con la Arquitectura (prevalecen las fuentes normativas; 02-DOMINIO §5) | Pasada B, paso 6 |
| PD-17 | Casos de Uso | UC-05 usa `[MÉDICO_1]`. UC-06 habla de un único umbral de confianza y de que el documento retenido «se retiene para que lo revise el paciente», frente a ADR-013. No recoge el documento ilegible. | Discrepancia con un ADR y con la Arquitectura | Pasada B |
| PD-18 | Wireframes, pantalla 4 | Muestra `[MÉDICO_1]` y `MÉDICO_2`, y un único «umbral mínimo: 0.85». No tiene el aviso de documento retenido ni el de documento ilegible. **Precisión:** el wireframe 4 no dice literalmente «revisión posterior» («se habría retenido… en vez de mostrarse aquí»), así que lo que choca con ADR-013 son las etiquetas, el umbral único y la falta de los avisos. | Discrepancia con un ADR y con la Arquitectura | Pasada B, paso 5 |
| PD-19 | ADR-013 | Las Consecuencias citan «T-31 del arnés», y la Estrategia §4.1 prohíbe que un ADR cite archivos del arnés. No es una contradicción de contenido, y las piezas no lo citan. Un ADR aprobado no se edita, así que la referencia solo puede retirarse cuando se sustituya ADR-013. Mientras tanto, el arnés conserva el identificador T-31 para la comprobación de fugas. | Referencia prohibida | Cuando se sustituya ADR-013 |
| PD-20 | Plan de Trabajo §8 | §8 exige una decisión conjunta para «nuevas dependencias», sin mencionar la excepción de §4 (una dependencia que nombra la ficha ejecutable queda autorizada por su revisión). AGENTS.md y 03 (R-38, R-52) recogen las dos reglas con su sección, y la excepción la declara la propia §4 («el agente no se bloquea»). Conviene que §8 remita a §4. | Incoherencia de redacción | Siguiente revisión del Plan de Trabajo |
| PD-21 | Ficha de ACO-051 o de ACO-026 | T-31 comprueba solo las categorías garantizadas, pero el manifiesto de ACO-051 no las distingue: `DATE_TIME` incluye la fecha de nacimiento y las demás fechas, y `TERRITORIO` incluye la localidad y la provincia, que ADR-013 no menciona. Falta definir cómo se identifican las entidades que comprueba T-31. | Hueco (cuestión abierta en 09) | Ficha de ACO-026 al ampliarse (ADR-013 la cita entre las afectadas) o revisión de ACO-051 |
| PD-22 | Ficha de ACO-023 / Plan de Trabajo | ADR-013 exige un registro de auditoría del documento retenido (fecha, tipo de documento, motivo). El modelo del registro de auditoría está abierto (Arquitectura §16 nº 4) y la auditoría completa queda fuera del Sprint 1, así que no está definido qué registro debe quedar en el Sprint 1. | Hueco (cuestión abierta en 09) | Ficha de ACO-023 al ampliarse |
| PD-23 | Plan de Trabajo §4 → AGENTS.md | De lo que pedía PD-10 quedan sin fuente, y por tanto fuera de AGENTS.md, la regla de prioridad ante ambigüedades y el registro del baseline de git. Si se quieren en AGENTS.md, hay que llevarlos antes al Plan de Trabajo §4. | Cambio de gobernanza a decidir | Plan de Trabajo v0.11, junto con PD-20 |

### B.5 Hallazgos que no requieren cambios

- **Etiquetas en ADR-013 y en la Arquitectura.** Las Consecuencias de ADR-013 dicen que la Arquitectura y los wireframes «mantienen» `[MÉDICO_1]`, pero la Arquitectura v0.8 usa `[SANITARIO_1]`. ADR-013 deja fuera de la decisión el nombre exacto de las etiquetas, así que no hay contradicción. El arnés sigue la Arquitectura §4, como indica el encargo.
- **Umbral único en la Arquitectura §4 (último párrafo) y §15.** Siguen hablando de un «umbral conservador» o «umbral de confianza». Es compatible con el umbral de documento. Conviene ajustar la redacción en la siguiente revisión.
- **Fichas de alcance de ACO-022, 023 y 026, y título de ACO-023 en la matriz** («Umbral de confianza»). Están en singular, pero ADR-013 prevé actualizar esas fichas al ampliarlas. No contradicen la política: la remisión de 08 §5 a 03 lo cubre.
- **`ADR-013.md` suelto en `~/projects/acompas-fuentes/`.** Difiere del fichero de `docs/adr/` en una consecuencia: el acierto de rol se mide «sobre el mismo corpus» frente a «con casos sintéticos definidos en la ficha de ACO-022». La fuente es la del repositorio (MANIFIESTO §2).

### B.6 Verificación de integridad

- Rama `docs/arnes-regeneracion-adr013`, HEAD = `22004f1cebee17787826e2cbec8107e6a320e99e` antes del commit, sin cambios previos.
- Solo cambian `AGENTS.md`, `docs/arnes/02` a `09`, `MANIFIESTO.md` y este informe. `01-PRODUCTO.md`, `docs/adr/`, `docs/aco/` y el código no cambian.
- `~/projects/acompas-fuentes`: los SHA-256 coinciden antes y después de la regeneración.

## Regeneración (modo B) — ADR-014 y calendario del Sprint 1 (2026-11-02)

Regeneración según la Estrategia v0.8 §4.10 y el Anexo B, modo B, con las reglas del modo A. Fecha: 2026-11-02. Rama: `docs/arnes-adr014-adr015-calendario`. Fuentes, versiones y commit: `MANIFIESTO.md`.

Motivo: el hito del Sprint 1 pasa al 9 de noviembre de 2026 (Plan de Proyecto v0.21, Plan de Trabajo v0.11, Documento Operativo v0.5 y Estrategia v0.8), la cuestión 7 de la Arquitectura §16 queda cerrada por ADR-014 y la gestión de la API key, decidida por ADR-015. Se aprovecha para alinear el estado de las fichas en 08-PLAN §5 con el commit del manifiesto.

### C.1 Fuentes e instantáneas

| Fuente | Cambio (control de cambios o diff) | Secciones con cambio de contenido |
|---|---|---|
| Plan de Trabajo v0.10 → v0.11 | ADR-014 en el registro; el hito del Sprint 1 pasa al 9 de noviembre y las secciones 8, 11 y 14 dejan de fijar la fecha | §8, §9, §11, §14 |
| Arquitectura del Sistema v0.8 → v0.9 | Se retira la cuestión 7, resuelta por ADR-014, sin renumerar las demás | §16 |
| Plan de Proyecto v0.20 → v0.21 | Hito del Sprint 1 el 9 de noviembre; celda S1 «sep–nov 26»; Figura 1 regenerada | §4, §7, Figura 1 |
| Documento Operativo Sprint 1 v0.4 → v0.5 | Sprint ampliado a 8 semanas; §9 con S7 y S8 y el reparto real; checkpoint el 3 de noviembre y ensayo general el 6 | §5, §9, §14 |
| Estrategia v0.7 → v0.8 | La Pasada B se dispara tras el hito del Sprint 1, no tras una fecha | §6, §10 |
| `docs/adr/` (`22004f1` → `a1df03b`) | ADR-014 y ADR-015, nuevos y aprobados | — |
| `docs/aco/` (`22004f1` → `a1df03b`) | Fichas de ACO-013, 021, 022, 027, 029 y 030 ampliadas; ACO-018, 031 y 032 con criterios móviles a 360 px, y ACO-031 y 032 con el pie de `AppShell` y las pantallas de subida y de validación; estado de revisión de 011, 012, 016 y 017 confirmado | — |

Las dos instantáneas son distintas y no se mezclan: los documentos de `~/projects/acompas-fuentes/` se congelan en `f716366` (1 de noviembre) y `docs/adr/` y `docs/aco/`, en `a1df03b` (2 de noviembre). ADR-015 se aprobó el 2 de noviembre a las 08:01Z, después de la instantánea documental; por eso el Plan de Trabajo v0.11 todavía lo lista como pendiente (PD-24).

### C.2 Piezas regeneradas

| Pieza | Regenerada | Motivo (cruce con el MANIFIESTO §4) | Cambios principales |
|---|---|---|---|
| 01-PRODUCTO | Sí | Plan de Proyecto §4 | La fila S1 pasa a «sep–nov 2026» y el hito, al 9 de noviembre |
| 02-DOMINIO | Sí | ADR-014 | Concepto «Propagación del rol»; fuera la cuestión de la agrupación de variantes |
| 03-REGLAS | Sí | ADR-014; ADR-015 | Nuevas R-53 (propagación del rol) y R-54 (gestión de la API key); R-24 remite a ADR-015; fuera la cuestión de la agrupación y la de secretos, que pasa a «secretos en producción» |
| 04-INTERFAZ | No | ADR-014 y ADR-015 no cambian la interfaz. ACO-031 sí fija el punto del disclaimer (pie de `AppShell`, slot `disclaimer`), pero 04 no se regenera en esta pasada (PD-27) | — |
| 05-DISEÑO | Sí | ADR-014; ADR-015 | La propagación entra en el pipeline de anonimización; el gateway lee la clave con los controles de R-54 |
| 06-SEMILLA | No | No cambia el corpus ni los catálogos iniciales | — |
| 07-INTERCAMBIO | Sí | ADR-014; ADR-015 | La propagación queda definida en «Etiquetas»; la fila «Secretos» recoge el mecanismo de ADR-015; ACO-027 pasa a criterios confirmados |
| 08-PLAN | Sí | Plan de Proyecto §4; Documento Operativo §9, §14; fichas | Hito del 9 de noviembre y ensayo del 6; planificación semanal S3–S8; estado de las fichas alineado con `a1df03b` |
| 09-TESTS | Sí | ADR-014; ADR-015 | Nuevas T-38 (propagación) y T-39 (controles de la API key); traza inversa de R-53 y R-54. T-39 verifica R-54/ACO-028, que no es criterio de demo, así que no se enlaza a D-07 |
| `AGENTS.md` | No | Sus fuentes (Plan de Trabajo §4, §8, §9 y §10; Estrategia §4.1) no cambian de contenido | — |

Los identificadores R y T se conservan y los nuevos continúan la numeración. 04 y 08 no tienen ADR entre sus fuentes: lo que procede de ADR-013, ADR-014 y ADR-015 se remite a 03 y 09.

**Corrección tras la revisión:** la primera versión de esta sección enlazaba T-39 con D-07. El Documento Operativo §9 dice que ACO-028 «no es criterio de demo» y ADR-015 tampoco lo incorpora al hito; D-07 se queda con T-19, T-28 y T-32, y T-39 vuelve a ser solo verificación de R-54.

### C.3 Cuestiones abiertas (MANIFIESTO §5)

- **Salen:** «Agrupación de variantes de un nombre dentro de un documento» (la resuelve ADR-014) y «Gestión de secretos y API key de Claude (ADR pendiente)» (la resuelve ADR-015).
- **Entra:** «Gestión de secretos en producción, rotación automática y escáner de secretos en CI», que ADR-015 deja fuera de esta decisión.
- **Se reformula:** «Criterios pendientes de revisión de ACO-027, 029, 030, 031 y 052» pasa a «Criterios pendientes en la ficha de ACO-013, 022, 030, 031 y 052», porque 027 y 029 ya están confirmados y 013, 022 y 030 tienen la PR mergeada sin actualizar la ficha.

### C.4 Pendientes que cierran y pendientes nuevos

| Nº | Situación |
|---|---|
| PD-12 (cuestiones 7 a 10 de la Arquitectura §16) | La cuestión 7 se cierra por ADR-014; las 8 a 10 siguen abiertas |
| PD-24 | Plan de Trabajo v0.12: añadir ADR-015 al registro de ADR y retirarlo de la lista de pendientes. La v0.11 es del 1 de noviembre y ADR-015 se aprobó el 2 |
| PD-25 | Fichas de ACO-013, 022 y 030: la PR está mergeada y la línea de estado sigue diciendo «pendientes de confirmar en la revisión de la PR». Corregir en la ficha antes de que el arnés pueda describirlas como confirmadas |
| PD-26 | ADR-015 afirma que la demo interna del 27/10/2026 se celebró, y no se celebró. Un ADR aprobado no se edita: requiere sustitución o errata acordada. El arnés no compila esa premisa |
| PD-27 | 04-INTERFAZ: ACO-031 ya fija el punto del disclaimer en el pie permanente de `AppShell` (slot `disclaimer`), pero 04 mantiene la cuestión abierta porque no se regenera en esta pasada. Recogerlo en la próxima regeneración de 04 |
| PD-28 | ACO-027 §0 y §13 siguen diciendo que la gestión de secretos es un ADR pendiente; ADR-015 ya está aprobado y confirma el punto P7. Corregir en la ficha antes de describirla como cerrada |

### C.5 Hallazgos

- **01-PRODUCTO cita el hito en la tabla de fases**: la fila S1 llevaba «sep–oct 2026» y el 27 de octubre. El Plan de Proyecto v0.21 cambia la celda a «sep–nov 26» y el hito al 9 de noviembre, así que 01 sí se regenera (solo esa fila). La nota anterior del manifiesto, que lo daba por no afectado, era incorrecta.
- **La fila S7 del Documento Operativo dice «pendientes de merge»**, y #89, #90 y #94 se mergearon el 2 de noviembre, dentro de la propia S7. La fuente está fechada el 1 de noviembre, así que era correcta en su instante documental; el arnés la copia literal y no la reinterpreta.
- **ADR-015 cita el hito del 27/10/2026**, sustituido por el del 9 de noviembre. Es un ADR aprobado: no se edita y el arnés no propaga la fecha.
- **ACO-027 ya tiene los criterios confirmados** (PR #70) y aparecía como pendiente en 07 y 08; se corrige en esta regeneración a partir de la ficha, no por inferencia.
- **ACO-021 conserva su ficha sin línea de estado**, aunque tiene criterios y tests; se mantiene la descripción de 08-PLAN §5.
- **Las fichas de ACO-018, 031 y 032 cambiaron en `3fc56f1` (#79) después de la última regeneración del arnés**, con criterios móviles a 360 px, el pie de `AppShell` para el disclaimer y las pantallas de subida y de validación de ACO-032. 08-PLAN §5 conservaba los resúmenes anteriores; se corrigen aquí a partir de la ficha, sin inferencia.
- **04-INTERFAZ mantiene abierta la cuestión del punto del disclaimer**, y ACO-031 ya lo fija en el pie permanente de `AppShell`, slot `disclaimer`. Como 04 no se regenera en esta pasada y no cita las fichas entre sus fuentes, no se toca: queda como PD-27 y se anota en el MANIFIESTO §5.
- **ACO-013, 022 y 030 están ampliadas y mergeadas, pero su línea de estado sigue diciendo «pendientes de confirmar en la revisión de la PR»**. No se infiere la confirmación: 08-PLAN §5 las describe con ese estado literal y el MANIFIESTO lo recoge como PD-25.
- **ACO-027 todavía presenta la gestión de secretos como ADR pendiente** en §0 y §13, aunque ADR-015 la ha resuelto y confirma su punto P7. El arnés aplica el ADR (07 y 03 remiten a ADR-015) y deja la corrección de la ficha como PD-28.

### C.6 Verificación de integridad

- Rama `docs/arnes-adr014-adr015-calendario`, HEAD = `a1df03b` antes del commit, sin cambios previos.
- Solo cambian `docs/arnes/01`, `02`, `03`, `05`, `07`, `08`, `09`, `MANIFIESTO.md` y este informe. `04-INTERFAZ.md`, `06-SEMILLA.md`, `AGENTS.md`, `docs/adr/`, `docs/aco/` y el código no cambian.
- Los SHA-256 del manifiesto se comprueban contra `SHA256SUMS` de `acompas-fuentes` en `f716366`; ADR y fichas, contra `a1df03b`.
- `~/projects/acompas-fuentes`: los SHA-256 coinciden antes y después de la regeneración.

## Regeneración (modo B) — pasada B (2026-11-13)

Regeneración según la Estrategia v0.8 §4.10 y el Anexo B, modo B, con las reglas del modo A. Fecha: 2026-11-13. Rama: `docs/arnes-pasada-b`, rebasada sobre `main` tras #162 y #167. La generación se hizo sobre la rama apilada sobre `docs/pasada-b-fichas` (PR #162); sus commits de fichas entraron en `main` aplastados en `68db567`. Fuentes, versiones y commit: `MANIFIESTO.md`.

Motivo: la pasada B de la Estrategia ha actualizado las fuentes documentales del proyecto, no solo el Modelo E/R. Desde la última regeneración del arnés (`0a2d6f0`, 2 nov) cambian el Plan de Proyecto, la Arquitectura, el Plan de Trabajo, el Documento Operativo, los Casos de Uso, el Modelo E/R, los Wireframes, tres ADR y dieciocho fichas. Esta regeneración compila todas esas fuentes actuales; no es una regeneración parcial.

### D.1 Fuentes e instantáneas

| Fuente | Cambio (control de cambios o diff) | Secciones con cambio de contenido |
|---|---|---|
| Plan de Proyecto v0.21 → v0.22 | Aplicación web adaptable y mobile-first desde el Sprint 1, sin app nativa ni tiendas; riesgo asociado; la mitigación del riesgo de concentración de carga recoge la revisión del reparto en el Sprint 2 y deja constancia de que el recorte del S1 no se aplicó; las cuestiones de arquitectura remiten a la Arquitectura §16 | §1, §6, §7 |
| Arquitectura del Sistema v0.9 → v0.10 | §16 se declara fuente única de las cuestiones técnicas abiertas e incorpora las que faltaban: entorno de desarrollo, LLM gateway, modelo de Claude, embeddings y chunking, OCR definitivo, crédito y topes, y VPS. Retira la referencia a la Propuesta de Plan de Trabajo | §16, §17, portada |
| Plan de Trabajo v0.11 → v0.12 | ADR-015 a ADR-018 en el registro; los ADR pendientes remiten a la Arquitectura §16; §8 admite la excepción de las dependencias que nombra la ficha ejecutable; los criterios de la demo pasan al Documento Operativo; se eliminan los hitos H5 y H6 y el resumen de decisiones; §14 pasa a §11 | §8, §9, §11, §12, §13 |
| Documento Operativo Sprint 1 v0.5 → v0.7 | Cierre del Sprint 1 (decisión #137, A1; acta #150): la demo del 9 se ejecutó, D-01 a D-06 cumplidos y D-07 no cumplido por ACO-033, traspasado al Sprint 2. Recibe los criterios de la demo como D-01 a D-07; §10 remite a la DoD única del Plan de Trabajo y añade un criterio propio; ACO-033 marcado como traspasado y nota de ACO-007 | §6, §9, §10, §14, §16 |
| Casos de Uso v0.6 → v0.7 | UC-04 recoge el duplicado y el nombre genérico (ADR-012); UC-06 recoge el tratamiento del documento retenido (ADR-013); la relación UC-04/UC-05 admite el duplicado y la de UC-06/UC-20 se limita a los documentos que superan el umbral; §4 deja de planificar y remite al Plan de Proyecto | §2, §3, §4, portada |
| Modelo E/R v0.9 → v0.10 | SOLICITUD_DESBLOQUEO_CREDITO incorpora `motivo` y `motivo_resolucion`; DOCUMENTO retira `retenido_baja_confianza` y ya no guarda el documento retenido; TIPO_ETIQUETA y ETIQUETA_ANONIMIZACION pasan a `[SANITARIO]`, `[SANITARIO_n]` y `'PERSONAL_SANITARIO'`; ENTRADA_GLOSARIO alinea sus estados; FRAGMENTO_RAG marca la dimensión 768 como provisional | §1, §2 |
| Wireframes MVP v0.5 → v0.6 | Aviso de duplicado y nombre genérico; resultado de la validación en lenguaje natural, sin confianza, umbral, recuentos ni códigos; nuevas pantallas 4b (retenido) y 4c (ilegible); motivo del paciente y motivo de la resolución en las pantallas 8 y 9; barra de disclaimer en las pantallas 2–9 con el literal de ACO-031 y sin barra en el login; nueva pantalla 10 con la vista móvil a 360 px | Pantallas 2–5, 8, 9, 4b, 4c y 10 |
| `docs/adr/` (`a1df03b` → `68db567`) | ADR-016 (retirada de `offline_access` del rol por defecto), ADR-017 (mecanismo de la lista blanca) y ADR-018 (corrección del rol por defecto tras la importación), nuevos y aprobados | — |
| `docs/aco/` (`a1df03b` → `68db567`) | Pasada B: ACO-012 (P16–P18), 014, 015 (P3, P4, P6, P8 y ejecución de P9–P10), 018, 019, 020, 021, 023, 024, 025, 026, 027, 028, 030, 031, 032, 033 y 052. En #162: línea de estado de ACO-013, 014, 019, 022, 023, 024, 025, 026 y ACO-028 (confirmadas, PD-25), encabezado de §0 de ACO-015, remisión a la matriz del Documento Operativo en lugar de «Sprint 1» en ACO-020, ACO-021 y ACO-033, y cita de la PR de fuentes del wireframe v0.6 en ACO-031. ACO-032 no cambia: su texto viene de `d92e8c4` (#149). En la rama fueron `7cc69b9`, `be79c6e`, `4275ef0` y `58fac86`, aplastados en `68db567`. En #167 (`929daf8`) entran las fichas históricas ACO-001, ACO-006 y ACO-007 | — |

Las instantáneas son distintas y no se mezclan: los documentos de `~/projects/acompas-fuentes/` se congelan en `90acd3c` (13 de noviembre), y `docs/adr/` y `docs/aco/` en `929daf8`, donde consta el contenido de la rama `docs/pasada-b-fichas` (aplastado en `68db567`) y las fichas históricas de #167. La ampliación del 16 de noviembre mueve la instantánea de las fuentes a `89cadd4`; el estado de las fichas sigue en `929daf8` y `docs/adr/` no cambia. Las fuentes se publicaron después en `85c0ab4` y la instantánea vigente es `f7eff22` (14 de noviembre): entre una y otra solo cambia la forma de cinco documentos (PD-04 y la normalización de la exportación), no su contenido.

### D.2 Piezas regeneradas

| Pieza | Regenerada | Motivo (cruce con el MANIFIESTO §4) | Cambios principales |
|---|---|---|---|
| 01-PRODUCTO | Sí | Plan de Proyecto §1, §6; Casos de Uso §4 | Canal web mobile-first, sin app nativa ni tiendas; la restricción entra en §6; la cita de Casos de Uso §4 pasa a remisión |
| 02-DOMINIO | Sí | Arquitectura §16; Modelo E/R v0.10; ADR-016, 017, 018 | Lista blanca en `.env` (ADR-017); EMAIL_AUTORIZADO vuelve en S2; `estado_anon` solo `pendiente`/`validado`; etiquetas y `tipo_entidad` del Modelo E/R; motivos del desbloqueo; estados del glosario; embedding 768 provisional; §5 pasa de «discrepancias» a «alineación»; se cierra la cuestión del motivo y se abre la del texto libre |
| 03-REGLAS | Sí | ADR-016, 017, 018; Arquitectura §16; Plan de Trabajo §8 | R-22 actualizada y nuevas R-55 (sin tokens offline), R-56 (mecanismo de la lista blanca), R-57 (email solo editable por el administrador) y R-58 (configuración del realm tras la importación); R-27 remite al literal de ACO-031; cuestiones abiertas alineadas con la Arquitectura §16 y con la excepción de ADR-017 |
| 04-INTERFAZ | Sí | Wireframes v0.6; ACO-031; ACO-032; Plan de Proyecto §1, §6 | Pantallas 2–5, 8, 9, 4b, 4c y 10; resultado en lenguaje natural sin confianza ni umbral; disclaimer literal y login sin barra; motivo del paciente y de la resolución; aviso de duplicado y nombre genérico; mobile-first a 360 px; se cierran las cuestiones del motivo, del punto del disclaimer y del texto del aviso de duplicado (PD-27, PD-29) |
| 05-DISEÑO | Sí | Arquitectura §16; ADR-016, 017, 018 | Identidad sin tokens offline y con configuración posterior a la importación; lista blanca en el backend contra `EMAILS_AUTORIZADOS`; pista C actualizada; cuestiones alineadas con la Arquitectura §16 |
| 06-SEMILLA | Sí | ADR-016, 017, 018 | Realm con `defaultRole` y scripts post-importación; lista blanca en `.env` con ejemplo `paciente@example.com`; usuario no autorizado sintético; se cierra la cuestión del mecanismo de la lista blanca |
| 07-INTERCAMBIO | Sí | Arquitectura §16; ADR-016, 017, 018; Modelo E/R v0.10 | Contratos de identidad, lista blanca y configuración del realm; DOCUMENTO sin `retenido_baja_confianza`; ETIQUETA_ANONIMIZACION con el catálogo del Modelo E/R; SOLICITUD_DESBLOQUEO_CREDITO con motivos; se cierra la cuestión del mecanismo de la lista blanca y se abre la del texto libre |
| 08-PLAN | Sí | Documento Operativo v0.7; Plan de Trabajo v0.12; fichas | Sprint 1 cerrado: demo del 9 y decisión #137; D-01…D-06 cumplidos y D-07 no cumplido por ACO-033; criterios de la demo desde el DO §14; ACO-033 en el S2 y nota de ACO-007; matriz y estado de las fichas alineados con `68db567`: §5 dejaba entonces ACO-032 como única ficha con criterios declarados pendientes, y corrige la afirmación anterior de que su PR seguía abierta; DoD única del Plan de Trabajo §10 con el criterio propio del DO; cuestiones actualizadas |
| 09-TESTS | Sí | ADR-016, 017, 018; Documento Operativo §14 | Cierre del S1 y D-07 no cumplido; T-17 actualizada; nuevas T-40 (sin tokens offline), T-41 (mecanismo de la lista blanca), T-42 (perfil de email) y T-43 (configuración post-importación); traza inversa de R-55 a R-58; ACO-033 marcado como S2 |
| `AGENTS.md` | No | Sus fuentes (Plan de Trabajo §4, §8, §9 y §10; Estrategia §4.1) no cambian de contenido | — |

Los identificadores R y T se conservan y los nuevos continúan la numeración. 08 no tiene ADR entre sus fuentes normativas: lo que procede de ADR-013 a ADR-018 se remite a 03 y 09. 04 solo cita ADR-012 (nombre genérico y duplicado) y ADR-013 (documento retenido e ilegible), que son fuente directa de esos comportamientos de interfaz; el resto de los ADR se remite a 03 y 09.

### D.3 Cuestiones abiertas (MANIFIESTO §5)

- **Salen:** «Campo motivo de la solicitud de desbloqueo» (lo resuelve el Modelo E/R v0.10), «Punto de la interfaz del disclaimer» (lo fijan ACO-031 y el wireframe v0.6), «Cómo se comprueba la lista blanca» (lo resuelve ADR-017), «ACO-014 depende de 007» (el Documento Operativo §6 documenta que se entregó en la PR #1) y «Contenido de los casos de prueba conversacionales y de prompt injection» (lo fija ACO-052, ejecutable en esta pasada con quince casos C y cuatro casos F).
- **Se reformulan:** «Modelo de embeddings» pasa a «Modelo de embeddings, dimensión y chunking», con la dimensión 768 marcada como provisional; «Encaje del gateway y modelo de Claude» se separa en las cuestiones 12 y 13 de la Arquitectura §16; «Diseño del derecho al olvido y del registro de auditoría» se separa en las cuestiones 3 y 4.
- **Entran:** el contenido y los límites de los campos de texto libre `motivo` y `motivo_resolucion`; el alcance del Sprint 2 y la matriz del traspaso de ACO-033; y las cuestiones 11 a 17 de la Arquitectura §16 (entorno de desarrollo, gateway, modelo de Claude, embeddings, OCR, crédito y VPS), que antes no constaban en el arnés.
- Las cuestiones 1 a 10 de la Arquitectura §16 se mantienen, con la numeración de la fuente.

### D.4 Pendientes que cierran y pendientes nuevos

| Nº | Situación |
|---|---|
| PD-12 | Cerrado por el Plan de Proyecto v0.22 §6: la mitigación del riesgo de concentración de carga ya remite a la revisión del reparto en el Sprint 2 y recoge que el recorte del S1 no se aplicó |
| PD-13 | Cerrado por el Modelo E/R v0.10: la dimensión 768 de `FRAGMENTO_RAG.embedding` se marca como provisional (Arquitectura §16 nº 14) |
| PD-16 | Cerrado por el Modelo E/R v0.10: etiquetas `[SANITARIO]`, `[SANITARIO_n]` y `'PERSONAL_SANITARIO'`; DOCUMENTO ya no guarda el documento retenido ni admite `retenido_baja_confianza` |
| PD-17 | Cerrado en lo que afecta a las reglas: UC-06 ya recoge el documento retenido y el ilegible según ADR-013. Queda una discrepancia de redacción: UC-05 sigue usando `[MÉDICO_1]` y UC-06 sigue diciendo «umbral de confianza» en singular |
| PD-18 | Cerrado por los Wireframes v0.6: etiquetas de la Arquitectura, sin umbral único, y pantallas 4b y 4c para el retenido y el ilegible |
| PD-20 | Cerrado por el Plan de Trabajo v0.12 §8: las dependencias que nombra la ficha ejecutable y no cambian el stack no requieren decisión conjunta |
| PD-24 | Cerrado por el Plan de Trabajo v0.12 §9: el registro incluye ADR-001 a ADR-018 y los pendientes remiten a la Arquitectura §16 |
| PD-27 | Cerrado por 04-INTERFAZ: el punto del disclaimer es el pie permanente de `AppShell`, slot `disclaimer` (ACO-031) |
| PD-28 | Cerrado por la ficha de ACO-027: la gestión de secretos ya no se presenta como ADR pendiente, porque la resuelve ADR-015 |
| PD-29 | Cerrado por 04-INTERFAZ y el wireframe v0.6: el literal del disclaimer es el de ACO-031 P2 y la barra está en las pantallas 2–9 |
| PD-30 | Cerrado por el Modelo E/R v0.10: `motivo` y `motivo_resolucion` ya existen en SOLICITUD_DESBLOQUEO_CREDITO |
| PD-25 | Cerrado en lo que respecta a ocho fichas por `68db567` (contenido de la rama `docs/pasada-b-fichas` aplastado): ACO-013, 014, 019, 022, 023, 024, 025 y 026 declaran sus criterios confirmados, con la PR de su revisión. ACO-032 quedó fuera porque su línea de estado la corrige #149, abierta en esa fecha; se cerró con `d92e8c4` (sección siguiente). ACO-028 y el encabezado de ACO-015 entraron también en `68db567` |
| PD-26 | Sigue abierto: ADR-015 afirma que la demo del 27/10 se celebró y no se celebró |
| Nuevo | El contenido de `motivo` y `motivo_resolucion` es texto libre y puede contener datos identificativos; ninguna fuente fija límite, validación ni anonimización. Requiere decisión del equipo (cuestión abierta y ADVERTENCIA en la PR) |

### D.5 Hallazgos

- **Figura y versión en Casos de Uso y Modelo E/R.** El subtítulo de portada de los Casos de Uso y el título del Modelo E/R incluyen la versión. En Casos de Uso se regeneró la figura de casos de uso dentro de la misma v0.7 (`90acd3c`), de modo que figura y versión siguen alineadas; el riesgo es que un retoque de figura sin subir de versión deje el título desactualizado. No requiere cambio en el arnés.
- **Catálogo de `tipo_entidad`.** El Modelo E/R usa códigos de distinta granularidad (`'NOMBRE'`, `'FECHA_NACIMIENTO'`, `'PERSONAL_SANITARIO'`, `'HOSPITAL'`, `'NHC'`) y ninguna fuente cierra el catálogo ni lo cruza con el mapeo MEDDOCAN → Presidio de ACO-021. El arnés lo recoge como cuestión abierta en 02 y 07.
- **«Umbral» en singular.** UC-06 y algunos párrafos de la Arquitectura §4 y §15 siguen hablando de «umbral de confianza» en singular. Es compatible con los dos umbrales de ADR-013, pero conviene unificar la redacción en la próxima revisión de esas fuentes.
- **`AUDITORIA.accion` sin valor para el documento retenido.** ADR-013 exige un registro de auditoría del documento retenido (fecha, tipo de documento, motivo), pero el Modelo E/R no define un valor de `accion` para ese caso. El registro sigue siendo una cuestión abierta en 09 (T-10).
- **`[MÉDICO_1]` en UC-05.** Los Casos de Uso v0.7 mantienen `[MÉDICO_1]` en UC-05, frente a `[SANITARIO_n]` de la Arquitectura §4 y ADR-013. Prevalece la Arquitectura; 04 lo señala.
- **El wireframe 4 conserva el texto de ejemplo sin anonimizar.** La frase «También fue vista… por la Dra. Martínez» y la marca pendiente «Martínez» son parte del ejemplo de la revisión manual opcional (Nivel 3), no una fuga: el texto que se muestra es el de la demo sintética. No requiere cambio.

### D.6 Verificación de integridad

- Base `929daf8` (`main` tras #162 y #167), sin cambios previos en la rama. La instantánea que se cita para `docs/adr/` y `docs/aco/` es `929daf8`: los commits de fichas de la rama `docs/pasada-b-fichas` entraron aplastados en `68db567`, y #167 añadió las fichas históricas ACO-001, ACO-006 y ACO-007.
- Solo cambian `docs/arnes/01` a `09`, `MANIFIESTO.md` y este informe. `AGENTS.md`, `docs/adr/`, `docs/aco/` y el código no cambian.
- Los SHA-256 del manifiesto se comprueban contra `SHA256SUMS` de `acompas-fuentes` en `90acd3c`, publicados en `main` en `85c0ab4`; los hashes del §2 son los de la instantánea vigente `f7eff22` (`sha256sum -c`: 17/17), posterior a `acompas-fuentes#4` (PD-04) y `#6` (exportación sin envolver), que solo cambian la forma: ningún `.md` cambia de texto y ninguna pieza se regenera por ellos. La ampliación del 16 de noviembre repite la comprobación sobre `89cadd4`, con `sha256sum -c`: 16/16. ADR y fichas, contra `68db567`.
- `~/projects/acompas-fuentes`: los SHA-256 coinciden antes y después de la regeneración.
- Trazabilidad R↔T comprobada en los dos sentidos: 58 reglas y 43 verificaciones, ninguna regla sin verificación ni verificación sin regla. Se corrigen tres desajustes de la generación anterior: R-05 declaraba el rango T-01…T-08 y solo T-01 y T-04 la citan; la fila inversa de R-24 no recogía T-39; y 09 declaraba ADR-001 y ADR-018 sin citarlos.
- Citas de cada pieza comprobadas contra su fila del MANIFIESTO §4: ningún ADR, sección ni ACO citado fuera de las fuentes declaradas. Se ajustan las fuentes declaradas de 02 (retirados el Plan de Proyecto y ADR-016/018, no citados), 04 (añadidos ADR-012, ADR-013 y la ficha ACO-017), 05 (ADR-004 citado en la fila de OCR), 06 (ADR-012 y la ficha ACO-052), 07 (Arquitectura §6 y retirada §9), 08 (Plan de Trabajo §4, §6, §9 y §10; Documento Operativo §2, §6 y §9–§14; ADR-013 a ADR-015) y 09 (Plan de Proyecto §1; ADR-013 a ADR-015; Documento Operativo §3, §9 y §14).
- Las 25 filas de la matriz de 08 coinciden con el Documento Operativo §6 en estimación y dependencias, sin altas ni bajas.
- La cuestión de 06 sobre el contenido de los casos de prueba se retira: la fija ACO-052, ejecutable en esta pasada.

Lo anterior describe la regeneración del 13 de noviembre. La ampliación del 16 de noviembre actualiza la instantánea de las fuentes, el commit de `docs/aco/` y `AGENTS.md`: el detalle está en la sección siguiente, y los valores vigentes, en `MANIFIESTO.md`.

## Ampliación (modo B) — 16 de noviembre de 2026

Regeneración según la Estrategia v0.9 §4.10 y el Anexo B, modo B, con las reglas del modo A. Fecha: 2026-11-16. Punto de partida: rama `docs/arnes-pasada-b`, HEAD `79a4df0`. Fuentes, versiones y commits: `MANIFIESTO.md`.

Motivo: la pasada B del 13 de noviembre compiló el juego documental de entonces. Después, `acompas-fuentes#7` retira la Guía rápida de revisión de PR (PD-11), sube el Plan de Trabajo a v0.13 y la Estrategia a v0.9, la PR #149 (`d92e8c4`) corrige la línea de estado de ACO-032 y la PR #167 (`929daf8`) añade las fichas históricas ACO-001, ACO-006 y ACO-007. La ampliación recoge esos cambios; no vuelve a generar las nueve piezas.

### Fuentes e instantáneas

| Fuente | Cambio | Secciones con cambio de contenido |
|---|---|---|
| Plan de Trabajo v0.12 → v0.13 | §4 deja de remitir a la Guía rápida de revisión de PR; §11 retira el documento de la lista de documentos de proceso. La guía sale del juego documental: no cambian las reglas de revisión ni el flujo | §4, §11 |
| Estrategia de Actualización Documental v0.8 → v0.9 | Anexo A: se retira la fila de la Guía rápida de revisión de PR | Anexo A |
| `docs/aco/` (`d92e8c4` → `929daf8`) | ACO-032 no cambia (su texto viene de #149); #162 añade la línea de estado de ACO-013, 014, 019, 022, 023, 024, 025, 026 y ACO-028, el encabezado de §0 de ACO-015, la remisión a la matriz del Documento Operativo de ACO-020, 021 y 033, y la cita de la PR de fuentes en ACO-031. #167 añade las fichas históricas ACO-001, ACO-006 y ACO-007 («Estado: ficha histórica»), que no reconstruyen criterios de aceptación, estimación, responsable, revisión ni dependencias | — |
| Guía rápida de revisión de PR v0.1 | Documento retirado: el `.docx` sale de `acompas-fuentes` y `README.md` y `SHA256SUMS` pasan de 17 a 16 ficheros | — |

La instantánea de las fuentes pasa de `f7eff22` a `89cadd4` (14 de noviembre), con `sha256sum -c SHA256SUMS`: 16/16. `docs/adr/` no cambia entre `68db567` y `929daf8`, y `docs/aco/` pasa a `929daf8` (#167 añade las fichas históricas ACO-001, ACO-006 y ACO-007).

### Piezas actualizadas

| Pieza | Regenerada | Motivo (cruce con el MANIFIESTO §4) | Cambios principales |
|---|---|---|---|
| 08-PLAN | Sí | `docs/aco/` en `929daf8` | §5 pasa ACO-032 a la fila de fichas con criterios confirmados, con la nota de la presentación del resultado revisada en #149, y desaparecen la fila y la cuestión abierta que remitían a #149. Con #162, ACO-028 pasa a la fila de confirmadas y ninguna ficha queda pendiente. Con #167, §5 añade la fila de ficha histórica (001, 006 y 007) y ACO-007 deja de presentarse como ACO sin ficha |
| `AGENTS.md` | Sí | Plan de Trabajo §4; §11 | §9: la PR enlaza su ficha y su Issue, sin remisión a la Guía rápida. La regla de revisión no cambia: sigue en el mismo párrafo y en la Definition of Done |
| 01 a 07 y 09 | No | Ninguna de sus fuentes cambia de contenido | — |

La retirada de la guía no cambia ninguna regla, ningún dato ni ningún criterio de aceptación: desaparece una remisión que no tenía destino en el repositorio. El flujo de revisión sigue en el Plan de Trabajo §4 y §10, en `AGENTS.md` §9 y en `README.es.md`.

### Pendientes que cierran

| Nº | Situación |
|---|---|
| PD-11 | Cerrado por el Plan de Trabajo v0.13 §4 y §11 y la Estrategia v0.9 (Anexo A): la guía se retira y con ella la remisión de `AGENTS.md` §9. El flujo de revisión no queda sin fuente: está en el Plan de Trabajo §4 y §10 |
| PD-25 (ACO-032 y ACO-028) | **Cerrada** por `d92e8c4` (#149) y `68db567` (#162): ACO-032 declara sus criterios confirmados y ACO-028 los suyos (#103). 08-PLAN §5, el MANIFIESTO §2 y este informe lo recogen. #153 se cierra con esta PR |

### Verificación

- Solo cambian `AGENTS.md`, `docs/arnes/08-PLAN.md`, `docs/arnes/MANIFIESTO.md` y este informe. `docs/adr/`, `docs/aco/` y el código no cambian.
- La rama se rebasa sobre `main` tras #162 y #167: el estado de las fichas entra por `68db567` y las históricas, por `929daf8`; los commits de fichas que la rama arrastraba se descartan porque ya estaban aplastados en `main`. El diff de la PR no toca `docs/aco/`.
- Los SHA-256 del §2 son los de `89cadd4`, comprobados con `sha256sum -c SHA256SUMS`: 16/16, antes y después de la ampliación. ADR y fichas, contra `929daf8`, incluidas las históricas de #167.
- Ninguna pieza del arnés ni `AGENTS.md` remiten ya a la Guía rápida de revisión de PR: `grep -rn "Guía rápida" AGENTS.md docs/arnes/` solo devuelve las filas del manifiesto y de este informe que describen la retirada.

## Ampliación (modo B) — 17 de noviembre de 2026

Regeneración según la Estrategia v0.9 §4.10 y el Anexo B, modo B, con las reglas del modo A. Fecha: 2026-11-17. Punto de partida: rama `docs/arnes-pasada-b`, HEAD `db1766b`. Fuentes, versiones y commits: `MANIFIESTO.md`.

Motivo: el Documento Operativo del Sprint 2 v0.1 entra en `acompas-fuentes` (`#8`, `7696185`) y después se retira su `.docx` (`#10`, `5b5ca6d`), con el `.md` como original. Es fuente normativa de 08 y 09 (Estrategia §4.5) y su cambio regenera solo planificación y verificación (§4.7): no introduce reglas.

### Fuentes e instantáneas

| Fuente | Cambio | Secciones con cambio de contenido |
|---|---|---|
| Documento Operativo Sprint 2 v0.1 | Documento nuevo: ventana y capacidad, matriz operativa con dos filas firmes, bloques sin ficha, trabajo identificado sin ACO, colchón y recorte, planificación, riesgos y decisiones pendientes | §5, §6, §8, §9, §11, §12, §14 |
| `ACOMPAS - Documento Operativo Sprint 2 v0.1.docx` | Retirado: el `.md` pasa a ser el original, con sus 17 encabezados | — |

La instantánea de las fuentes pasa de `89cadd4` a `5b5ca6d` (17 de noviembre), con `sha256sum -c SHA256SUMS`: 17/17. `docs/adr/` y `docs/aco/` siguen en `929daf8`: ningún ADR pasa a aprobado (019, 020 y 021 siguen en revisión) y ninguna ficha cambia.

### Piezas actualizadas

| Pieza | Regenerada | Motivo (cruce con el MANIFIESTO §4) | Cambios principales |
|---|---|---|---|
| 08-PLAN | Sí | Documento Operativo Sprint 2 §5, §6, §8, §9, §11, §12, §14 | §2: ACO-033 pasa a 12–16 h, la estimación de la matriz del S2. §4: los bloques del Sprint 2 se citan del Documento Operativo y se dice que no son filas. Nueva §7 con la matriz vigente: ventana y capacidad (371 h teóricas, techo de 297 h al 80 %), regla de fila, regla de numeración, las dos filas firmes, los bloques, el trabajo identificado sin ACO y lo que queda fuera. La cuestión abierta que daba la matriz por no decidida pasa a describir la matriz abierta |
| 09-TESTS | Sí | Documento Operativo Sprint 2 §14 | Cita el Documento Operativo del Sprint 2 y añade que D-07 sigue como criterio heredado con ACO-033 como vehículo y T-32 como verificación; los demás criterios de la demo del 9 de noviembre no se trasladan |
| 01 a 07 | No | El Documento Operativo no introduce reglas | — |

### Verificación

- Cambian `docs/arnes/08-PLAN.md`, `docs/arnes/09-TESTS.md`, `docs/arnes/MANIFIESTO.md` y este informe. `docs/adr/`, `docs/aco/` y el código no cambian.
- Los SHA-256 del §2 son los de `5b5ca6d`, comprobados con `sha256sum -c SHA256SUMS`: 17/17. El del Documento Operativo del Sprint 2 es `77d35556bcd9f80f12801894f01b488c88cb5de3ecc06a8c244ce6379c3009bf`.
- El `.md` del Documento Operativo del Sprint 2 es original y no exportación: `grep -c '^#'` devuelve 17, y sus 7 tablas se exportan con el número de columnas correcto.
- La matriz del Sprint 2 no está cerrada, y el arnés lo dice: dos filas y 18–24 h sobre 297 h. No se presenta como planificada.

### Pendientes que cierran

- **PD-24** (el registro del Plan de Trabajo no incluía ADR-015): cerrada el 17 de noviembre. El Plan v0.12 incorporó ADR-015 al registro y la v0.13 lo confirma; el `.md`, el `.docx` y `SHA256SUMS` están coherentes en `5b5ca6d` (17/17). La fila «Cumple con salvedad» del `MANIFIESTO` §3 describe la pasada del 13 de noviembre y se deja como registro de entonces; la condición ya no tiene salvedad.

## Ampliación (modo B) — 18 de noviembre de 2026

Regeneración según la Estrategia v0.10 §4.10 y el Anexo B, modo B, con las reglas del modo A. Fecha: 2026-11-18. Punto de partida: rama `docs/arnes-pasada-b`, HEAD `865b0a1`. Fuentes, versiones y commits: `MANIFIESTO.md`.

Motivo: el Plan de Trabajo y el Documento Operativo del Sprint 2 recogen un cambio de proceso —el registro de seguimientos— y el formato de revisión y de autoría de las fuentes. Las tres fuentes cambiadas son de proceso: no tocan reglas de negocio, datos ni contratos, pero sí reglas que el agente ejecuta, así que el arnés y `AGENTS.md` tenían que compilarlas o el agente seguiría abriendo una Issue por hallazgo. La pasada cierra además un hueco anterior: la mecánica de lotes del Plan §8, que llevaba tiempo en la fuente y no estaba en ninguna pieza.

### Fuentes e instantáneas

| Fuente | Cambio | Secciones con cambio de contenido |
|---|---|---|
| Plan de Trabajo v0.13 → v0.15 | v0.14: contenido de la PR, lenguaje y contexto (tres bloques, dos rondas como máximo) y documentos de fuentes (los `.docx` los edita una IA externa a partir de un encargo). v0.15: registro de seguimientos, ciclo de una fila y fila nacida en otro repositorio | §4 |
| Documento Operativo Sprint 2 v0.1 → v0.3 | El registro de seguimientos entra como artefacto del sprint y el ciclo se remite al Plan; la revisión de mitad de sprint sigue en #168 | §9, §15 |
| Estrategia de Actualización Documental v0.9 → v0.10 | La lista de pendientes deja de ser las Issues con etiqueta y pasa a ser el registro de seguimientos; el registro no es un documento del juego documental | §3, cuarta regla |

La instantánea de las fuentes pasa de `5b5ca6d` a `b02d3f8` (18 de noviembre), con `sha256sum -c SHA256SUMS`: 17/17. Ningún otro fichero de `SHA256SUMS` cambia. `docs/adr/` y `docs/aco/` siguen en `929daf8`: ningún ADR pasa a aprobado y ninguna ficha cambia.

### Piezas actualizadas

| Pieza | Regenerada | Motivo (cruce con el MANIFIESTO §4) | Cambios principales |
|---|---|---|---|
| 03-REGLAS | Sí | Plan de Trabajo §4 y §8 | R-59: los hallazgos y advertencias sin decisión propia no abren Issue y se anotan como fila en `docs/seguimientos.md`, con su ciclo y la fila nacida en otro repositorio. R-60: contenido de la PR y formato de revisión en tres bloques con dos rondas. R-61: las decisiones por lotes, en dos carriles. Verificación: T-44, T-45 y T-46 |
| 08-PLAN | Sí | Documento Operativo Sprint 2 §9 | §7: planificación y seguimiento del sprint — revisión de mitad de sprint en #168, registro de seguimientos y fecha de cierre |
| 09-TESTS | Sí | 03-REGLAS (R-59, R-60 y R-61) | T-44 a T-46, con su fila en la trazabilidad inversa y una nota que las separa de las reglas de identidad |
| `AGENTS.md` | Sí | Plan de Trabajo §4 y §8 | §6: el registro de seguimientos como destino de un hallazgo o una advertencia sin decisión propia. §7: un cambio de proceso se registra en la PR que lo aplica y las decisiones no bloqueantes van por lotes. §9: contenido de la PR, tres bloques y dos rondas, los `.docx` de fuentes editados por una IA externa a partir de un encargo, y mirar las PR abiertas antes de abrir una |
| 01, 02, 04, 05, 06 y 07 | No | Las fuentes que cambian son de proceso | — |

### Hallazgos

- **El Documento Operativo Sprint 2 §15 sigue diciendo «defectos y hallazgos».** El registro recoge también advertencias, que no siempre se arreglan. Es una fila del registro de seguimientos, abierta en `acompas#180`, y el arnés no la copia: compila lo que dice §9.
- **El arnés no había compilado la mecánica de lotes del Plan §8.** Los dos carriles, la semana máxima en cola, las 48 h y el «no se implementa hasta que el lote se aprueba» están en el Plan desde antes de la v0.15 y no estaban en ninguna pieza: el agente no sabía que las decisiones no bloqueantes se lanzan juntas. No es una fuente nueva, es un hueco de esta pasada; se cierra con R-61 y T-46.
- **La regla de agrupar en la PR abierta no está en el Plan.** Entra en `AGENTS.md` §9 por la vía del cambio de proceso registrado en la PR (Plan de Trabajo §8), no por una fuente que la recoja. Queda como fila del registro de seguimientos, con la próxima revisión del Plan §8 como destino, para que la siguiente regeneración no la pierda.
- **Los registros no son fuentes.** `docs/seguimientos.md` y `docs/desviaciones.md` no tienen versión, no entran en el Anexo A y no se regeneran con el arnés (Estrategia v0.10 §3, cuarta regla). El MANIFIESTO lo dice en §2 y los excluye.

### Verificación

- Cambian `docs/arnes/03-REGLAS.md`, `docs/arnes/08-PLAN.md`, `docs/arnes/09-TESTS.md`, `docs/arnes/MANIFIESTO.md`, `AGENTS.md` y este informe. `docs/adr/`, `docs/aco/` y el código no cambian.
- Los SHA-256 del §2 son los de `b02d3f8`, comprobados con `sha256sum -c SHA256SUMS`: 17/17. Plan de Trabajo `98ad947cc40b92a77caa243edbc7c2462a0512db46b789531357592f3656fc61`; Documento Operativo Sprint 2 `97bab99bdfb7fa72386c993352069f466645391e8b3ad7a0686a5d2764e14a41`; Estrategia `45e4707f396a61e1be59408ab0b5430bf22334a86a149eb0d2888a291428912a`.
- La trazabilidad inversa de 09-TESTS tiene una fila por regla nueva: R-59 → T-44, R-60 → T-45 y R-61 → T-46.

## Regeneración (modo B) — 1 de diciembre de 2026

Motivo: el Plan de Trabajo v0.16 (§4) y la Estrategia de Actualización Documental v0.11 (§3, cuarta regla) cambian la forma del registro de seguimientos —de un fichero único a un directorio con un fichero por PR— y la PR #212 lo implementa. Es la primera regeneración desde la pasada del 18 de noviembre.

### Fuentes e instantáneas

| Fuente | Versión | SHA-256 |
|---|---|---|
| Plan de Trabajo | v0.16 | `f6165a6fc7637fa30b13146355a9fdaea9b3b606e22dd25772a08e07d754507f` |
| Estrategia de Actualización Documental | v0.11 | `fdd37e7ee526945bfedaa0eb3ddd0c1851db6ec7d77a3cbfda2a2ba3e011b4fa` |

Instantánea de `acompas-fuentes`: `6bb7757`, comprobada con `sha256sum -c SHA256SUMS`: 17/17.

### Piezas actualizadas

| Pieza | Regenerada | Motivo (cruce con el MANIFIESTO §4) | Cambios principales |
|---|---|---|---|
| 03-REGLAS | Sí | Plan de Trabajo §4 y Estrategia §3 | R-59: el registro pasa a `docs/seguimientos/`, un fichero por PR, la fila se edita donde vive y la validación la hace `scripts/seguimientos.py --check` |
| 08-PLAN | Sí | Plan de Trabajo §4 | §7: el registro vive en `docs/seguimientos/` y la tabla la imprime el script |
| 09-TESTS | Sí | 03-REGLAS (R-59) | T-44: la fila está en el fichero de la PR y `--check` pasa |
| `AGENTS.md` | Sí | Plan de Trabajo §4 y Estrategia §3 | §6: un fichero por PR, la fila se edita donde vive y la CI ejecuta `--check` |
| MANIFIESTO | Sí | Estrategia §3 | Nota sobre los registros: `docs/seguimientos/` en vez de `docs/seguimientos.md` |
| 01, 02, 04, 05, 06 y 07 | No | Las fuentes que cambian son de proceso | — |

### Verificación

- `python3 scripts/seguimientos.py --check` sobre 53 filas: sin errores. Falla con una línea suelta, con una fila de seis columnas, con una fila repetida y con un fichero que no se llame `pr-<n>.md`, comprobado con casos de prueba temporales que no entran en el repositorio.
- `python3 scripts/indice.py --check` sigue pasando.
- Los SHA-256 del §2 del Plan de Trabajo y de la Estrategia son los de `6bb7757`, comprobados con `sha256sum -c SHA256SUMS`: 17/17; el resto de la tabla sigue en las versiones de la última pasada completa hasta la regeneración de #175.

## Regeneración (modo B) — 6 de diciembre de 2026 (#175)

Motivo: la pasada de fuentes del Sprint 2 (`acompas-fuentes#16`, `6bb7757`) dejó sin compilar cuatro documentos —Arquitectura del Sistema v0.11, Casos de Uso v0.8, Modelo E/R v0.11 y Wireframes MVP v0.7—, y el Documento Operativo Sprint 2 v0.5 cambió la planificación entera. La #175 compila las cinco fuentes y, además, los ADR-019 a ADR-028, que el arnés citaba solo hasta ADR-018. Es la primera pasada que regenera las nueve piezas a la vez desde el 13 de noviembre.

### Fuentes e instantáneas

| Fuente | Versión | SHA-256 |
|---|---|---|
| Arquitectura del Sistema | v0.11 | `b43a1673270e9f58cbe3be5d391184ca87d34ed7ea8032bbda9257d940c5aa41` |
| Documento Operativo Sprint 2 | v0.5 | `19a7fbf8d9caae2d5f51d9fd84287a18a1b2ebf303bbaf6a2d22e4d450d52494` |
| Casos de Uso | v0.8 | `e39f2015b2c0df6fdeb05f1a9adcf03890d4aed9e65e08dd0f5d170420b0e093` |
| Modelo E/R | v0.11 | `7259b159aa7f6c405e80aaf66dca3c42dfee64383bda003edee7380183f37e95` |
| Wireframes MVP | v0.7 | `163a0bbec8acc1327a1e8d4f3c2374151346c5767c916eeed00b802e8d6acfb0` |

Instantánea de `acompas-fuentes`: `6bb7757` (1 de diciembre de 2026), comprobada con `sha256sum -c SHA256SUMS`: 17/17. `docs/adr/` está en `200bb2e` (ADR-001 a ADR-028) y `docs/aco/` en `e564afd` (35 fichas).

### Piezas actualizadas

| Pieza | Regenerada | Motivo (cruce con el MANIFIESTO §4) | Cambios principales |
|---|---|---|---|
| 01-PRODUCTO | Sí | Casos de Uso v0.8; ADR-028 | UC-08: clasificador previo, duda a favor del paciente, fallo que no bloquea y conversación sin documento desde el Sprint 3, solo con clasificador y topes; la columna «Fase» deja de estar abierta para el clasificador, que queda en ACO-042 |
| 02-DOMINIO | Sí | Modelo E/R v0.11; ADR-021 a ADR-028 | Veinte entidades; `MOTIVO_SOLICITUD` y `MOTIVO_RESOLUCION` como catálogos cerrados; `AUDITORIA` sin `detalle` y con `ocurrido_en`, más `AUDITORIA_RETENCION`; `hash_texto_anonimizado` y `posiciones_validas`; `[MARCA_USUARIO]`; clasificador; secuencia de borrado corregida |
| 03-REGLAS | Sí | Arquitectura v0.11 §2, §11 y §13; ADR-021 a ADR-028 | R-62 (sin textos libres y catálogos de motivos), R-63 (marca del Nivel 3), R-64 (clasificador), R-65 (auditoría) y R-66 (derecho al olvido); R-04, R-11, R-33, R-49 y R-54 ajustadas; nueve cuestiones de la Arquitectura §16 salen de la lista |
| 04-INTERFAZ | Sí | Wireframes v0.7; ADR-021, ADR-023 y ADR-027 | Pantallas 8, 9 y 10 con selectores de lista cerrada y etiquetas redactadas para el paciente; formatos de entrada de la pantalla 3; `[MARCA_USUARIO]` en la pantalla 4 y revisión como puerta |
| 05-DISEÑO | Sí | Arquitectura v0.11 §4, §8 y §13; ADR-021 a ADR-028 | Clasificador dentro del gateway y operación de conversación que clasifica; catálogos de motivos como componente; auditoría y olvido con dos tablas y copias a 30 días; OCR con PaddleOCR como sustituto y umbral de 0,60; entornos `ensayo` y `demo` |
| 06-SEMILLA | Sí | ADR-021 | `MOTIVO_SOLICITUD` y `MOTIVO_RESOLUCION` nacen sin filas; los valores los fija la ficha de UC-23/UC-24 |
| 07-INTERCAMBIO | Sí | Modelo E/R v0.11; ADR-021, ADR-022, ADR-024 a ADR-027 | Motivos como clave foránea, no texto libre; `AUDITORIA` y `AUDITORIA_RETENCION`; hash y posiciones del texto canónico; secuencia de borrado de doce pasos, con auditoría anonimizada y copias que rotan |
| 08-PLAN | Sí | Documento Operativo Sprint 2 v0.5 §5, §6, §8, §9, §11 a §13 | Capacidad recalculada por días laborables (≈330 h, techo ≈264 h) y carga de ≈200 h (76 %); matriz cerrada de veinte filas, con ACO-033 a ACO-047 y ACO-053 a ACO-057; dependencias de ADR; recorte; fuera del sprint; estado de las fichas del Sprint 2 |
| 09-TESTS | Sí | 03-REGLAS (R-62 a R-66) | T-47 (selectores de motivo), T-48 (clasificador), T-49 (marca), T-50 (auditoría) y T-51 (olvido); T-04 y T-10 ajustadas; trazabilidad inversa |
| MANIFIESTO | Sí | Estrategia §3 y §4.2 | Versiones, hashes e instantánea de las cinco fuentes; ADR y fichas del commit; cuestiones abiertas y detenciones |
| `AGENTS.md` | No | Sus fuentes (Plan de Trabajo §4, §8, §9 y §10; Estrategia §3 y §4.1) no cambian | — |

### Cuestiones que se cierran y cuestiones nuevas

Se cierran por las fuentes nuevas: el sprint del clasificador (§16 nº 1; ADR-028), el diseño del derecho al olvido (§16 nº 3; ADR-025), el modelo del registro de auditoría (§16 nº 4; ADR-024), el modelo de datos definitivo (§16 nº 5; ADR-022), la confianza del OCR y los umbrales (§16 nº 9; ADR-023), el diseño del Nivel 3 (§16 nº 10; ADR-027), el entorno de desarrollo (§16 nº 11; ADR-026), el motor de OCR definitivo (§16 nº 15; ADR-023), la contratación del VPS (§16 nº 17; ADR-026), la semántica de `posicion_inicio` y `posicion_fin` (ADR-022), los campos de texto libre de la solicitud de desbloqueo (ADR-021), los formatos de entrada (ADR-023), el registro del documento retenido en el Sprint 1 (T-10; ADR-024) y la matriz abierta del Sprint 2 (v0.5).

Quedan nuevas o reformuladas: el valor concreto de los dos catálogos de motivos; el ámbito del principio «sin textos libres» (historial y «Anotar»); el momento en que se rellena `hash_texto_anonimizado`; la comprobación de si existe un requisito legal de retención distinto de seis meses; T-47 mientras no exista la ficha de UC-23/UC-24; el plan B y la fecha de la demo; y el diseño preparatorio del RAG. Las siete cuestiones que la Arquitectura §16 conserva (2, 6, 8, 12, 13, 14 y 16) siguen abiertas.

### Hallazgos

- **El Documento Operativo Sprint 2 v0.5 §9 sigue citando `docs/seguimientos.md`.** El Plan de Trabajo v0.16 lo sustituyó por `docs/seguimientos/`, con un fichero por PR, y la CI ejecuta `scripts/seguimientos.py --check`. Prevalece el Plan de Trabajo: 08-PLAN compila el directorio y R-59 no cambia. Se anota como fila del registro.
- **La matriz v0.5 mantiene «ficha por ampliar» para ACO-034.** La ficha existe desde #188 y sus criterios se confirmaron en #208. 08-PLAN cita solo la dependencia (ADR-020) y no repite la nota. Se anota como fila del registro.
- **ADR-020 conserva dos referencias caducadas.** Dice que ADR-019 está «pendiente de redactar» y que #159 está «pendiente de número», y las dos cosas dejaron de ser ciertas el 18 de noviembre. Un ADR aprobado no se edita; se anota como fila del registro, que remite al mismo hueco que la de ADR-015.
- **El wireframe 4 y UC-05 conservan etiquetas que la Arquitectura no usa.** El wireframe escribe `[SANITARIO_1]` y UC-05, `[MÉDICO_1]`; la Arquitectura §4 fija `[SANITARIO_n]`. 04-INTERFAZ ya resolvía la discrepancia a favor de la Arquitectura y la v0.7 no la cambia. Sin efecto en las reglas.
- **ADR-022 deja fuera el formato de entrada del Sprint 1** y **ADR-023 lo fija**: no hay contradicción, pero la cuestión de PD-07 que arrastraba el arnés se cierra con ADR-023 y desaparece de 04 y 07.
- **La secuencia de borrado del Modelo E/R v0.10 contradecía a ADR-024.** El paso 9 borraba `AUDITORIA`; la v0.11 la anonimiza y ADR-025 ratifica la corrección. Las filas del registro de seguimientos que citaban la secuencia vieja se cierran con esta PR.

### Verificación

- `python3 scripts/indice.py --check` y `python3 scripts/seguimientos.py --check`: sin errores.
- `sha256sum -c SHA256SUMS` en `~/projects/acompas-fuentes`: 17/17.
- Los SHA-256 del §2 del MANIFIESTO son los de `6bb7757`; las versiones que no cambian (Plan de Proyecto v0.22, Plan de Trabajo v0.16, Documento Operativo Sprint 1 v0.7 y Estrategia v0.11) conservan su hash.
- Cambian las nueve piezas, `MANIFIESTO.md`, `INFORME-GENERACION.md` y las filas del registro de seguimientos que esta pasada arregla. `AGENTS.md`, `docs/adr/`, `docs/aco/` y el código no cambian.

## Regeneración (modo B) — 14 de diciembre de 2026 (#254), cerrada el 15 de diciembre

Motivo: la decisión conjunta #254 (12 de diciembre de 2026, con la enmienda del 14 que devuelve ACO-039 al sprint) cambia el alcance de la demo del 21 —interna, en local y con documentos sintéticos—, traspasa siete ACO al Sprint 3 y fija el cierre del Sprint 2 el 23 de diciembre. El Documento Operativo Sprint 2 pasa a v0.6 y esta pasada lo compila, junto con ADR-030 y ADR-032, aprobados el 14 de diciembre; la revisión del 15 de diciembre cierra las cifras de carga, el estado de ACO-039 y ACO-041 y el de ADR-032, y la v0.6 entra en `main` de `acompas-fuentes` con la PR #17 (`15d1b3c`). No es una pasada completa: solo se regeneran las piezas que dependen de la planificación del sprint —01, 08 y 09—, porque el cambio no toca reglas de negocio, datos ni contratos.

### Fuentes e instantáneas

| Fuente | Versión | SHA-256 |
|---|---|---|
| Documento Operativo Sprint 2 | v0.6 | `810c22c80ef31906b483aa4474f9452b2743f9eceba321a3a41de488223bc789` |

Instantánea de `acompas-fuentes`: `6bb7757` para las dieciséis fuentes que no cambian y `15d1b3c` para el Documento Operativo Sprint 2 v0.6 (squash de la PR #17 en `main`, 15 de diciembre), con `sha256sum -c SHA256SUMS`: 17/17. `docs/adr/` está en `e664889` (ADR-001 a ADR-030 y ADR-032; ADR-031 y ADR-033 siguen en revisión) y `docs/aco/` en `aa2c512` (39 fichas).

### Piezas actualizadas

| Pieza | Regenerada | Motivo (cruce con el MANIFIESTO §4) | Cambios principales |
|---|---|---|---|
| 01-PRODUCTO | Sí | Documento Operativo Sprint 2 v0.6 §13 | Nota de discrepancia abierta: el Plan de Proyecto §4 mantiene la Demo ACANPAN 1 con documentos reales y plan B, y el Documento Operativo registra la demo del 21 interna y con sintéticos y no decide nada sobre ACANPAN |
| 08-PLAN | Sí | Documento Operativo Sprint 2 v0.6 §5, §6, §8, §9, §13 y §14; ADR-030; ADR-032 | Ventana al 23 de diciembre y capacidad ≈293 h (techo ≈235 h); matriz de trece filas, con siete ACO traspasados al Sprint 3, ACO-039 con el BUILD en revisión y ACO-041 mergeado el 14 de diciembre; carga de 45–60 h hechas y 38–52 h por hacer (34–46 de Miguel y 4–6 de Luis); ACO-056 sin 053, 054 ni 055 y ACO-036 con ACO-043; tabla de ADR con ADR-029 a ADR-033 y ADR-032 aprobado el 14 de diciembre; recorte; demo del 21; D-07 no cumplido |
| 09-TESTS | Sí | Documento Operativo Sprint 2 v0.6 §14 | D-07 se cierra no cumplido en el Sprint 2 y ACO-033 pasa al Sprint 3; T-32 actualizada |
| MANIFIESTO | Sí | Estrategia §3 y §4.2 | Versiones, hashes e instantánea; ADR y fichas del commit; cuestiones abiertas y detenciones |
| 02 a 07 y `AGENTS.md` | No | El cambio es de planificación y no altera reglas de negocio, datos ni contratos | — |

### Cuestiones que se cierran y cuestiones nuevas

Se cierran el plan B de la demo (#254 lo descarta) y la fecha de la demo (el 21 de diciembre). Queda nueva la demo con ACANPAN —si habrá, cuándo y en qué formato— y en la fecha de esta pasada siguen abiertas ADR-033 (#258), que bloquea ACO-043, y ADR-031 (#247); se aprueban el 16 de diciembre (actualización del 17). El diseño preparatorio del RAG queda como discrepancia abierta con la Arquitectura para la planificación del Sprint 3.

### Hallazgos

- **El Plan de Proyecto §4 sigue describiendo la Demo ACANPAN 1 con documentos reales y plan B.** El Documento Operativo Sprint 2 v0.6 §13 registra que la demo del 21 es interna y con sintéticos y que no hay decisión sobre una demo con ACANPAN. Esta pasada no modifica el Plan de Proyecto; 01-PRODUCTO y 08-PLAN recogen la discrepancia. Se anota como fila del registro.
- **ACO-036 conserva «Pendiente de re-aprobación en #237» en su encabezado**, y la PR #237 se mergeó el 14 de diciembre. La ficha no se toca en esta pasada; se anota como fila del registro.
- **ADR-029, ADR-030 y ADR-032 no constan en el registro del Plan de Trabajo §9**, que llega a ADR-028; la pasada de fuentes pendiente es #248. Se anota como fila del registro.
- **ADR-032, aprobado el 14 de diciembre, mantiene dos frases que atan ACO-056 a ACO-054** contra #254 §3 y admite `Report-Only` en local o ensayo sin precisar el sentido con la demo local del 21; se anotan como filas del registro.

### Verificación

- `python3 scripts/indice.py --check` y `python3 scripts/seguimientos.py --check`: sin errores.
- `sha256sum -c SHA256SUMS` en `~/projects/acompas-fuentes` sobre `main`: 17/17; el hash de la v0.6 es `810c22c8…` (commit `15d1b3c`).
- Los SHA-256 del §2 del MANIFIESTO: el del Documento Operativo Sprint 2 es el de la v0.6; los demás conservan el de `6bb7757`.
- Cambian 01, 08, 09, `MANIFIESTO.md`, `INFORME-GENERACION.md`, `docs/aco/sprints.toml`, `docs/indice.md` y las filas de seguimientos. `AGENTS.md`, `docs/adr/`, las fichas de `docs/aco/` y el código no cambian.

### Actualización de la regeneración (modo B) — 17 de diciembre de 2026 (#254)

Se actualiza la pasada con `main` de `acompas`: ADR-031 (#247) y ADR-033 (#258) se aprueban el 16 de diciembre y se compilan como aprobados (08-PLAN: fuentes de ADR-021 a ADR-033, tabla de ADR y dependencias; ACO-043 deja de esperar a ADR-033); ACO-039 (#259) se mergeó el 16 de diciembre y pasa a «hecho» en `docs/aco/sprints.toml`, ACO-057 (#231) se mergeó el 16 con su ficha confirmada y ACO-043 (#263) se mergeó el 17 con su ficha. La tabla de fichas pasa 057 a «criterios confirmados» y 039 a «criterios propuestos (#259)». El conflicto de `docs/aco/sprints.toml` se resuelve dejando ACO-043 en «en curso» y el de `docs/indice.md` regenerando con `scripts/indice.py`. `docs/adr/` queda en `2bf7d9c` (ADR-001 a ADR-033) y la instantánea de `docs/aco/` en `2bf7d9c` (39 fichas); `main` en `1e9b552` añade ACO-043 al índice vivo.

#### Hallazgos

- **El Documento Operativo Sprint 2 v0.6 §6 cita ADR-033 y ADR-031 «en revisión» y ACO-039 con el BUILD «en revisión».** ADR-031 y ADR-033 se aprobaron el 16 de diciembre (#247, #258) y el BUILD de ACO-039 se mergeó el 16 (#259); el arnés ya los da por aprobados y mergeados. Se anota como fila del registro; la fuente se corrige en la próxima pasada.

#### Verificación

- `python3 scripts/indice.py --check` y `python3 scripts/seguimientos.py --check`: sin errores.
- La instantánea de `acompas-fuentes` no cambia: `15d1b3c` para el Documento Operativo Sprint 2 v0.6 y `6bb7757` para las demás fuentes; `sha256sum -c SHA256SUMS`: 17/17.
