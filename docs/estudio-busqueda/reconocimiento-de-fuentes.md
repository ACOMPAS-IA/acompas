# Reconocimiento de fuentes — estudio de búsqueda

> Documento de trabajo del estudio. No es una fuente del proyecto ni un ACO.
> Dueña: Candela. Se convierte en el espacio del estudio cuando tenga ficha, o
> se archiva si el estudio no sale.

## 1. Pregunta de muestra

**Pregunta:** ¿Cómo se mide la toxicidad hematológica en los ensayos de
inmunoterapia?

**Consulta traducida a términos de búsqueda:**
`hematologic toxicity immunotherapy trials measurement`

Esta pregunta es únicamente un ejemplo común para comparar cómo responden las
tres APIs ante una misma búsqueda; no fija la pregunta ni el alcance final
del estudio de búsqueda.

## 2. Método

- **Fecha de ejecución:** 18 de diciembre de 2026.
- **Herramienta:** `curl` y `python3` ejecutados en local desde Ubuntu (WSL2).
- **Acceso:** sin API key, sin correo y sin registro en ninguna de las tres
  fuentes.
- **Procedimiento:** se revisó la documentación oficial de cada API para
  localizar endpoints, límites y términos de uso; se ejecutó la consulta en
  las tres fuentes, se anotó el recuento total y se extrajeron los cinco
  primeros resultados.
- **Comprobación:** se verificaron los identificadores (PMID/DOI) abriendo los
  resultados de cada fuente en el navegador para confirmar que los artículos 
  existen y que los datos coinciden.

## 3. Análisis por fuente

### 3.1. PubMed (NCBI E-utilities)

- **Documentación oficial:** https://www.ncbi.nlm.nih.gov/books/NBK25497/
- **¿Necesita clave o registro?** No es obligatorio para uso básico. Sin
  clave queda limitado por IP; si se bloquea una IP por incumplir la
  política de uso, es obligatorio registrar los parámetros `tool` y `email`
  con NCBI para recuperar el acceso.
- **Límite / cuota:** 3 peticiones por segundo por IP sin API key (10 por
  segundo con API key gratuita). NCBI recomienda ejecutar trabajos grandes en
  fin de semana o entre las 21:00 y las 5:00 (hora del Este de EE. UU.).
  Si se supera el límite devuelve `{"error":"API rate limit exceeded",...}`.
  Fuente: https://www.ncbi.nlm.nih.gov/books/NBK25497/
- **Metadatos devueltos:** `esearch` devuelve el recuento total y la lista de
  PMIDs; para obtener título, fecha de publicación y otros metadatos básicos
  hay que hacer una segunda llamada a `esummary` con esos PMIDs.
- **Licencia / términos:** el software que use E-utilities debe mostrar de
  forma visible el aviso de exención de responsabilidad y copyright de NCBI
  (https://www.ncbi.nlm.nih.gov/About/disclaimer.html). Los resúmenes
  (*abstracts*) pueden estar protegidos por derechos de autor; reproducirlos,
  redistribuirlos o usarlos comercialmente exige respetar las condiciones del
  titular. Para minería masiva, NCBI recomienda descargar la copia local en
  https://www.nlm.nih.gov/databases/download/pubmed_medline.html.
- **Consultas ejecutadas:**
  - `curl -s "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi?db=pubmed&term=hematologic+toxicity+immunotherapy+trials+measurement&retmode=json&retmax=5"`
  - `curl -s "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esummary.fcgi?db=pubmed&id=43152909,43140905,43047468,43044994,43032499&retmode=json"`
- **Recuento (`esearchresult.count`):** **300** (18/12/2026).
- **Cinco resultados de muestra:**
  1. *First-Line PD-1/PD-L1 Inhibitors Plus Chemotherapy for Advanced
     HER2-Negative Gastric and Gastroesophageal Junction Adenocarcinoma: A
     Systematic Review and Meta Analysis of Phase III Randomized Trials.*
     (2026 Dec 8) — PMID: `43152909`
  2. *Dasatinib-based induction and blinatumomab + TKI
     consolidation/maintenance for BCR::ABL1 (+) ALL: BLISSPhALL study
     results.* (2027 Jan) — PMID: `43140905`
  3. *Toxicity reporting that travels: a resource-adaptive framework for
     pediatric solid tumors.* (2026) — PMID: `43047468`
  4. *Biomarkers and molecular determinants of T-cell engager response,
     resistance and toxicity.* (2027 Jan) — PMID: `43044994`
  5. *Early-line immunotherapy in multiple myeloma: reshaping the treatment
     paradigm.* (2026) — PMID: `43032499`

Nota: las fechas corresponden al campo pubdate devuelto por esummary (colección
electrónica / eCollection). Por ejemplo, el PMID 43140905 aparece como 2027 Jan 
aunque su publicación online fue el 2026 Sep 29.

### 3.2. Europe PMC

- **Documentación oficial:** https://europepmc.org/RestfulWebService
- **¿Necesita clave o registro?** No especificado en la página de resumen
  oficial; las consultas ejecutadas funcionaron sin registro ni clave.
- **Límite / cuota:** no especificado en la página de resumen oficial
  consultada (https://europepmc.org/RestfulWebService). Pendiente de revisar
  en la *Web Service Reference Guide* 
  (https://europepmc.org/docs/EBI_Europe_PMC_Web_Service_Reference.pdf) si
  se plantea descarga masiva.
- **Metadatos devueltos:** más de 33 millones de publicaciones según la
  página de la API (10,2 M texto completo y 6,5 M acceso abierto), y más de
  49,5 millones de artículos según la página de ayuda de búsqueda 
  (https://europepmc.org/Help), buscando tanto en *abstracts* como en texto
  completo. Permite filtrar por ensayos clínicos, *preprints* o secciones 
  (*Methods*, *Figures*). Una cita incluye título, lista de autores, revista,
  fecha de publicación, DOI, PMID y PMCID; el subconjunto *Open Access* ofrece
  además texto completo en XML. Devuelve `hitCount` y metadatos en una sola 
  llamada (XML, JSON y Dublin Core en `search`). 
- **Licencia / términos:** el material está protegido por derechos de autor
  (copyright) y su uso se rige por la licencia individual de cada artículo.
  La descarga masiva solo está permitida a través de los servicios OAI,
  REST, SOAP y FTP, no desde el sitio web principal. Fuentes:
  https://europepmc.org/Copyright, https://europepmc.org/Help (sección
  «Copyright restrictions on the use of material») y
  https://europepmc.org/developers.
- **Consulta ejecutada:**
  - `curl -s "https://www.ebi.ac.uk/europepmc/webservices/rest/search?query=hematologic+toxicity+immunotherapy+trials+measurement&format=json&pageSize=5"`
- **Recuento (`hitCount`):** **3606** (18/12/2026).
- **Cinco resultados de muestra:**
  1. *Prognostic scores and biomarkers in hematologic malignancies: current
     evidence and future perspectives.* (2026) — PMID: `42966861` | DOI:
     `10.1186/s40364-026-01033-8`
  2. *Beyond Survival: Measuring Treatment Tolerability with
     Patient-Reported Outcomes in the Lymphoma Immunotherapy Era.* (2026) —
     PMID: `42565955` | DOI: `10.1007/s11899-026-00786-1`
  3. *Bioengineered cell therapies for pediatric solid tumors: unmet needs
     and a measurement-integrated approach.* (2026) — PMID: `42665002` |
     DOI: `10.1088/2516-1091/aea045`
  4. *Fasting During Chemotherapy and Hematologic, Metabolic, and Quality of
     Life Outcomes: A Systematic Review and Meta-Analysis.* (2026) — PMID:
     `43030308` | DOI: `10.3390/nu18213681`
  5. *Efficacy and safety of immunotherapy in pediatric malignant brain
     tumors: a systematic review and exploratory meta-analysis.* (2026) —
     PMID: `42856915` | DOI: `10.3389/fonc.2026.1932372`

### 3.3. OpenAlex

- **Documentación oficial:** https://docs.openalex.org/
- **¿Necesita clave o registro?** No es obligatorio para consultas básicas.
  Sin clave el presupuesto es compartido por IP/red (IPv4 o IPv6 `/64`) y la
  paginación por cursor requiere clave gratuita; sin ella solo funciona la
  primera página (más de 10.000 resultados exige cursor). Fuente:
  https://help.openalex.org/api/authentication/
- **Límite / cuota:** 10 peticiones por segundo por IP y $0,10/día sin clave;
  30 peticiones por segundo y $1/día con clave gratuita. Las búsquedas con
  más de 5 operadores booleanos, filtros de más de 10 valores (`|`) o
  búsqueda semántica tienen límites más estrictos (1–2 req/s). Las cuentas
  nuevas gastan su primer dólar a un ritmo máximo de $0,10 cada 5 minutos.
  Fuentes: https://help.openalex.org/api/authentication/ y
  https://help.openalex.org/access/pricing/
- **Metadatos devueltos:** título, año, DOI, licencia a nivel de ubicación
  (`primary_location` y `locations`) y otros metadatos bibliográficos en una
  sola llamada.
- **Licencia / términos:** los datos propios de OpenAlex se publican bajo
  licencia **CC0** (dominio público, reutilizable incluso con fines
  comerciales) — fuente: https://help.openalex.org/access/pricing/. Las
  copias en acceso abierto de cada artículo mantienen la licencia de su
  editorial o repositorio (14 licencias reconocidas, como `cc-by`,
  `cc-by-sa`, `cc-by-nd`, `cc-by-nc`, `public-domain`, `other-oa`...) —
  fuente: https://help.openalex.org/data/licenses/.
- **Consulta ejecutada:**
  - `curl -s "https://api.openalex.org/works?search=hematologic+toxicity+immunotherapy+trials+measurement&per-page=5"`
- **Recuento (`meta.count`):** **20001** (18/12/2026).
- **Cinco resultados de muestra:**
  1. *Mechanisms of Cardiovascular Toxicities Associated With
     Immunotherapies* (2021) — DOI: `10.1161/circresaha.120.315894`
  2. *Hematologic effects of immunotherapy with lymphokine-activated killer
     cells and recombinant interleukin-2 in cancer patients* (1987) — DOI:
     `10.1182/blood.v69.6.1654.1654`
  3. *Endocrine Toxicity of Cancer Immunotherapy Targeting Immune
     Checkpoints* (2018) — DOI: `10.1210/er.2018-00006`
  4. *Immunotherapy in Hematologic Malignancies: Emerging Therapies and
     Novel Approaches* (2020) — DOI: `10.3390/ijms21218000`
  5. *Therapeutic Advances in Immunotherapies for Hematological
     Malignancies* (2022) — DOI: `10.3390/ijms231911526`

## 4. Tabla comparativa

| Fuente | ¿Clave obligatoria? | Límite sin clave | Metadatos en una llamada | Licencia de metadatos | Recuento (18/12/2026) |
| --- | --- | --- | --- | --- | --- |
| **PubMed** | No | 3 req/s por IP | No (`esearch` + `esummary`) | Disclaimer NCBI; abstracts sujetos a copyright | 300 |
| **Europe PMC** | No (en pruebas) | No especificado en resumen | Sí (`hitCount` + metadatos; XML en OA) | Copyright; uso según licencia de cada artículo (descarga masiva vía OAI/REST/SOAP/FTP) | 3606 |
| **OpenAlex** | No (básico) | 10 req/s por IP ($0,10/día) | Sí (`meta.count` + metadatos) | CC0 (datos propios); obra según editorial | 20001 |

**Nota sobre la diferencia de recuentos:** las tres fuentes devuelven cifras
muy distintas (`300`, `3606` y `20001`) para exactamente la misma consulta.
PubMed es la más acotada (literatura biomédica indexada en su catálogo),
Europe PMC busca tanto en *abstracts* como en texto completo (incluyendo
*preprints* y otras fuentes), y OpenAlex indexa un catálogo multidisciplinar
más amplio que incluye publicaciones antiguas (como el resultado de 1987).

## 5. Qué no responde este reconocimiento

- **Cobertura real y exhaustividad:** no se ha comprobado qué porcentaje de
  los artículos clave sobre toxicidad hematológica en inmunoterapia aparece
  en cada fuente.
- **Calidad y relevancia de los resultados:** al usar palabras sueltas sin
  comillas ni filtros de relevancia, las tres APIs devuelven resultados
  genéricos o tangenciales (por ejemplo, toxicidad cardiovascular, endocrina
  o ayuno durante quimioterapia).
- **Sesgos:** no se ha evaluado el sesgo temporal (en PubMed aparecen fechas
  futuras `2027 Jan` por publicación anticipada, mientras que OpenAlex incluye
  artículos de 1987), de tipo de estudio ni de acceso abierto.
- **Idioma:** la consulta se lanzó únicamente en inglés; no se ha probado
  cómo responden las tres fuentes ante términos en español.
- **Duplicados entre fuentes:** no se ha medido cuántos de los 300 resultados
  de PubMed se solapan con Europe PMC u OpenAlex.
- **Límite de peticiones pendiente en Europe PMC:** falta confirmar la cuota
  oficial de peticiones en la *Web Service Reference Guide*
  (https://europepmc.org/docs/EBI_Europe_PMC_Web_Service_Reference.pdf).

## 6. Preguntas que la ficha tendrá que contestar

1. **Qué se busca:** qué consultas exactas (términos MeSH, comillas, filtros
   de sección o tipo de estudio) se usarán para reducir el ruido de la
   búsqueda simple.
2. **Para qué:** si las fuentes servirán únicamente para montar la muestra
   fija del estudio de recuperación o también para una actualización
   periódica futura.
3. **Qué entra y qué no:** qué criterios de inclusión/exclusión aplicaremos
   (rango de años, idioma, solo subconjunto *Open Access* con licencias
   reutilizables como CC0/CC-BY, exclusión de *preprints* o actas).
4. **Qué se hace con los resultados:** si se elegirá una sola fuente
   principal o se combinarán varias deduplicando por DOI/PMID; si se
   indexarán resúmenes o texto completo en XML (por ejemplo, de Europe PMC);
   y si el proyecto registrará una API key gratuita (en PubMed u OpenAlex)
   para evitar límites compartidos por IP.
