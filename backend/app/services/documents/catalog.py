"""Catálogo de etiquetas y su correspondencia con el tipo de entidad (ACO-043).

Las filas viven en `TIPO_ETIQUETA`, sembradas por la migración `0003` con UUID
fijo (P1). Aquí solo se mapea el tipo de entidad que produce la anonimización
a la etiqueta sin numeral del catálogo (ficha §8.2).
"""

from __future__ import annotations

ETIQUETA_POR_ENTIDAD: dict[str, str] = {
    "PACIENTE": "[PACIENTE]",
    "PERSONAL_SANITARIO": "[SANITARIO]",
    "FAMILIAR": "[FAMILIAR]",
    "PERSON": "[PERSONA]",
    "ES_DNI": "[DNI]",
    "ES_NIE": "[NIE]",
    "ES_HISTORIA_CLINICA": "[NHC]",
    "ID_ASEGURAMIENTO": "[ID_ASEGURAMIENTO]",
    "ID_CONTACTO_ASISTENCIAL": "[ID_CONTACTO]",
    "ID_EMPLEO_PERSONAL_SANITARIO": "[ID_EMPLEO]",
    "ID_TITULACION_PERSONAL_SANITARIO": "[ID_TITULACION]",
    "PHONE_NUMBER": "[TELEFONO]",
    "EMAIL_ADDRESS": "[EMAIL]",
    "CALLE": "[DIRECCION]",
    "DATE_TIME": "[FECHA_NACIMIENTO]",
    "HOSPITAL": "[HOSPITAL]",
    "CENTRO_SALUD": "[CENTRO_SALUD]",
    "INSTITUCION": "[INSTITUCION]",
    "TERRITORIO": "[TERRITORIO]",
}

PERSON_ENTIDADES = frozenset(
    {"PACIENTE", "PERSONAL_SANITARIO", "FAMILIAR", "PERSON"}
)
