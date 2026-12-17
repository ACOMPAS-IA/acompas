"""Dobles y utilidades sintéticas de los tests de ACO-043."""

from __future__ import annotations

import hashlib
import uuid
from types import SimpleNamespace

from app.services.anonymization import AnonymizationService
from app.services.anonymization.config import load_settings
from app.services.extraction import ExtractionResult

PDF_BYTES = b"%PDF-1.7\n" + b"0" * 512
TEXT = "Paciente: Rosario Albendea Quintanar. DNI: 12345678Z."
NAME = "Rosario Albendea Quintanar"
DNI = "12345678Z"


class FakeAnalyzer:
    def __init__(self, results=()):
        self.results = list(results)
        self.calls = 0

    def analyze(self, text, language, entities):
        self.calls += 1
        return self.results


class FakeExtractor:
    def __init__(self, result=None, error=None):
        self.result = result or ExtractionResult(text=TEXT)
        self.error = error
        self.calls = 0

    def extract(self, data):
        self.calls += 1
        if self.error is not None:
            raise self.error
        return self.result


def detection(entity_type, text: str, fragment: str, score: float = 1.0, start=None):
    position = text.index(fragment) if start is None else start
    return SimpleNamespace(
        entity_type=entity_type,
        start=position,
        end=position + len(fragment),
        score=score,
    )


def service_with(text: str, results, settings_loader=load_settings):
    analyzer = FakeAnalyzer([detection(*item) for item in results])
    return (
        AnonymizationService(analyzer=analyzer, settings_loader=settings_loader),
        analyzer,
    )


def standard_service(text: str = TEXT):
    """Servicio con un paciente y un DNI detectados en ``text``."""
    return service_with(
        text,
        [
            ("PACIENTE", text, NAME),
            ("ES_DNI", text, DNI),
        ],
    )


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def install(extractor=None, service=None):
    from app.api.anonymization import (
        get_anonymization_service,
        get_document_extractor,
    )
    from app.main import app

    if extractor is not None:
        app.dependency_overrides[get_document_extractor] = lambda: extractor
    if service is not None:
        app.dependency_overrides[get_anonymization_service] = lambda: service
    return extractor


def auth_as(user_id: uuid.UUID, email: str = "paciente@example.com"):
    from app.api.auth import get_current_user
    from app.main import app
    from app.services.auth import Principal

    app.dependency_overrides[get_current_user] = lambda: Principal(
        user_id=user_id,
        email=email,
        roles=frozenset({"paciente"}),
    )
