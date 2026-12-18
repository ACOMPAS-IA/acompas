"""Guardado y lectura del documento anonimizado (ACO-043).

El módulo conserva el texto canónico en `DOCUMENTO`, sus etiquetas en
`ETIQUETA_ANONIMIZACION`, aplica el límite de tres por paciente y escribe la
auditoría en la misma transacción. No guarda el original ni registra
contenido. ACO-044 añade el nombre legible y la consulta de los documentos
validados que usa la conversación.
"""

from .service import (
    MAX_DOCUMENTOS,
    DocumentoDuplicadoError,
    LimiteDocumentosError,
    PacienteInactivoError,
    cargar_documentos_validados,
    guardar_documento,
    nombre_generico,
    obtener_documento,
)

__all__ = [
    "MAX_DOCUMENTOS",
    "DocumentoDuplicadoError",
    "LimiteDocumentosError",
    "PacienteInactivoError",
    "cargar_documentos_validados",
    "guardar_documento",
    "nombre_generico",
    "obtener_documento",
]
