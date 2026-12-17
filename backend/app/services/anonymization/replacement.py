"""Etiquetas, numeración y sustitución del texto (ACO-023).

Las etiquetas de persona siguen ACO-022 (B4) y se numeran por documento. La
agrupación reutiliza la normalización de nombres de ACO-022 y sus reglas
básicas: mismo nombre, o mención parcial de dos o más palabras contenida en
un único nombre completo. La agrupación es pública porque la confianza por
dato de ACO-023 la reutiliza.
"""

from collections import Counter

from .detection import normalize_name
from .policy import PERSON_TYPES, Finding, label_for


def group_person_findings(text: str, findings: list[Finding]) -> list[list[int]]:
    person_indices = [
        index
        for index, finding in enumerate(findings)
        if finding.entity_type in PERSON_TYPES
    ]
    names = {
        index: normalize_name(text[findings[index].start : findings[index].end])
        for index in person_indices
    }

    groups: list[list[int]] = []
    by_name: dict[tuple[str, ...], int] = {}
    for index in person_indices:
        name = names[index]
        if not name:
            continue
        if name in by_name:
            groups[by_name[name]].append(index)
        else:
            by_name[name] = len(groups)
            groups.append([index])

    # Una mención parcial (dos o más palabras) se une a la única mención
    # completa que la contiene. Las de una palabra no se agrupan (ACO-022, B9,
    # regla 5).
    parent = list(range(len(groups)))

    def root(index: int) -> int:
        while parent[index] != index:
            parent[index] = parent[parent[index]]
            index = parent[index]
        return index

    for index, group in enumerate(groups):
        name = set(names[group[0]])
        if len(name) < 2:
            continue
        candidates = [
            other
            for other, other_group in enumerate(groups)
            if other != index and name < set(names[other_group[0]])
        ]
        if len(candidates) == 1:
            parent[index] = root(candidates[0])

    merged: dict[int, list[int]] = {}
    for index, group in enumerate(groups):
        merged.setdefault(root(index), []).extend(group)

    # Los grupos se ordenan por la primera mención, no por cuándo se crearon.
    return sorted(merged.values(), key=min)


def _group_type(findings: list[Finding], group: list[int]) -> str:
    types = {findings[index].entity_type for index in group}
    if len(types) == 1:
        return types.pop()
    # Si ACO-022 dejó roles distintos en el mismo nombre, se usa la etiqueta
    # genérica para no atribuir un rol erróneo.
    return "PERSON"


def _person_details(
    text: str, findings: list[Finding]
) -> dict[int, tuple[str, str, int]]:
    """Etiqueta visible, tipo de entidad y número por hallazgo de persona."""
    groups = group_person_findings(text, findings)
    grouped = {index for group in groups for index in group}
    # Una persona sin nombre normalizable (un tratamiento suelto o un fragmento
    # sin palabras) no se agrupa, pero sigue siendo un dato y recibe su número
    # propio (ficha, P12 y AC-11).
    groups = sorted(
        groups
        + [
            [index]
            for index, finding in enumerate(findings)
            if finding.entity_type in PERSON_TYPES and index not in grouped
        ],
        key=min,
    )
    details: dict[int, tuple[str, str, int]] = {}

    patients = [group for group in groups if _group_type(findings, group) == "PACIENTE"]
    counters: dict[str, int] = {}

    for group in groups:
        group_type = _group_type(findings, group)
        if group_type == "PACIENTE":
            if len(patients) == 1:
                label = "[PACIENTE]"
                number = 1
            else:
                number = patients.index(group) + 1
                label = f"[PACIENTE_{number}]"
        else:
            counters[group_type] = counters.get(group_type, 0) + 1
            number = counters[group_type]
            label = {
                "PERSONAL_SANITARIO": f"[SANITARIO_{number}]",
                "FAMILIAR": f"[FAMILIAR_{number}]",
                "PERSON": f"[PERSONA_{number}]",
            }[group_type]
        for index in group:
            details[index] = (label, group_type, number)

    return details


def _person_labels(
    text: str, findings: list[Finding]
) -> dict[int, str]:
    return {
        index: label
        for index, (label, _entity_type, _number) in _person_details(
            text, findings
        ).items()
    }


def label_details(
    text: str, findings: list[Finding]
) -> list[tuple[str, str, int]]:
    """Devuelve `(etiqueta visible, tipo_entidad, numero)` por hallazgo.

    Las etiquetas sin numeral llevan `numero = 0`; las personas llevan el
    número de su grupo (ACO-043 §8.2 y P3).
    """
    person_details = _person_details(text, findings)
    return [
        person_details.get(
            index, (label_for(finding), finding.entity_type, 0)
        )
        for index, finding in enumerate(findings)
    ]


def assign_labels(text: str, findings: list[Finding]) -> list[str]:
    """Devuelve una etiqueta por hallazgo, en el mismo orden que `findings`."""
    return [label for label, _entity_type, _number in label_details(text, findings)]


def locate_labels(
    findings: list[Finding], labels: list[str]
) -> list[tuple[int, int]]:
    """Posiciones `[inicio, fin)` de cada etiqueta en el texto sustituido.

    Los hallazgos no se solapan tras `select_findings`, así que el
    desplazamiento acumulado de las sustituciones anteriores da la coordenada
    en el texto canónico (ADR-022 §2 y §3; ACO-043 §8.3).
    """
    ordered = sorted(range(len(findings)), key=lambda index: findings[index].start)
    positions: list[tuple[int, int] | None] = [None] * len(findings)
    delta = 0
    for index in ordered:
        finding = findings[index]
        label = labels[index]
        start = finding.start + delta
        positions[index] = (start, start + len(label))
        delta += len(label) - (finding.end - finding.start)
    return [position for position in positions if position is not None]


def substitute(text: str, findings: list[Finding], labels: list[str]) -> str:
    """Sustituye de derecha a izquierda para no desplazar las posiciones."""
    ordered = sorted(
        zip(findings, labels), key=lambda item: item[0].start, reverse=True
    )
    anonymized = text
    for finding, label in ordered:
        anonymized = anonymized[: finding.start] + label + anonymized[finding.end :]
    return anonymized


def count_entities(findings: list[Finding]) -> dict[str, int]:
    return dict(Counter(finding.entity_type for finding in findings))
