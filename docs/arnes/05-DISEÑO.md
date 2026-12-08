# 05 — DISEÑO

> Pieza del arnés de ACOMPAS. Es una capa derivada: no decide, no es fuente de verdad y se regenera, no se edita a mano. Ante cualquier conflicto prevalece la fuente oficial. Las versiones exactas de las fuentes constan en `docs/arnes/MANIFIESTO.md`.

## Objetivo y alcance

Traduce la Arquitectura del Sistema a módulos con responsabilidades y fronteras implementables. El agente **no elige** patrones ni tecnologías: usa los que aquí se indican, y lo que no esté indicado es una cuestión abierta o requiere ADR (03-REGLAS R-32, R-38, R-40).

## Qué no contiene

- Contratos concretos entre módulos (formatos, endpoints): están en 07-INTERCAMBIO.
- Estructura de ficheros del repositorio: la fija cada Ficha ACO (ver 08-PLAN).
- Infraestructura de producción (VPS), que queda fuera del Sprint 1.

## Fuentes

- **Normativas:** Arquitectura del Sistema (§3, §4, §5, §6, §7, §8, §9, §10, §11, §13, §14, §16); Plan de Proyecto (§2); ADR-001, ADR-003, ADR-004, ADR-005, ADR-006, ADR-007, ADR-009, ADR-010, ADR-011, ADR-012, ADR-013, ADR-014, ADR-015, ADR-016, ADR-017, ADR-018, ADR-019, ADR-020, ADR-021, ADR-022, ADR-023, ADR-024, ADR-025, ADR-026, ADR-027 y ADR-028.
- **Derivadas:** Wireframes MVP (componentes de interfaz); Modelo E/R (persistencia).

## 1. Stack (cerrado)

*(Arquitectura §10; Plan de Proyecto §2)*

| Capa | Tecnología |
|---|---|
| Backend | Python + FastAPI |
| ORM y migraciones | SQLAlchemy + Alembic |
| Base de datos | PostgreSQL + pgvector (única) |
| Almacenamiento de objetos | **Por decidir** (PostgreSQL o volumen cifrado; Garage o SeaweedFS si hace falta API S3). Nunca MinIO. *(Arquitectura §16 nº 2)* |
| LLM | Claude API (Anthropic), siempre a través del LLM gateway, con el clasificador de intención dentro del gateway *(ADR-028)* |
| Anonimización | Microsoft Presidio |
| OCR | Tesseract local; PaddleOCR si no cumple la medición, y docTR solo si PaddleOCR tampoco (S2). *(ADR-023)* |
| Orquestación LLM y RAG | LlamaIndex |
| Embeddings | sentence-transformers, en local |
| Frontend | React |
| Autenticación | Keycloak self-hosted (OAuth2/OIDC, JWT, 2FA) |
| Entorno de desarrollo | Docker Compose en local; nadie depende del VPS (Arquitectura §13; ADR-026) |
| Servidor de pruebas | VPS europeo con dos proyectos Compose, `ensayo` y `demo`, en la misma instancia; proxy Caddy; producción en instancia propia cuando exista *(ADR-026)* |

## 2. Módulos y responsabilidades

| Módulo | Responsabilidad | No hace | Fuente |
|---|---|---|---|
| **Identidad (Keycloak)** | Autenticación OIDC con 2FA; emite el JWT; custodia la correspondencia email↔UUID; resuelve o crea el UUID solo para emails autorizados. El rol por defecto del realm no incluye `offline_access`, y la configuración posterior a la importación (`defaultRole`, perfil de email) se aplica con los scripts y se verifica con `check-realm.sh`. | No lo sustituye ningún sistema paralelo. ACOMPAS no guarda credenciales. No emite refresh tokens offline. | ADR-001, ADR-011, ADR-016, ADR-017, ADR-018; Arquitectura §11 |
| **Backend API (FastAPI)** | Valida el JWT en cada petición protegida y aplica la autorización por rol y por propiedad del recurso; expone las APIs internas; comprueba la lista blanca contra `EMAILS_AUTORIZADOS` en cada petición y responde 403 genérico si el email no está. | No almacena el email del paciente. La lista no se devuelve por ningún endpoint ni se escribe en logs. | ADR-011, ADR-009, ADR-017; Arquitectura §3 |
| **Frontend (React)** | Login, layout, cliente de API centralizado con autenticación, subida de documento, conversación con disclaimer. | No accede a la API key del LLM ni llama al LLM directamente. | Arquitectura §3, §11; Wireframes |
| **Anonimización** | Pipeline: extracción de texto (`docx`/`.txt` o OCR local de PDF, JPG y PNG; si no se extrae texto o la confianza media del OCR queda por debajo de 0,60, el documento es ilegible y no se procesa) → Presidio Analyzer (detección de las categorías garantizadas y sin garantía) → asignación de rol por contexto y propagación entre las menciones del mismo nombre dentro del documento (R-53) → validación automática con dos umbrales configurables: el de hallazgo descarta el ruido y el de documento decide si se carga o se retiene → Presidio Anonymizer (etiquetas numeradas por documento, por rol cuando se puede determinar y genérica de persona si no) → Nivel 3: el paciente revisa el texto ya anonimizado y cada tramo que marca se sustituye por `[MARCA_USUARIO]` y desaparece del texto guardado (R-63). El original solo existe en memoria o en un volumen efímero. Del documento retenido solo queda un registro en `AUDITORIA_RETENCION`, sin contenido ni nombre del fichero. | No persiste el original ni el resultado anonimizado de un documento retenido, no guarda valores originales, no deja el nombre del fichero original en logs ni temporales y no llama a Claude API. | ADR-003, ADR-005, ADR-012, ADR-013, ADR-014, ADR-022, ADR-023, ADR-027; Arquitectura §4, §11 |
| **LLM gateway** | Punto de paso obligatorio de toda llamada a Claude API. Mide tokens, aplica el modelo de crédito y ejecuta el clasificador de intención antes de la llamada principal: `en_ambito`/`fuera_de_ambito`, duda a favor del paciente, fallo que no bloquea y respuesta fija si la pregunta queda fuera. Ofrece una operación de conversación que clasifica dentro; `complete()` queda como vía interna. Lee la clave de la configuración segura del backend, con la lista de variables permitidas y los controles de R-54. | No hay llamadas a Claude API al margen del gateway. La conversación no puede saltarse el clasificador. | ADR-006, ADR-015, ADR-028; Arquitectura §8 |
| **Catálogos de motivos** | `MOTIVO_SOLICITUD` y `MOTIVO_RESOLUCION` son dos catálogos cerrados y separados; la solicitud guarda claves foráneas, no texto libre. Los valores los fija la ficha de UC-23/UC-24. | No hay campos de texto libre en la solicitud ni en la resolución. | ADR-021; Arquitectura §2, §8, §11 |
| **Conversación** | Construye el contexto con el documento anonimizado del paciente (y, en sprints posteriores, el historial y el RAG), usa el prompt de sistema restringido y devuelve la respuesta con su origen y el disclaimer. | No recibe nunca el documento original. | Arquitectura §3, §6, §11 |
| **Persistencia (PostgreSQL + pgvector)** | Datos estructurados (Modelo E/R) y vectores del RAG, con trazabilidad hacia su fuente. | No hay una segunda base de datos. | ADR-007; Arquitectura §9 |
| **RAG** *(Fase 1.5; preparación en S2)* | Ingesta periódica de PubMed Central (cron), embeddings locales, índice HNSW en pgvector, curaduría por oncólogos, cita de fragmentos. | Ningún contenido del paciente sale para vectorizarse. | Arquitectura §5 |
| **Resumen y preferencias** *(S5)* | Genera el resumen aplicando PREFERENCIA_RESUMEN como reglas obligatorias; comprueba automáticamente que lo ocultado no aparece. | No edita el texto generado. | Arquitectura §7 |
| **Auditoría y derecho al olvido** *(S2)* | Registro de operaciones sensibles en dos tablas (`AUDITORIA` y `AUDITORIA_RETENCION`), con lista cerrada de eventos, sin texto libre y con seis meses de retención; la aplicación solo inserta y las funciones de purga y anonimización tienen privilegio propio. Borrado completo y verificable de los datos vivos por UUID, incluido Keycloak; `AUDITORIA` se anonimiza, no se borra; las copias rotan y la supresión las alcanza en 30 días. | No borra la auditoría; no toca las copias en la operación de borrado; no registra contenido, nombre de fichero ni texto libre. | Arquitectura §11; ADR-001, ADR-024, ADR-025, ADR-026 |

## 3. Implantación del Sprint 1

*(Arquitectura §14, fila S1)*

- **Pista A:** conversación básica. Claude responde sobre un informe oncológico sintético. El alcance del LLM gateway en el Sprint 1 está abierto (ver Cuestiones abiertas y 08-PLAN).
- **Pista B:** Nivel 1: Presidio básico, etiquetado automático y validación automática con umbral de hallazgo y umbral de documento. Qué se anonimiza y el tratamiento del documento retenido e ilegible están en 03-REGLAS (R-13, R-44…R-50).
- **Pista C:** Keycloak con 2FA y OAuth2/OIDC; JWT en todas las peticiones; registro validado contra la lista blanca. El realm se entrega con `defaultRole` explícito y sin `offline_access` en el rol por defecto; tras cada importación limpia se ejecuta `scripts/apply-realm-config.sh` y se comprueba con `scripts/check-realm.sh`. En local y demo la lista blanca vive en `EMAILS_AUTORIZADOS` (`.env`), como excepción temporal a ADR-009; la tabla `EMAIL_AUTORIZADO` vuelve en el Sprint 2. *(ADR-016, ADR-017, ADR-018)*
- Persistencia del modelo de datos UUID, derecho al olvido y auditoría: Sprint 2.

Las áreas de trabajo y los responsables no son decisiones de diseño: se consultan en 08-PLAN.

## Cuestiones abiertas

| Cuestión | Fuente |
|---|---|
| Almacenamiento de objetos y del documento anonimizado (si hace falta y con qué tecnología) | Arquitectura §16 nº 2; ADR-010; ADR-026 |
| Encaje mínimo y alcance del LLM gateway en el Sprint 1 | Arquitectura §16 nº 12; ACO-027 |
| Modelo de Claude y política de versiones | Arquitectura §16 nº 13 |
| Calendario y corpus del RAG en S3–S4 | Arquitectura §16 nº 6 |
| Modelo de embeddings, chunking e índice. La dimensión de 768 es provisional. | Arquitectura §16 nº 14; ADR-007 (Fuera de esta decisión) |
| Regla de cálculo del crédito y topes | Arquitectura §16 nº 16 |
| Comprobación de que el documento es de tipo clínico antes de procesarlo | Arquitectura §16 nº 8 |
| Valores concretos de `MOTIVO_SOLICITUD` y `MOTIVO_RESOLUCION`: los fija la ficha de UC-23/UC-24. | ADR-021 |
| Flujo OIDC concreto, clientes y realm; claims y expiración del JWT | ADR-011 (Fuera de esta decisión) |
