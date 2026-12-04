#!/usr/bin/env python3
"""Registro de seguimientos: imprime la tabla completa y valida los fragmentos.

El registro es un directorio (`docs/seguimientos/`) con un fichero por PR que
escribió filas, `pr-<n>.md`. Un fichero por PR evita que dos PRs compitan por el
mismo punto de inserción: cada una escribe en su fichero y Git no tiene que
ordenar nada.

El grano es una fila por ítem, no por documento. Entra todo hallazgo o
advertencia que no tenga vehículo propio: el bloqueo, lo que queda fuera de
alcance y lo que exige una decisión no se anotan aquí, abren Issue (Plan de
Trabajo §4). La fila nace `abierta`, pasa a `en PR` cuando existe la PR que la
arregla y a `cerrada` cuando esa PR entra en `main`. No se borra: se queda con
la PR que la cerró. Una fila se edita donde vive, no se copia a otro fichero.

Las filas van con siete columnas: sprint, fecha, documento afectado, qué falta,
dónde se arregla, estado y PR. La fecha es `d mmm aaaa` con el mes en minúsculas
y tres letras (`30 nov 2026`).

Uso:
    python3 scripts/seguimientos.py            # imprime la tabla completa
    python3 scripts/seguimientos.py --check    # valida y no imprime nada
"""

from __future__ import annotations

import argparse
import calendar
import re
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
DIRECTORIO = RAIZ / "docs" / "seguimientos"

COLUMNAS = (
    "Sprint",
    "Fecha",
    "Documento afectado",
    "Qué falta",
    "Dónde se arregla",
    "Estado",
    "PR",
)
ESTADOS = ("abierta", "en PR", "cerrada")
MESES = ("ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic")
MESES_NUMERO = {nombre: numero for numero, nombre in enumerate(MESES, start=1)}

RE_NOMBRE = re.compile(r"^pr-\d+\.md$")
RE_FECHA = re.compile(r"^(\d{1,2}) (" + "|".join(MESES) + r") (\d{4})$")
RE_SPRINT = re.compile(r"^S\d$")
RE_SEPARADOR = re.compile(r"^\|(\s*-{3,}\s*\|)+$")


class Fila:
    """Una fila del registro, con el sitio del que salió."""

    def __init__(self, fichero: Path, linea: int, texto: str) -> None:
        self.fichero = fichero
        self.linea = linea
        self.texto = texto.rstrip()
        celdas = [celda.strip() for celda in self.texto.strip().strip("|").split("|")]
        self.celdas = celdas
        self.fecha = _fecha(celdas[1]) if len(celdas) > 1 else None

    @property
    def clave(self) -> str:
        return " | ".join(self.celdas)


def _fecha(texto: str):
    """Devuelve la fecha como (aaaa, mm, dd) o None si no tiene el formato."""
    coincidencia = RE_FECHA.match(texto)
    if not coincidencia:
        return None
    dia, mes, anio = coincidencia.groups()
    numero_mes = MESES_NUMERO[mes]
    dia, anio = int(dia), int(anio)
    if not 1 <= dia <= calendar.monthrange(anio, numero_mes)[1]:
        return None
    return (anio, numero_mes, dia)


def analizar() -> tuple[list[Fila], list[str]]:
    """Lee los fragmentos y devuelve las filas y los errores encontrados."""
    filas: list[Fila] = []
    errores: list[str] = []

    if not DIRECTORIO.is_dir():
        return [], [f"Falta el directorio {DIRECTORIO.relative_to(RAIZ)}"]

    ficheros = sorted(DIRECTORIO.glob("*.md"))
    if not ficheros:
        return [], [f"No hay fragmentos en {DIRECTORIO.relative_to(RAIZ)}"]

    vistas: dict[str, Fila] = {}
    for fichero in ficheros:
        ruta = fichero.relative_to(RAIZ)
        if not RE_NOMBRE.match(fichero.name):
            errores.append(f"{ruta}: el fichero no se llama pr-<n>.md")
        for numero, texto in enumerate(
            fichero.read_text(encoding="utf-8").splitlines(), start=1
        ):
            donde = f"{ruta}:{numero}"
            if not texto.strip():
                continue
            if texto.startswith("#") or texto.startswith(">"):
                continue
            if RE_SEPARADOR.match(texto.strip()):
                continue
            if not texto.lstrip().startswith("|"):
                errores.append(f"{donde}: línea suelta fuera de la tabla: {texto.strip()!r}")
                continue

            fila = Fila(fichero, numero, texto)
            if tuple(fila.celdas) == COLUMNAS:
                continue
            if len(fila.celdas) != len(COLUMNAS):
                errores.append(
                    f"{donde}: tiene {len(fila.celdas)} columnas y son {len(COLUMNAS)}"
                )
                continue
            if not RE_SPRINT.match(fila.celdas[0]):
                errores.append(f"{donde}: el sprint no es del tipo S1: {fila.celdas[0]!r}")
            if fila.fecha is None:
                errores.append(f"{donde}: la fecha no es del tipo «30 nov 2026»: {fila.celdas[1]!r}")
            if fila.celdas[5] not in ESTADOS:
                errores.append(
                    f"{donde}: el estado no es uno de {', '.join(ESTADOS)}: {fila.celdas[5]!r}"
                )
            if not fila.celdas[6]:
                errores.append(f"{donde}: la columna PR está vacía")
            if fila.clave in vistas:
                otra = vistas[fila.clave]
                errores.append(
                    f"{donde}: fila repetida; ya está en "
                    f"{otra.fichero.relative_to(RAIZ)}:{otra.linea}"
                )
            else:
                vistas[fila.clave] = fila
            filas.append(fila)

    return filas, errores


def imprimir(filas: list[Fila]) -> None:
    """Imprime la tabla completa, de la fila más antigua a la más reciente."""
    ordenadas = sorted(
        filas,
        key=lambda fila: (fila.fecha or (9999, 12, 31), fila.fichero.name, fila.linea),
    )
    cabecera = "| " + " | ".join(COLUMNAS) + " |"
    separador = "| " + " | ".join("---" for _ in COLUMNAS) + " |"
    print(cabecera)
    print(separador)
    for fila in ordenadas:
        print(fila.texto)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--check",
        action="store_true",
        help="valida los fragmentos y devuelve un código distinto de cero si algo falla",
    )
    argumentos = parser.parse_args()

    filas, errores = analizar()
    if argumentos.check:
        if errores:
            for error in errores:
                print(error, file=sys.stderr)
            print(f"{len(errores)} errores en el registro", file=sys.stderr)
            return 1
        print(f"Registro de seguimientos: {len(filas)} filas, sin errores")
        return 0

    for error in errores:
        print(error, file=sys.stderr)
    imprimir(filas)
    return 1 if errores else 0


if __name__ == "__main__":
    raise SystemExit(main())
