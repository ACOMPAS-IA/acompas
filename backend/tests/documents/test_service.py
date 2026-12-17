"""Etiquetas internas, numeración y posiciones (ACO-043: AC-05)."""

from __future__ import annotations

from app.services.anonymization.models import AnonymizationStatus

from .helpers import service_with

CONTRACT_FIELDS = {
    "status",
    "confidence",
    "anonymized_text",
    "entities_count",
    "reason",
}


def test_anonymize_detailed_no_cambia_el_contrato() -> None:
    service, _ = service_with(
        "Paciente: Rosario Albendea Quintanar. DNI: 12345678Z.",
        [
            ("PACIENTE", "Paciente: Rosario Albendea Quintanar. DNI: 12345678Z.", "Rosario Albendea Quintanar"),
            ("ES_DNI", "Paciente: Rosario Albendea Quintanar. DNI: 12345678Z.", "12345678Z"),
        ],
    )
    detallado = service.anonymize_detailed(
        "Paciente: Rosario Albendea Quintanar. DNI: 12345678Z."
    )
    simple = service.anonymize(
        "Paciente: Rosario Albendea Quintanar. DNI: 12345678Z."
    )

    assert set(simple.model_dump()) == CONTRACT_FIELDS
    assert detallado.result == simple
    assert simple.status is AnonymizationStatus.VALIDADO


def assert_positions_match(text: str, mentions) -> None:
    for mention in mentions:
        assert text[mention.posicion_inicio : mention.posicion_fin] == mention.etiqueta


def test_menciones_repetidas_comparten_numero_y_sin_numeral_es_cero() -> None:
    text = (
        "Paciente: Rosario Albendea Quintanar. DNI: 12345678Z. "
        "Paciente: Rosario Albendea Quintanar."
    )
    second = text.rindex("Rosario Albendea Quintanar")
    service, _ = service_with(
        text,
        [
            ("PACIENTE", text, "Rosario Albendea Quintanar"),
            ("ES_DNI", text, "12345678Z"),
            ("PACIENTE", text, "Rosario Albendea Quintanar", 1.0, second),
        ],
    )

    detallado = service.anonymize_detailed(text)
    canonical = detallado.result.anonymized_text
    assert canonical == (
        "Paciente: [PACIENTE]. DNI: [DNI]. Paciente: [PACIENTE]."
    )
    mentions = detallado.etiquetas
    assert [m.etiqueta for m in mentions] == [
        "[PACIENTE]",
        "[DNI]",
        "[PACIENTE]",
    ]
    assert [m.numero for m in mentions] == [1, 0, 1]
    assert [m.tipo_entidad for m in mentions] == [
        "PACIENTE",
        "ES_DNI",
        "PACIENTE",
    ]
    assert mentions[0].posicion_inicio != mentions[2].posicion_inicio
    assert_positions_match(canonical, mentions)


def test_numeracion_por_tipo_y_paciente_unico() -> None:
    text = "Paciente: Rosario. DNI: 12345678Z. Dra. Ana. Familiar: Luis."
    service, _ = service_with(
        text,
        [
            ("PACIENTE", text, "Rosario"),
            ("ES_DNI", text, "12345678Z"),
            ("PERSONAL_SANITARIO", text, "Ana"),
            ("FAMILIAR", text, "Luis"),
        ],
    )

    detallado = service.anonymize_detailed(text)
    canonical = detallado.result.anonymized_text
    assert canonical == (
        "Paciente: [PACIENTE]. DNI: [DNI]. Dra. [SANITARIO_1]. "
        "Familiar: [FAMILIAR_1]."
    )
    assert [(m.etiqueta, m.numero, m.tipo_entidad) for m in detallado.etiquetas] == [
        ("[PACIENTE]", 1, "PACIENTE"),
        ("[DNI]", 0, "ES_DNI"),
        ("[SANITARIO_1]", 1, "PERSONAL_SANITARIO"),
        ("[FAMILIAR_1]", 1, "FAMILIAR"),
    ]
    assert_positions_match(canonical, detallado.etiquetas)


def test_varios_pacientes_llevan_numero() -> None:
    text = "Paciente: Rosario. Acompañante: Marta."
    service, _ = service_with(
        text,
        [
            ("PACIENTE", text, "Rosario"),
            ("PACIENTE", text, "Marta"),
        ],
    )

    detallado = service.anonymize_detailed(text)
    canonical = detallado.result.anonymized_text
    assert canonical == "Paciente: [PACIENTE_1]. Acompañante: [PACIENTE_2]."
    assert [(m.etiqueta, m.numero) for m in detallado.etiquetas] == [
        ("[PACIENTE_1]", 1),
        ("[PACIENTE_2]", 2),
    ]
    assert_positions_match(canonical, detallado.etiquetas)


def test_grupo_mixto_guarda_persona_y_tipo_person() -> None:
    text = "Paciente: Rosario. Familiar: Rosario."
    second = text.rindex("Rosario")
    service, _ = service_with(
        text,
        [
            ("PACIENTE", text, "Rosario"),
            ("FAMILIAR", text, "Rosario", 1.0, second),
        ],
    )

    detallado = service.anonymize_detailed(text)
    canonical = detallado.result.anonymized_text
    assert canonical == "Paciente: [PERSONA_1]. Familiar: [PERSONA_1]."
    assert {(m.etiqueta, m.tipo_entidad, m.numero) for m in detallado.etiquetas} == {
        ("[PERSONA_1]", "PERSON", 1)
    }
    assert_positions_match(canonical, detallado.etiquetas)


def test_posiciones_sobre_texto_canonico_con_acentos() -> None:
    text = "Paciente: José Núñez. DNI: 12345678Z."
    service, _ = service_with(
        text,
        [
            ("PACIENTE", text, "José Núñez"),
            ("ES_DNI", text, "12345678Z"),
        ],
    )

    detallado = service.anonymize_detailed(text)
    canonical = detallado.result.anonymized_text
    assert canonical == "Paciente: [PACIENTE]. DNI: [DNI]."
    assert_positions_match(canonical, detallado.etiquetas)
