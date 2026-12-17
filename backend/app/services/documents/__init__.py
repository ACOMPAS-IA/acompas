"""Guardado y lectura del documento anonimizado (ACO-043).

El módulo conserva el texto canónico en `DOCUMENTO`, sus etiquetas en
`ETIQUETA_ANONIMIZACION`, aplica el límite de tres por paciente y escribe la
auditoría en la misma transacción. No guarda el original ni registra
contenido.
"""

from .service import (
    MAX_DOCUMENTOS,
    DocumentoDuplicadoError,
    LimiteDocumentosError,
    PacienteInactivoError,
    guardar_documento,
    obtener_documento,
)

__all__ = [
    "MAX_DOCUMENTOS",
    "DocumentoDuplicadoError",
    "LimiteDocumentosError",
    "PacienteInactivoError",
    "guardar_documento",
    "obtener_documento",
]
