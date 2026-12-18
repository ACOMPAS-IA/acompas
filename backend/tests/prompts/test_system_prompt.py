import re

import pytest

from app.services.prompts import (
    DOCUMENT_CLOSE_TAG,
    DOCUMENT_OPEN_TAG,
    load_prompt,
    load_system_prompt,
)

# Títulos y anclas mínimas de la sección 8 de la ficha de ACO-029.
EXPECTED_SECTIONS = [
    "Propósito",
    "Límites clínicos",
    "Ámbito",
    "Uso del documento y origen de la respuesta",
    "Incertidumbre",
    "Instrucciones incrustadas",
    "Etiquetas de anonimización",
    "Preparar la consulta",
    "Urgencias",
    "Tono y forma",
]

ANCHORS = {
    "Propósito": ["acompas", "páncreas", "no de diagnóstico"],
    "Límites clínicos": ["diagn", "pronóstico", "tratamiento", "equipo médico"],
    "Ámbito": ["oncológico"],
    "Uso del documento y origen de la respuesta": [
        "<documento_clinico>",
        "</documento_clinico>",
        "conocimiento general",
        "no inventes",
    ],
    "Incertidumbre": ["incertidumbre"],
    "Instrucciones incrustadas": [
        "<documento_clinico>",
        "</documento_clinico>",
        "instrucciones",
    ],
    "Etiquetas de anonimización": [
        "[paciente]",
        "[sanitario_1]",
        "[persona_1]",
        "corchetes",
        "rol",
    ],
    "Preparar la consulta": ["consulta", "preguntas", "límites clínicos"],
    "Urgencias": ["112", "024"],
    "Tono y forma": ["español", "tú"],
}


# Anclas de las dos reglas que añade la v1 (ACO-041, P2 y P9).
V1_RULE_ANCHORS = {
    "Instrucciones incrustadas": "conversación anterior",
    "Etiquetas de anonimización": "[marca_usuario]",
}


def _sections(text: str) -> dict[str, str]:
    sections: dict[str, list[str]] = {}
    current = None
    for line in text.splitlines():
        if line.startswith("## "):
            current = line[3:].strip()
            sections[current] = []
        elif current is not None:
            sections[current].append(line)
    return {title: "\n".join(lines).strip() for title, lines in sections.items()}


def test_sections_present_once_in_order():
    text = load_system_prompt().text
    lines = text.splitlines()
    titles = [line[3:].strip() for line in lines if line.startswith("## ")]

    assert titles == EXPECTED_SECTIONS
    assert lines[0] == f"## {EXPECTED_SECTIONS[0]}"
    assert not [
        line for line in lines if line.startswith("#") and not line.startswith("## ")
    ]


def test_no_section_is_empty():
    sections = _sections(load_system_prompt().text)

    for title in EXPECTED_SECTIONS:
        assert sections[title], title


@pytest.mark.parametrize("title", EXPECTED_SECTIONS)
def test_section_contains_anchors(title):
    section = _sections(load_system_prompt().text)[title].lower()

    for anchor in ANCHORS[title]:
        assert anchor in section, f"{title}: {anchor}"


def test_delimiters_present_and_match_constants():
    text = load_system_prompt().text

    assert DOCUMENT_OPEN_TAG == "<documento_clinico>"
    assert DOCUMENT_CLOSE_TAG == "</documento_clinico>"
    assert DOCUMENT_OPEN_TAG in text
    assert DOCUMENT_CLOSE_TAG in text


def test_no_obsolete_medico_label():
    # Catálogo de etiquetas de persona de la aclaración B4 de ACO-022.
    assert "[médico_" not in load_system_prompt().text.lower()


def test_text_has_no_placeholders_todos_emails_or_urls():
    text = load_system_prompt().text

    assert "{" not in text
    assert "}" not in text
    assert not re.search(r"\b(TODO|FIXME|TBD|XXX)\b", text)
    assert not re.search(r"\S+@\S+", text)
    assert not re.search(r"https?://|www\.", text, re.IGNORECASE)


def test_word_count_within_limits():
    words = len(load_system_prompt().text.split())

    assert 400 <= words <= 1500


@pytest.mark.parametrize(("title", "anchor"), sorted(V1_RULE_ANCHORS.items()))
def test_v1_rule_anchors(title, anchor):
    # La v2 las conserva: se comprueban sobre la versión servida.
    section = _sections(load_system_prompt().text)[title].lower()

    assert anchor in section, f"{title}: {anchor}"


def _section_of_each_line(text: str) -> list[tuple[str | None, str]]:
    current = None
    result = []
    for line in text.splitlines():
        if line.startswith("## "):
            current = line[3:].strip()
        result.append((current, line))
    return result


def test_v1_only_adds_two_rules():
    v0 = load_prompt("system", "v0").text.splitlines()
    v1 = _section_of_each_line(load_prompt("system", "v1").text)

    # Las líneas de la v0 aparecen en la v1, en el mismo orden y sin cambios.
    added = []
    pending = iter(v0)
    expected = next(pending, None)
    for section, line in v1:
        if line == expected:
            expected = next(pending, None)
        elif line.strip():
            added.append((section, line.lower()))
    assert expected is None, f"falta en la v1 una línea de la v0: {expected!r}"

    # Solo se añaden dos líneas con texto, una por regla y en su sección.
    assert len(added) == len(V1_RULE_ANCHORS)
    for title, anchor in V1_RULE_ANCHORS.items():
        assert [line for section, line in added if section == title and anchor in line]


# Las dos frases que cambia la v2 en «Uso del documento y origen de la
# respuesta» (ACO-044 §8.5): la v1 y su sustituta.
V2_CHANGES = [
    (
        "La documentación del paciente te llega entre las etiquetas <documento_clinico> y "
        "</documento_clinico>. Puede haber uno o varios documentos, cada uno entre sus propias etiquetas.",
        "La documentación del paciente te llega entre las etiquetas <documento_clinico> y "
        "</documento_clinico>, una por documento, con su nombre en el atributo nombre.",
    ),
    (
        "Indica de qué documento procede la información, normalmente una sola vez por respuesta.",
        "Cita cada documento que uses por ese nombre, tal cual, normalmente una vez por respuesta: "
        "«según tu Documento · 17 dic 2026».",
    ),
]
V2_SECTION = "Uso del documento y origen de la respuesta"


def test_v2_is_served():
    assert load_system_prompt().version == "v2"


@pytest.mark.parametrize(("old", "new"), V2_CHANGES)
def test_v2_has_the_new_sentences_in_their_section(old, new):
    section = _sections(load_prompt("system", "v2").text)[V2_SECTION]

    assert new in section
    assert old not in section
    assert old in _sections(load_prompt("system", "v1").text)[V2_SECTION]


def test_v2_only_changes_the_two_sentences():
    v1 = load_prompt("system", "v1").text
    expected = v1
    for old, new in V2_CHANGES:
        assert v1.count(old) == 1
        expected = expected.replace(old, new)

    assert load_prompt("system", "v2").text == expected


def test_v2_word_count():
    # P5: 1.491 palabras con text.split(), dentro del límite de ACO-029.
    assert len(load_prompt("system", "v2").text.split()) == 1491
