# ADR-030 — El texto anonimizado se guarda en PostgreSQL, en la fila del documento

Estado: aprobado

Sustituido por: —

Origen: Issue #241, decisión conjunta abierta el 7 de diciembre de 2026 con una propuesta de volumen de ficheros y resuelta el 8 al aceptar la objeción de Luis al soporte. Cierra la cuestión 2 de la Arquitectura del Sistema §16 («Alternativa de almacenamiento de objetos»), que el arnés recoge como «tecnología de `ruta_almacen`». Desbloquea ACO-043 y, detrás, ACO-044 y ACO-046, además del cierre de ACO-036; ACO-045 pasa al Sprint 3 (#254). El plazo de 48 h vencía el 9 de diciembre; la aceptación no espera al vencimiento y este ADR recoge la versión acordada.

Relacionados: ADR-005 (el original no se persiste), ADR-007 (PostgreSQL es la única base de datos), ADR-010 (retirada de MinIO), ADR-022 (texto canónico, posiciones y hash), ADR-024 (registro de auditoría), ADR-025 (derecho al olvido), ADR-026 (VPS, entornos, copias y acceso), ADR-027 (Nivel 3); ACO-036, ACO-038, ACO-040, ACO-043, ACO-044, ACO-045, ACO-046 y ACO-054; #138, #161, #241 y #254.

## Contexto

ADR-022 §2 ancla las posiciones de `ETIQUETA_ANONIMIZACION` al **texto canónico del documento anonimizado** y §4 exige guardarlo de forma estable, con su hash, porque una segunda extracción puede dar otro texto e invalidar todas las posiciones. Lo que ADR-022 no decidió es **dónde** se guarda: su §2 lo sitúa en `DOCUMENTO.ruta_almacen` sin decidir la tecnología, su «Fuera de esta decisión» remite el «almacenamiento de objetos» a la Arquitectura §16 nº 2 y a ADR-010, y el arnés recoge la cuestión como abierta.

Cuatro decisiones aprobadas esperaban a esta:

- **ADR-026 §7** deja «dónde se guarda y con qué tecnología» el anonimizado para §16 nº 2, y coloca el de la demo en un volumen efímero que se borra con el entorno.
- **ADR-024 §5** admite que la operación y el evento de auditoría compartan transacción, pero exceptúa el borrado del documento anonimizado mientras su almacenamiento siga abierto.
- **ADR-025 §5** verifica que el «artefacto almacenado del anonimizado» está ausente «sea cual sea el soporte, que sigue sin decidirse».
- **ADR-027 §11** remite también a §16 nº 2 el dónde se guarda el anonimizado, al hablar de la copia que puede contener el dato escapado.

La issue #241 propuso un **volumen de ficheros**: un fichero por documento nombrado por el UUID del documento, escritura en temporal con sincronización y renombrado, un trabajo que busca ficheros sin fila y una alerta de ocupación del volumen. En la revisión, Luis objetó el punto 1 y propuso guardar el texto **en PostgreSQL, en la propia fila `DOCUMENTO`**. La objeción se aceptó el 8 de diciembre.

Los hechos que inclinan la decisión:

- **El tamaño no justifica un segundo sistema.** El texto está limitado a 30.000 caracteres por documento (ACO-024, P2; ACO-030, P7) y #138 fija 3 documentos por paciente. Aun en el peor caso UTF-8 son unos cientos de KB por paciente; en el uso normal, menos de 100 KB. PostgreSQL lo absorbe sin problema.
- **La base ya guarda texto ligado al paciente.** `MENSAJE.contenido` y `FRAGMENTO_RAG.contenido` son `TEXT` en PostgreSQL. El volumen sería la excepción, no la regla.
- **El borrado transaccional es una ventaja real.** Texto, fila, etiquetas, hash y evento de auditoría pueden confirmarse juntos (ADR-024 §5), sin huérfanos ni orden fichero/fila. Es lo que ADR-025 verifica.
- **Menos piezas.** Desaparecen la escritura atómica en disco, el trabajo de huérfanos y el segundo volumen que vigilar; el hash y `posiciones_validas` se quedan.
- **El coste de la opción PostgreSQL estaba sobrestimado.** ACO-040 es agnóstico al soporte —su ficha verifica la ausencia «sea cual sea el soporte»— y ACO-043 no tenía ficha, así que no había nada que reescribir. Queda una migración pequeña y actualizar el modelo y los tests que creó ACO-038.

## Decisión

**1. Soporte: PostgreSQL, en la fila del documento.** El texto canónico del anonimizado se guarda en `DOCUMENTO.texto_anonimizado`, una columna `TEXT NOT NULL`, en la misma fila del documento. `ruta_almacen` se retira en la migración de ACO-043. No hay volumen de ficheros, ni ruta, ni fichero por documento.

**2. Qué se guarda.** El texto canónico de ADR-022 §2: la representación textual del documento anonimizado sobre la que se anclan las posiciones, sin normalización Unicode posterior. No es el documento original, que no se persiste (ADR-005, ADR-012), ni una copia nueva: es el mismo texto que el paciente revisa y marca en el Nivel 3 (ADR-027). Se guarda una fila por documento y no hay identificador del paciente en ninguna ruta, porque no hay ruta.

**3. Escritura y sobrescritura.** El texto, su hash `hash_texto_anonimizado` y las posiciones se escriben en la misma transacción al crear la fila. Cuando el Nivel 3 sustituye un tramo (ADR-027), el texto y el hash se actualizan en la misma transacción y las posiciones se trasladan a las coordenadas del texto nuevo (ADR-022 §3). Si el hash no coincide, `posiciones_validas` pasa a falso, las marcas del paciente se descartan y el documento no se usa; no se reprocesa el texto guardado (ADR-022 §4).

**4. Borrado.** El texto se borra con la fila `DOCUMENTO`, en la misma transacción que el evento de auditoría (ADR-024 §5), que deja de tener aquí su excepción. No hay orden fichero/fila, ni trabajo de huérfanos, ni un segundo sistema que coordinar. La verificación de ADR-025 §5 pasa a ser «cero filas en `DOCUMENTO`»: la comprobación separada del «artefacto almacenado del anonimizado» queda cubierta por la fila y no se busca un fichero que ya no existe. La secuencia de borrado de ADR-025 se mantiene en lo demás: las etiquetas antes que el documento y el evento con el resultado real.

**5. Copias y cifrado.** El texto queda cubierto por las copias de la base de datos (ADR-026 §8: diarias, fuera del servidor, retención rotatoria de 30 días) y por el cifrado en reposo del disco del VPS (ACO-054; R-11). La operación de borrado no toca las copias: rotan solas, y la supresión las alcanza en 30 días como máximo, que es lo que se le puede decir al paciente. La garantía de «al marcar se sobrescribe sin conservar versiones» (ADR-027 §11) es **lógica, no física**: PostgreSQL puede conservar la versión anterior en tuplas muertas, WAL y copias hasta el VACUUM y la rotación. Este ADR no promete borrado físico inmediato; el disco cifrado y la rotación acotan la exposición.

**6. Entornos.** El entorno `ensayo` persiste su base con datos sintéticos (ADR-008) y se da de baja con sus volúmenes antes de la demo (ADR-026 §4); el texto, que vive en esa base, se va con ellos. La `demo` se levanta con la base vacía; la del 21 es local (#254) y se da de baja con sus volúmenes. Si algún día la demo usa documentos reales, se aplican las salvaguardas de ADR-008 y se da de baja de la misma forma, con sus volúmenes.

**7. Sin componentes nuevos.** No se añade una segunda base de datos (ADR-007) ni almacenamiento de objetos (ADR-010): el único artefacto que podía pedirlo era el texto anonimizado. El texto vive en la misma PostgreSQL que el resto del modelo.

**8. Delegación a ACO-043.** ACO-043 decide los detalles de la migración y la estrategia de carga de las consultas que no necesitan el texto (columnas explícitas o `deferred`). No puede cambiar el soporte, la forma —una columna en `DOCUMENTO`—, el cifrado ni el borrado transaccional. ACO-054 garantiza el cifrado y las copias del disco de la base.

**9. Relación con ADR-022, ADR-024, ADR-025, ADR-026 y ADR-027.** Este ADR **no sustituye** ninguno: cierra lo que dejaron abierto. Actualiza la referencia de ADR-022 §2 a `ruta_almacen` —el texto canónico se guarda ahora en `DOCUMENTO.texto_anonimizado`—, la excepción de ADR-024 §5 al borrado transaccional, la comprobación del artefacto de ADR-025 §5, la disposición de ADR-026 §7 para la demo y el remate de ADR-027 §11 sobre dónde se guarda. No se editan los ficheros aprobados: queda dicho aquí qué frase cambia.

## Alternativas consideradas

- **Volumen de ficheros (la propuesta original).** Descartada. Exige escritura atómica con temporal y renombrado, un trabajo de huérfanos, una alerta de un segundo volumen y un orden de borrado entre dos sistemas; para unos cientos de KB por paciente no compensa.
- **Almacenamiento de objetos (Garage o SeaweedFS).** Descartada. Añade un componente y una API S3 que nadie necesita (ADR-010).
- **Guardar el documento original y anonimizar al vuelo.** Descartada. El original no se persiste (ADR-005, ADR-012).
- **Regenerar el texto cuando haga falta.** Descartada. Una segunda extracción puede dar otro texto e invalidar todas las posiciones (ADR-022 §4).
- **Guardar el texto en el repositorio o en la imagen del contenedor.** Descartada. Son datos de paciente y no pueden viajar con el código.
- **Tabla 1:1 separada.** No se toma: la columna en `DOCUMENTO` es la forma de este ADR, y la carga selectiva se resuelve sin separar la tabla.

## Consecuencias

- **ACO-043** añade la migración: `texto_anonimizado TEXT NOT NULL` y retirada de `ruta_almacen`. No hay datos reales que migrar (ADR-008) y los datos sintéticos locales se pueden volver a sembrar. Actualiza el modelo SQLAlchemy, el comentario de `EtiquetaAnonimizacion`, los tests que creó ACO-038 y los repositorios de lectura y escritura.
- **ACO-040** borra el texto con la fila; la comprobación del artefacto es la comprobación de la fila.
- **ACO-036** lee y sobrescribe `DOCUMENTO.texto_anonimizado`; la traducción de posiciones no cambia.
- **ACO-038** no se reabre: su esquema se ajusta con la migración de ACO-043 y sus tests se actualizan allí.
- **La próxima versión del Modelo E/R (v0.12)** retira `ruta_almacen`, añade `texto_anonimizado` y ajusta la nota de `ETIQUETA_ANONIMIZACION` y la secuencia de borrado; `hash_texto_anonimizado` y `posiciones_validas` se mantienen.
- **La Arquitectura §16 nº 2 se cierra:** no hay almacenamiento de objetos y el texto anonimizado va en PostgreSQL.
- **El arnés** (`02-DOMINIO`, `03-REGLAS`, `05-DISEÑO`, `07-INTERCAMBIO`) se regenera después de las fuentes; la cuestión abierta «Almacenamiento del documento anonimizado (tecnología de `ruta_almacen`)» desaparece.
- **El Plan de Trabajo §9** incorpora la fila de ADR-030 en el registro; la tabla de la v0.16 llega a ADR-028.
- **La demo del lunes 21** pasa por ACO-043 (#254): la columna `texto_anonimizado` y la migración que fija este ADR forman parte de su cadena.

## Fuera de esta decisión

- El ciclo de vida, el límite de documentos y la retención (#138; ACO-043).
- Las copias de seguridad, su proveedor y su retención (ADR-026; ACO-054).
- El cifrado concreto del VPS, sus claves y su operación (ACO-054).
- El marcado del Nivel 3 y la sustitución del tramo (ADR-027).
- El modelo del registro de auditoría (ADR-024).
- Qué se conserva del documento original (ADR-005, ADR-012).
- La migración concreta y la carga de las consultas: ACO-043, dentro de la delegación del punto 8.
- La ficha de ACO-043 y su estimación: su PR.

## Documentos afectados

En `acompas-fuentes`, por encargo y en este orden:

1. **Modelo E/R (v0.12):** en `DOCUMENTO`, retirar `ruta_almacen` y añadir `texto_anonimizado` `TEXT` **NOT NULL**; en la nota de `ETIQUETA_ANONIMIZACION`, cambiar «el texto canónico… que guarda `DOCUMENTO.ruta_almacen`» por `DOCUMENTO.texto_anonimizado`; en la secuencia de borrado del §4, quitar el «artefacto almacenado» del paso 3. Conservar `hash_texto_anonimizado` y `posiciones_validas`.
2. **Arquitectura del Sistema, §16 nº 2:** retirar la cuestión 2 de la lista de abiertas (pasa a resuelta por ADR-030, como ya se hizo con las demás) y retirar su fila; el resto de la numeración no se toca.
3. **Plan de Trabajo, §9:** incorporar ADR-030 al registro de ADR.
4. **Arnés 02, 03, 05 y 07 y su manifiesto:** regenerar, una vez actualizadas las fuentes anteriores.

En `acompas`:

5. **ACO-043:** la migración, el modelo, los repositorios y los tests.
6. **ACO-038:** los tests y comentarios que usan `ruta_almacen` se actualizan en ACO-043.
7. **ACO-040:** su ficha cambia la redacción de la comprobación —«el artefacto almacenado ausente» por «cero filas en `DOCUMENTO`»— y retira que el soporte «sigue abierto»; el criterio no cambia. Va en la PR de ACO-040, antes de su BUILD.
