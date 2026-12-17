from dataclasses import dataclass

import threading

from .analyzer import build_analyzer
from .confidence import document_confidence
from .config import load_settings
from .detection import detect_entities
from .models import (
    REASON_EMPTY_TEXT,
    REASON_LOW_CONFIDENCE,
    AnonymizationResult,
    AnonymizationStatus,
)
from .policy import select_findings
from .replacement import (
    count_entities,
    label_details,
    locate_labels,
    substitute,
)


@dataclass(frozen=True)
class LabelMention:
    """Mención de una etiqueta en el texto canónico (uso interno ACO-043)."""

    tipo_entidad: str
    etiqueta: str
    numero: int
    posicion_inicio: int
    posicion_fin: int


@dataclass(frozen=True)
class DetailedAnonymization:
    """Resultado del contrato y las etiquetas internas con sus posiciones."""

    result: AnonymizationResult
    etiquetas: tuple[LabelMention, ...] = ()


class AnonymizationService:
    """Servicio de anonimización de ACOMPAS.

    Aplica la detección de ACO-022, la política y los umbrales de ACO-023, y
    devuelve el texto anonimizado o el motivo por el que el documento no pasa.
    No persiste el original ni el resultado retenido y no registra contenido.
    """

    def __init__(self, analyzer=None, settings_loader=load_settings):
        self._analyzer = analyzer
        self._settings_loader = settings_loader
        # Dos peticiones simultáneas no pueden construir el modelo dos veces:
        # son dos analyzers en memoria y minutos de carga (#119).
        self._analyzer_lock = threading.Lock()

    @property
    def analyzer(self):
        if self._analyzer is None:
            with self._analyzer_lock:
                if self._analyzer is None:
                    self._analyzer = build_analyzer()
        return self._analyzer

    def anonymize(self, text: str) -> AnonymizationResult:
        return self.anonymize_detailed(text).result

    def anonymize_detailed(self, text: str) -> DetailedAnonymization:
        """Devuelve el contrato y, si se valida, las etiquetas con posiciones.

        `AnonymizationResult` no cambia: las etiquetas viven aquí para que
        ACO-043 las guarde sin tocar el contrato HTTP de ACO-024/035.
        """
        if not text or not text.strip():
            return DetailedAnonymization(
                result=AnonymizationResult(
                    status=AnonymizationStatus.ILEGIBLE,
                    confidence=None,
                    anonymized_text=None,
                    entities_count={},
                    reason=REASON_EMPTY_TEXT,
                )
            )

        settings = self._settings_loader()
        detections = detect_entities(text, self.analyzer)
        findings = select_findings(text, detections, settings)
        confidence = document_confidence(text, findings, self.analyzer)

        if confidence < settings.document_threshold:
            return DetailedAnonymization(
                result=AnonymizationResult(
                    status=AnonymizationStatus.RETENIDO,
                    confidence=confidence,
                    anonymized_text=None,
                    entities_count={},
                    reason=REASON_LOW_CONFIDENCE,
                )
            )

        details = label_details(text, findings)
        labels = [label for label, _entity_type, _number in details]
        positions = locate_labels(findings, labels)
        mentions = tuple(
            LabelMention(
                tipo_entidad=entity_type,
                etiqueta=label,
                numero=number,
                posicion_inicio=start,
                posicion_fin=end,
            )
            for (label, entity_type, number), (start, end) in zip(
                details, positions
            )
        )
        return DetailedAnonymization(
            result=AnonymizationResult(
                status=AnonymizationStatus.VALIDADO,
                confidence=confidence,
                anonymized_text=substitute(text, findings, labels),
                entities_count=count_entities(findings),
            ),
            etiquetas=mentions,
        )
