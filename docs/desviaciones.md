# Registro de desviaciones

> Registro que pide la decisión conjunta #144 (punto D). Una fila por sprint.
> Se rellena al cerrar el sprint, no durante: los valores intermedios son
> planificación, no desviación.

## Qué mide

| Columna | De dónde sale |
| --- | --- |
| Estimado | Suma de las estimaciones de la matriz operativa del Documento Operativo del sprint. Es esfuerzo total estimado, no consumo semanal. |
| Entregado al cierre | Suma de las estimaciones de los ACO que el Documento Operativo marca como entregados al cerrar. Los traspasados al sprint siguiente no cuentan. |
| Fin previsto | Fecha de cierre que fija el Documento Operativo al planificar el sprint. |
| Fin real | Fecha del acta de cierre del sprint. |
| Causa | Una frase: qué impidió cumplir lo estimado. Si no hay desviación, «—». |

Las dos cifras de horas se escriben en la misma unidad y con la misma fuente: si
el Documento Operativo cambia una estimación durante el sprint, la fila recoge
la vigente al cerrar y lo dice en la causa.

## Tabla

| Sprint | Estimado | Entregado al cierre | Fin previsto | Fin real | Causa |
| --- | --- | --- | --- | --- | --- |
| S1 | ≈143 h (Miguel ≈109 h, Luis ≈34 h) | ≈135–137 h: todo salvo ACO-033 (6–8 h en la matriz del S1), traspasado al S2 | 27 oct 2026 | 9 nov 2026 (demo); cierre registrado el 12 nov | Hito movido del 27-oct al 9-nov. El desglose por causas —montaje que no se repite, dependencias externas, tiempo de revisión y falta de tiempo— es la revisión del Sprint 1 de #144 (E), que no consta hecha: esta fila no la sustituye. ACO-033 no llegó: depende de `torch` en CPU y de los modelos horneados (#63, #117), con excepción autorizada en #137. La resta usa su estimación del S1; la del S2, que no cambia la fila, es 12–16 h. |
| S2 | 83–112 h (trece filas de la matriz del DO Sprint 2 v0.6) | 83–112 h: los trece ACO de la matriz, entregados | 23 dic 2026 | 23 dic 2026 (demo); cierre registrado el 28 dic 2026 | Sin desviación en horas: los trece ACO se entregaron dentro de la estimación. El acta se registra cinco días después del cierre previsto y la demo se celebró el 23 con ACANPAN como espectador, frente a la demo interna del 21 que fijaba el DO v0.6. |

## Qué no es este registro

- No es el control de cambios de los documentos: eso vive en cada documento.
- No sustituye a la regla de recorte de #144 ni a la revisión de mitad de
  sprint (#168): recoge el resultado, no la decisión.
- No registra cambios de alcance. Un ACO que entra o sale de un sprint es una
  decisión conjunta (Plan de Trabajo §8) y se resuelve en su Issue.
