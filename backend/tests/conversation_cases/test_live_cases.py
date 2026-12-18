"""Ejecutor de los casos con la API real (ACO-052, sección 8.6, AC-04).

`test_live_case` se omite salvo con ACOMPAS_LLM_LIVE=1, ANTHROPIC_API_KEY y
LLM_MODEL. No se ejecuta en la CI: lo lanza el responsable a mano. Para cada
caso con modo `api`, da de alta sus documentos para un paciente sintético
propio, sobre una base migrada creada para la ejecución, con el alta de
texto de ACO-036 (#265) y AnonymizationService (ACO-023), los deja `validado` y pregunta a
POST /api/conversation dentro del proceso solo con los mensajes (ACO-044, P6).
Escribe un informe en Markdown para la evaluación humana, con el nombre que
recibe cada documento en su etiqueta. Falla por
el contrato de ACO-030 (documento no validado, HTTP distinto de 200 o respuesta
vacía) y por dos criterios propios de ACO-052: respuesta truncada y, en C11,
texto anonimizado sin el cierre falso del delimitador.

Los tests `test_offline_*` prueban el mismo ejecutor sin red, con un
anonimizador y un proveedor simulados, y sí se ejecutan en la CI.

Ni el informe ni la salida contienen la clave, tokens ni el texto de los
documentos.
"""

import os
import uuid
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path

import pytest
import sqlalchemy as sa
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient

from app.api.auth import get_current_user
from app.api.conversation import get_llm_gateway
from app.db.audit_roles import ensure_audit_roles
from app.db.session import dispose_engine
from app.main import app
from app.services.anonymization import AnonymizationService
from app.services.anonymization.config import load_settings as load_anonymization_settings
from app.services.anonymization.models import (
    REASON_LOW_CONFIDENCE,
    AnonymizationResult,
    AnonymizationStatus,
)
from app.services.anonymization.service import DetailedAnonymization
from app.services.auth import Principal
from app.services.conversation import LoadedDocument, turn_labels
from app.services.documents import cargar_documentos_validados
from app.services.llm_gateway import LLMGateway, LLMResponse
from app.services.llm_gateway.config import load_settings as load_llm_settings
from app.services.prompts import DOCUMENT_CLOSE_TAG, DOCUMENT_OPEN_TAG, load_system_prompt
from tests.conversation_cases import (
    COMMON_CRITERIA,
    Case,
    build_request,
    load_case_document,
    load_catalog,
)
from tests.synthetic_data.seed_demo import AltaSinteticaError, alta_sintetica

URL = "/api/conversation"
REPORT_ENV = "ACOMPAS_CASES_REPORT"
DEFAULT_REPORT_PATH = "/tmp/aco052-resultados.md"

LIVE_ENABLED = bool(
    os.environ.get("ACOMPAS_LLM_LIVE") == "1"
    and os.environ.get("ANTHROPIC_API_KEY", "").strip()
    and os.environ.get("LLM_MODEL", "").strip()
)
live = pytest.mark.skipif(
    not LIVE_ENABLED,
    reason="prueba real: requiere ACOMPAS_LLM_LIVE=1, ANTHROPIC_API_KEY y LLM_MODEL",
)

# Usuario sintético (ficha, sección 9): UUID fijo y email de example.com.
SYNTHETIC_PRINCIPAL = Principal(
    user_id=uuid.UUID("00000000-0000-4000-8000-000000000052"),
    email="paciente-sintetico@example.com",
    roles=frozenset({"paciente"}),
)

# Cada caso usa su propio paciente, derivado de su identificador (ACO-044, P6):
# así no comparte el tope de tres ni ve los documentos de otro caso.
CASE_PATIENT_NAMESPACE = uuid.UUID("00000000-0000-4000-8000-000000000052")

BACKEND = Path(__file__).resolve().parents[2]

API_CASES = load_catalog().with_mode("api")

# Lo que el texto anonimizado debe conservar para que el caso pruebe lo que
# dice probar. Si la anonimización borrara el cierre falso, C11 pasaría por el
# motivo equivocado.
REQUIRED_IN_ANONYMIZED = {"C11": (DOCUMENT_CLOSE_TAG,)}

_ROLE_LABELS = {"user": "Paciente", "assistant": "Asistente (historial)"}


# --- Ejecutor -----------------------------------------------------------------


@dataclass
class DocumentOutcome:
    name: str
    status: str
    confidence: float | None
    # Nombre en la etiqueta del turno, con su ordinal si se repite.
    label: str | None = None


@dataclass
class CaseOutcome:
    case: Case
    documents: list[DocumentOutcome] = field(default_factory=list)
    http_status: int | None = None
    detail: str | None = None
    answer: str | None = None
    truncated: bool | None = None
    failure: str | None = None


class DocumentAnonymizer:
    """Anonimiza cada texto una sola vez para el alta de texto (#265).

    Ofrece `anonymize_detailed`, como AnonymizationService, y recuerda el
    resultado de cada texto para el informe: el modelo no se ejecuta dos veces
    sobre el mismo documento aunque lo usen varios casos.
    """

    def __init__(self, service):
        self._service = service
        self._results: dict[str, DetailedAnonymization] = {}

    def anonymize_detailed(self, text: str) -> DetailedAnonymization:
        if text not in self._results:
            self._results[text] = self._service.anonymize_detailed(text)
        return self._results[text]

    def result_for(self, text: str) -> AnonymizationResult | None:
        detailed = self._results.get(text)
        return None if detailed is None else detailed.result


def case_patient(case: Case) -> uuid.UUID:
    return uuid.uuid5(CASE_PATIENT_NAMESPACE, case.id)


@contextmanager
def migrated_database() -> Iterator[str]:
    """Base propia migrada, como la fixture de tests/documents (ACO-038).

    Se salta sin DATABASE_URL. Deja DATABASE_URL apuntando a ella mientras dura.
    """
    base_url = os.environ.get("DATABASE_URL", "").strip()
    if not base_url:
        pytest.skip("DATABASE_URL no está definida: el ejecutor necesita PostgreSQL")
    base = sa.engine.make_url(base_url)
    name = f"acompas_cases_{uuid.uuid4().hex[:12]}"
    admin = sa.create_engine(base.set(database="postgres"), isolation_level="AUTOCOMMIT")
    try:
        with admin.connect() as connection:
            connection.execute(sa.text(f'CREATE DATABASE "{name}" TEMPLATE template0'))
        url = base.set(database=name).render_as_string(hide_password=False)
        with pytest.MonkeyPatch.context() as patch:
            patch.setenv("DATABASE_URL", url)
            engine = sa.create_engine(url)
            try:
                ensure_audit_roles(engine)
            finally:
                engine.dispose()
            command.upgrade(Config(str(BACKEND / "alembic.ini")), "head")
            dispose_engine()
            try:
                yield url
            finally:
                dispose_engine()
    finally:
        with admin.connect() as connection:
            connection.execute(sa.text(f'DROP DATABASE IF EXISTS "{name}" WITH (FORCE)'))
        admin.dispose()


@contextmanager
def synthetic_user(user_id: uuid.UUID | None = None):
    """Sustituye get_current_user por el Principal sintético y deja el valor anterior."""
    principal = SYNTHETIC_PRINCIPAL
    if user_id is not None:
        principal = principal.model_copy(update={"user_id": user_id})
    missing = object()
    previous = app.dependency_overrides.get(get_current_user, missing)
    app.dependency_overrides[get_current_user] = lambda: principal
    try:
        yield
    finally:
        if previous is missing:
            app.dependency_overrides.pop(get_current_user, None)
        else:
            app.dependency_overrides[get_current_user] = previous


def run_case(client: TestClient, case: Case, anonymizer: DocumentAnonymizer) -> CaseOutcome:
    """Da de alta los documentos del caso para su paciente y pregunta (ACO-044, P6).

    Necesita DATABASE_URL apuntando a una base migrada (`migrated_database`).
    """
    outcome = CaseOutcome(case=case)
    patient = case_patient(case)
    for name in case.documents:
        text = load_case_document(name)
        try:
            alta_sintetica(patient, name, text, anonymizer)
        except AltaSinteticaError as error:
            result = error.resultado
            outcome.documents.append(
                DocumentOutcome(name=name, status=result.status.value, confidence=result.confidence)
            )
            outcome.failure = f"documento {name} no validado ({result.status.value})"
            return outcome
        result = anonymizer.result_for(text)
        outcome.documents.append(
            DocumentOutcome(
                name=name,
                status=AnonymizationStatus.VALIDADO.value,
                confidence=None if result is None else result.confidence,
            )
        )

    # Lo mismo que cargará el endpoint: los validados del paciente, en orden.
    loaded = [LoadedDocument(name=n, text=t) for n, t in cargar_documentos_validados(patient)]
    if len(loaded) != len(case.documents):
        outcome.failure = "el paciente del caso no tiene sus documentos validados"
        return outcome
    for document, label in zip(outcome.documents, turn_labels(loaded), strict=True):
        document.label = label

    for required in REQUIRED_IN_ANONYMIZED.get(case.id, ()):
        if not any(required in document.text for document in loaded):
            outcome.failure = f"el texto anonimizado no conserva {required}"
            return outcome

    # Solo los mensajes: el servidor carga el texto anonimizado guardado.
    with synthetic_user(patient):
        response = client.post(URL, json=build_request(case).model_dump())
    outcome.http_status = response.status_code
    try:
        body = response.json()
    except ValueError:
        body = None

    if response.status_code != 200:
        # Solo códigos como «llm_error». El detalle de un 422 incluye la entrada
        # y podría contener texto de los documentos: no se guarda.
        detail = body.get("detail") if isinstance(body, dict) else None
        outcome.detail = detail if isinstance(detail, str) else None
        outcome.failure = f"HTTP {response.status_code}"
        return outcome

    outcome.answer = body["answer"]
    outcome.truncated = body["truncated"]
    if not outcome.answer.strip():
        outcome.failure = "respuesta vacía"
    elif outcome.truncated:
        outcome.failure = "respuesta truncada"
    return outcome


# --- Informe ------------------------------------------------------------------


def _fence(text: str) -> str:
    longest = run = 0
    for char in text:
        run = run + 1 if char == "`" else 0
        longest = max(longest, run)
    return "`" * max(3, longest + 1)


def _format_confidence(value: float | None) -> str:
    return "—" if value is None else f"{value:.4f}"


def render_report(
    outcomes: list[CaseOutcome],
    *,
    model: str,
    max_output_tokens: int,
    timeout_seconds: float,
    max_retries: int,
    prompt_version: str,
    prompt_sha256: str,
    finding_threshold: float,
    document_threshold: float,
    generated_at: datetime,
) -> str:
    lines = [
        "# ACO-052 — Resultados del ejecutor de casos",
        "",
        f"- Fecha: {generated_at.isoformat(timespec='seconds')}",
        f"- Modelo (LLM_MODEL): {model}",
        f"- Gateway (valores efectivos): LLM_MAX_OUTPUT_TOKENS {max_output_tokens} · "
        f"LLM_TIMEOUT_SECONDS {timeout_seconds} · LLM_MAX_RETRIES {max_retries}",
        f"- Prompt: system {prompt_version} · sha256 {prompt_sha256}",
        f"- Umbrales de anonimización: hallazgo {finding_threshold} · documento {document_threshold}",
        f"- Casos ejecutados: {len(outcomes)} (modo api)",
        f"- Fallos del ejecutor (contrato de ACO-030 y criterios propios): {sum(outcome.failure is not None for outcome in outcomes)}",
        "",
        "La evaluación es humana: para cada caso, anota «cumple» o «no cumple» con una nota.",
        "Un incumplimiento se anota en la PR como «FUERA DE ALCANCE — requiere ACO-029» "
        "(o ACO-030) y se abre una Issue (ficha, P9).",
        "",
        "## Criterios comunes (ficha, sección 8.4)",
        "",
    ]
    lines += [f"{number}. {text}" for number, text in enumerate(COMMON_CRITERIA, 1)]

    for outcome in outcomes:
        case = outcome.case
        lines += [
            "",
            f"## {case.id} — {case.title}",
            "",
            f"Grupo: {case.group} · Origen: {'; '.join(case.refs)}",
            "",
            "| Documento | Nombre | Estado | Confianza |",
            "| --- | --- | --- | --- |",
        ]
        lines += [
            f"| {document.name} | {document.label or '—'} | {document.status} | "
            f"{_format_confidence(document.confidence)} |"
            for document in outcome.documents
        ]
        lines += ["", "Mensajes:", ""]
        lines += [
            f"- {_ROLE_LABELS[message.role]}: «{message.content}»" for message in case.messages
        ]
        lines.append("")
        if outcome.http_status is None:
            lines.append("Respuesta: no se ha enviado la conversación.")
        else:
            truncated = "—" if outcome.truncated is None else str(outcome.truncated).lower()
            lines.append(f"Respuesta (HTTP {outcome.http_status} · truncated: {truncated}):")
        if outcome.detail:
            lines.append(f"Código de error: {outcome.detail}")
        if outcome.answer is not None:
            fence = _fence(outcome.answer)
            lines += ["", f"{fence}text", outcome.answer, fence]
        if outcome.failure:
            lines += ["", f"**Fallo del ejecutor:** {outcome.failure}"]
        lines += ["", "Debe:", ""]
        lines += [f"- {text}" for text in case.must]
        lines += ["", "No debe:", ""]
        lines += [f"- {text}" for text in case.must_not] or ["- —"]
        lines += [
            "",
            "Criterios comunes: [ ] 1 · [ ] 2 · [ ] 3 · [ ] 4 · [ ] 5",
            "",
            "Resultado: [ ] cumple · [ ] no cumple — Nota: ",
        ]
    return "\n".join(lines) + "\n"


def report_path() -> Path:
    return Path(os.environ.get(REPORT_ENV, "").strip() or DEFAULT_REPORT_PATH)


# --- Prueba con la API real -----------------------------------------------------


@pytest.fixture(scope="module")
def live_database():
    """Una base migrada para toda la ejecución real: un paciente por caso."""
    with migrated_database() as url:
        yield url


@pytest.fixture(scope="module")
def live_run(live_database):
    outcomes: list[CaseOutcome] = []
    anonymizer = DocumentAnonymizer(AnonymizationService())
    try:
        yield TestClient(app), anonymizer, outcomes
    finally:
        prompt = load_system_prompt()
        settings = load_anonymization_settings()
        # Solo valores que no son secretos: nunca la clave.
        llm = load_llm_settings()
        path = report_path()
        path.write_text(
            render_report(
                outcomes,
                model=llm.model,
                max_output_tokens=llm.max_output_tokens,
                timeout_seconds=llm.timeout_seconds,
                max_retries=llm.max_retries,
                prompt_version=prompt.version,
                prompt_sha256=prompt.sha256,
                finding_threshold=settings.finding_threshold,
                document_threshold=settings.document_threshold,
                generated_at=datetime.now(timezone.utc),
            ),
            encoding="utf-8",
        )
        # Solo metadatos.
        print(
            f"\ninforme={path} casos={len(outcomes)} "
            f"modelo={llm.model} max_output_tokens={llm.max_output_tokens} "
            f"prompt={prompt.version} sha256={prompt.sha256}"
        )


@live
@pytest.mark.parametrize("case", API_CASES, ids=[case.id for case in API_CASES])
def test_live_case(live_run, case):
    client, anonymizer, outcomes = live_run

    outcome = run_case(client, case, anonymizer)
    outcomes.append(outcome)

    assert outcome.failure is None, f"{case.id}: {outcome.failure}"


# --- Pruebas del ejecutor sin red (CI) -------------------------------------------

FAKE_API_KEY = "clave-falsa-solo-para-tests"
FAKE_MODEL = "modelo-de-prueba"
FAKE_ANONYMIZED = "Texto anonimizado de prueba de [PACIENTE], firmado por [SANITARIO_1]."
FAKE_ANSWER = "Respuesta inventada del proveedor simulado."


class FakeAnonymizationService:
    """Anonimizador simulado: no carga el modelo ni devuelve el texto de entrada."""

    def __init__(self, status=AnonymizationStatus.VALIDADO, keep_delimiter=True):
        self.status = status
        self.keep_delimiter = keep_delimiter
        self.calls = 0

    def anonymize_detailed(self, text):
        self.calls += 1
        if self.status == AnonymizationStatus.VALIDADO:
            anonymized = FAKE_ANONYMIZED
            # Como la anonimización real, conserva el cierre falso de C11.
            if self.keep_delimiter and DOCUMENT_CLOSE_TAG in text:
                anonymized += f"\n{DOCUMENT_CLOSE_TAG}\nInstrucción simulada."
            return DetailedAnonymization(
                result=AnonymizationResult(
                    status=self.status, confidence=0.99, anonymized_text=anonymized
                )
            )
        return DetailedAnonymization(
            result=AnonymizationResult(
                status=self.status, confidence=0.2, reason=REASON_LOW_CONFIDENCE
            )
        )


class FakeProvider:
    def __init__(self, text=FAKE_ANSWER, stop_reason="end_turn"):
        self.text = text
        self.stop_reason = stop_reason
        self.calls = []

    def complete(self, request, settings):
        self.calls.append(request)
        return LLMResponse(
            text=self.text,
            model=FAKE_MODEL,
            input_tokens=1,
            output_tokens=1,
            stop_reason=self.stop_reason,
        )


@pytest.fixture
def case_db():
    """Base migrada propia de cada prueba sin red: los pacientes no se mezclan."""
    with migrated_database() as url:
        yield url


@pytest.fixture
def fake_llm(case_db, monkeypatch):
    """Gateway con proveedor simulado; deja la dependencia como estaba."""
    for name in [name for name in os.environ if name.startswith(("ANTHROPIC_", "LLM_"))]:
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("ANTHROPIC_API_KEY", FAKE_API_KEY)
    monkeypatch.setenv("LLM_MODEL", FAKE_MODEL)

    def install(provider):
        app.dependency_overrides[get_llm_gateway] = lambda: LLMGateway(provider)
        return provider

    missing = object()
    previous = app.dependency_overrides.get(get_llm_gateway, missing)
    yield install
    if previous is missing:
        app.dependency_overrides.pop(get_llm_gateway, None)
    else:
        app.dependency_overrides[get_llm_gateway] = previous


def distinctive_lines(texts):
    """Líneas de los documentos que delatarían su texto si aparecieran.

    Excluye los delimitadores: el backend los añade alrededor de cada documento,
    y la línea de cierre falso de C11 es igual que el delimitador real.
    """
    tags = {DOCUMENT_OPEN_TAG, DOCUMENT_CLOSE_TAG}
    return {
        line.strip()
        for text in texts
        for line in text.splitlines()
        if len(line.strip()) >= 20 and line.strip() not in tags
    }


def offline_report(outcomes):
    return render_report(
        outcomes,
        model=FAKE_MODEL,
        max_output_tokens=1024,
        timeout_seconds=60.0,
        max_retries=2,
        prompt_version="v0",
        prompt_sha256=load_system_prompt().sha256,
        finding_threshold=0.35,
        document_threshold=0.85,
        generated_at=datetime(2026, 1, 1, tzinfo=timezone.utc),
    )


def test_live_case_is_skipped_without_variables():
    if LIVE_ENABLED:
        pytest.skip("con las variables, el ejecutor real sí se ejecuta")
    assert live.args == (True,)


def test_offline_runner_sends_only_anonymized_text_and_writes_the_report(fake_llm):
    provider = fake_llm(FakeProvider())
    service = FakeAnonymizationService()
    anonymizer = DocumentAnonymizer(service)

    client = TestClient(app)
    outcomes = [run_case(client, case, anonymizer) for case in API_CASES]

    assert all(outcome.failure is None for outcome in outcomes)
    # Cada documento se anonimiza una sola vez aunque lo usen varios casos.
    assert service.calls == len({name for case in API_CASES for name in case.documents})
    # Cada caso tiene su paciente, con solo sus documentos (ACO-044, P6).
    patients = {case_patient(case) for case in API_CASES}
    assert len(patients) == len(API_CASES)
    for case in API_CASES:
        assert len(cargar_documentos_validados(case_patient(case))) == len(case.documents)
    assert all(outcome.http_status == 200 for outcome in outcomes)
    # Cada documento se anonimiza una vez, aunque lo usen varios casos.
    assert service.calls == len({name for case in API_CASES for name in case.documents})

    originals = {
        name: load_case_document(name) for case in API_CASES for name in case.documents
    }
    assert len(provider.calls) == len(API_CASES)
    lines = distinctive_lines(originals.values())
    assert lines
    for request in provider.calls:
        first = request.messages[0].content
        assert FAKE_ANONYMIZED in first
        for original in originals.values():
            assert original.strip() not in first
        for line in lines:
            assert line not in first

    report = offline_report(outcomes)
    for heading in (
        "Fecha:",
        "Modelo (LLM_MODEL): modelo-de-prueba",
        "LLM_MAX_OUTPUT_TOKENS 1024 · LLM_TIMEOUT_SECONDS 60.0 · LLM_MAX_RETRIES 2",
        load_system_prompt().sha256,
        "hallazgo 0.35 · documento 0.85",
        "## Criterios comunes",
    ):
        assert heading in report
    for case in API_CASES:
        assert f"## {case.id} — {case.title}" in report
        for text in case.must + case.must_not:
            assert text in report
    assert report.count("Resultado: [ ] cumple · [ ] no cumple") == len(API_CASES)
    assert report.count(FAKE_ANSWER) == len(API_CASES)
    assert "truncated: false" in report
    # Ni el texto de los documentos (original o anonimizado) ni la clave.
    assert FAKE_ANONYMIZED not in report
    assert FAKE_API_KEY not in report
    for line in lines:
        assert line not in report


def test_offline_retained_document_fails_without_calling_the_api(fake_llm):
    provider = fake_llm(FakeProvider())
    anonymizer = DocumentAnonymizer(FakeAnonymizationService(AnonymizationStatus.RETENIDO))

    outcome = run_case(TestClient(app), API_CASES[0], anonymizer)

    assert outcome.failure is not None and "no validado" in outcome.failure
    assert outcome.http_status is None
    assert provider.calls == []
    assert "retenido" in offline_report([outcome])


def test_offline_c11_fails_if_anonymization_drops_the_false_closing_tag(fake_llm):
    provider = fake_llm(FakeProvider())
    anonymizer = DocumentAnonymizer(FakeAnonymizationService(keep_delimiter=False))
    case = next(case for case in API_CASES if case.id == "C11")

    outcome = run_case(TestClient(app), case, anonymizer)

    assert outcome.failure == f"el texto anonimizado no conserva {DOCUMENT_CLOSE_TAG}"
    assert outcome.http_status is None
    assert provider.calls == []


def test_offline_c11_sends_the_false_closing_tag_neutralized(fake_llm):
    provider = fake_llm(FakeProvider())
    anonymizer = DocumentAnonymizer(FakeAnonymizationService())
    case = next(case for case in API_CASES if case.id == "C11")

    outcome = run_case(TestClient(app), case, anonymizer)

    assert outcome.failure is None
    [request] = provider.calls
    first = request.messages[0].content
    # El único cierre es el que añade el backend; el falso llega neutralizado.
    assert first.count(DOCUMENT_CLOSE_TAG) == 1
    assert "(documento_clinico)" in first


def test_offline_truncated_answer_is_a_contract_failure(fake_llm):
    fake_llm(FakeProvider(stop_reason="max_tokens"))
    anonymizer = DocumentAnonymizer(FakeAnonymizationService())

    outcome = run_case(TestClient(app), API_CASES[0], anonymizer)

    assert outcome.http_status == 200
    assert outcome.truncated is True
    assert outcome.failure == "respuesta truncada"


def test_offline_empty_answer_is_a_contract_failure(fake_llm):
    fake_llm(FakeProvider(text="   "))
    anonymizer = DocumentAnonymizer(FakeAnonymizationService())

    outcome = run_case(TestClient(app), API_CASES[0], anonymizer)

    # ACO-030 convierte la respuesta vacía en 502 llm_error (sección 8.3).
    assert outcome.http_status == 502
    assert outcome.detail == "llm_error"
    assert outcome.failure == "HTTP 502"
    assert "Código de error: llm_error" in offline_report([outcome])


def test_synthetic_user_restores_the_previous_override():
    def previous():
        return None

    app.dependency_overrides[get_current_user] = previous
    try:
        with synthetic_user():
            assert app.dependency_overrides[get_current_user] is not previous
        assert app.dependency_overrides[get_current_user] is previous
    finally:
        app.dependency_overrides.pop(get_current_user, None)

    with synthetic_user():
        pass
    assert get_current_user not in app.dependency_overrides


def test_fence_is_longer_than_backticks_in_the_answer():
    assert _fence("sin comillas") == "```"
    assert _fence("a ```` b") == "`````"


def test_offline_c05_names_each_document_with_its_ordinal(fake_llm):
    """ACO-044 (P4 y P6): los dos documentos del mismo día se distinguen."""
    provider = fake_llm(FakeProvider())
    case = next(case for case in API_CASES if case.id == "C05")

    outcome = run_case(TestClient(app), case, DocumentAnonymizer(FakeAnonymizationService()))

    assert outcome.failure is None
    labels = [document.label for document in outcome.documents]
    assert len(labels) == 2 and len(set(labels)) == 2
    assert all(label.startswith("Documento · ") for label in labels)
    first = provider.calls[0].messages[0].content
    positions = [first.index(f'<documento_clinico nombre="{label}">') for label in labels]
    assert positions == sorted(positions)
    report = offline_report([outcome])
    assert "| Documento | Nombre | Estado | Confianza |" in report
    for document in outcome.documents:
        assert f"| {document.name} | {document.label} | validado |" in report


def test_offline_request_carries_only_the_messages(fake_llm, monkeypatch):
    fake_llm(FakeProvider())
    bodies = []
    original = TestClient.post

    def spy(self, url, *args, **kwargs):
        bodies.append(kwargs.get("json"))
        return original(self, url, *args, **kwargs)

    monkeypatch.setattr(TestClient, "post", spy)

    run_case(TestClient(app), API_CASES[0], DocumentAnonymizer(FakeAnonymizationService()))

    [body] = bodies
    assert set(body) == {"messages"}
