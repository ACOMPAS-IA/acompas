"""Nombre legible del documento (ACO-044: P3, §8.4 y AC-06).

Función pura: sin base de datos, sin red y sin modelos.
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta, timezone

import pytest

from app.services.documents import nombre_generico

MESES = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"]


def test_formato_con_tipo_por_defecto() -> None:
    assert nombre_generico(None, datetime(2026, 12, 17, 10, 0, tzinfo=UTC)) == "Documento · 17 dic 2026"


def test_tipo_conocido_sustituye_a_documento() -> None:
    assert nombre_generico("Analítica", datetime(2026, 6, 12, 10, 0, tzinfo=UTC)) == "Analítica · 12 jun 2026"


@pytest.mark.parametrize("mes", range(1, 13))
def test_meses_en_abreviatura_espanola(mes: int) -> None:
    nombre = nombre_generico(None, datetime(2026, mes, 15, 12, 0, tzinfo=UTC))

    assert nombre == f"Documento · 15 {MESES[mes - 1]} 2026"


def test_dia_sin_cero_a_la_izquierda() -> None:
    assert nombre_generico(None, datetime(2026, 3, 5, 12, 0, tzinfo=UTC)) == "Documento · 5 mar 2026"


@pytest.mark.parametrize(
    ("utc", "esperado"),
    [
        # Invierno (UTC+1): de 23:00 a 23:59 UTC ya es el día siguiente en Madrid.
        pytest.param(datetime(2026, 12, 17, 22, 59), "Documento · 17 dic 2026", id="invierno-antes"),
        pytest.param(datetime(2026, 12, 17, 23, 0), "Documento · 18 dic 2026", id="invierno-medianoche"),
        pytest.param(datetime(2026, 12, 17, 23, 30), "Documento · 18 dic 2026", id="invierno-0030"),
        # Verano (UTC+2): de 22:00 a 23:59 UTC ya es el día siguiente en Madrid.
        pytest.param(datetime(2026, 7, 17, 21, 59), "Documento · 17 jul 2026", id="verano-antes"),
        pytest.param(datetime(2026, 7, 17, 22, 30), "Documento · 18 jul 2026", id="verano-0030"),
        # Cambio de año.
        pytest.param(datetime(2026, 12, 31, 23, 15), "Documento · 1 ene 2027", id="nochevieja"),
    ],
)
def test_fecha_de_madrid_y_cambio_de_dia(utc: datetime, esperado: str) -> None:
    # El alta guarda `creado_en` sin zona, en UTC: se acepta tal cual y con zona.
    assert nombre_generico(None, utc) == esperado
    assert nombre_generico(None, utc.replace(tzinfo=UTC)) == esperado


def test_fecha_con_otra_zona_se_convierte() -> None:
    # 01:30 en UTC+3 son las 22:30 UTC del día anterior: 23:30 en Madrid.
    otra = datetime(2026, 12, 18, 1, 30, tzinfo=timezone(timedelta(hours=3)))

    assert nombre_generico(None, otra) == "Documento · 17 dic 2026"
