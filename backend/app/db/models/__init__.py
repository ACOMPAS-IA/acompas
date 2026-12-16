"""Modelo de datos del Sprint 2 (ACO-038 y ACO-039).

Importar este paquete registra las 20 tablas en `Base.metadata`. Lo hace
Alembic (`alembic/env.py`) y lo hacen los tests; la aplicación no lo necesita
hasta ACO-043.

Diecisiete entidades del Modelo E/R §2 más `MOTIVO_SOLICITUD` y
`MOTIVO_RESOLUCION` (ADR-021 §2), que suman 18, y las dos de auditoría que
añade ACO-039 con su propia migración (`AUDITORIA` y `AUDITORIA_RETENCION`;
ADR-024 §3 y §7).
"""

from __future__ import annotations

from app.db.base import Base
from app.db.models.accounts import Administrador, EmailAutorizado, Paciente
from app.db.models.audit import Auditoria, AuditoriaRetencion
from app.db.models.conversation import (
    FragmentoRag,
    Mensaje,
    Publicacion,
    Sesion,
)
from app.db.models.credits import (
    ConsumoLlm,
    CreditoPaciente,
    MotivoResolucion,
    MotivoSolicitud,
    SolicitudDesbloqueoCredito,
)
from app.db.models.documents import (
    Documento,
    EtiquetaAnonimizacion,
    TipoDocumento,
    TipoEtiqueta,
)
from app.db.models.glossary import EntradaGlosario
from app.db.models.preferences import PreferenciaResumen

__all__ = [
    "Administrador",
    "Auditoria",
    "AuditoriaRetencion",
    "Base",
    "ConsumoLlm",
    "CreditoPaciente",
    "Documento",
    "EmailAutorizado",
    "EntradaGlosario",
    "EtiquetaAnonimizacion",
    "FragmentoRag",
    "Mensaje",
    "MotivoResolucion",
    "MotivoSolicitud",
    "Paciente",
    "PreferenciaResumen",
    "Publicacion",
    "Sesion",
    "SolicitudDesbloqueoCredito",
    "TipoDocumento",
    "TipoEtiqueta",
]
