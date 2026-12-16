"""Roles de auditoría (ACO-039).

Los roles los crea el despliegue, no la migración (ADR-024 §4). Este módulo es
la única definición, y lo usan el script de alta, la CI y los tests.

Cinco roles:

- `audit_owner`: propietario de las dos tablas y de las funciones. Sin `LOGIN`.
  No es un rol de privilegios: existe para que la purga y la anonimización
  tengan un dueño dedicado no superusuario (ADR-024 §4).
- `acompas_app`: `INSERT` en las dos tablas y `EXECUTE` del registro.
- `audit_reader`: `SELECT` en las dos tablas.
- `audit_retention`: `EXECUTE` de la purga.
- `audit_erasure`: `EXECUTE` de la anonimización.

Con la contraseña de su variable de entorno, el rol tiene `LOGIN` y esa
contraseña; sin ella, se queda sin `LOGIN`, como en la CI y los tests, que
aplican los privilegios con `SET ROLE`. Las contraseñas de desarrollo están en
`.env.example`; ninguna real va al repositorio (ADR-015).
"""

from __future__ import annotations

import os

import sqlalchemy as sa
from sqlalchemy.engine import Connection, Engine

PROPIETARIO = "audit_owner"

# Rol con LOGIN -> variable de la contraseña. El propietario va aparte: nunca
# tiene LOGIN.
ROLES_CON_PASSWORD = {
    "acompas_app": "AUDIT_APP_PASSWORD",
    "audit_reader": "AUDIT_READER_PASSWORD",
    "audit_retention": "AUDIT_RETENTION_PASSWORD",
    "audit_erasure": "AUDIT_ERASURE_PASSWORD",
}

ROLES = (PROPIETARIO, *ROLES_CON_PASSWORD)


def ensure_audit_roles(engine: Engine) -> None:
    """Crea o ajusta los cinco roles. Es idempotente.

    Necesita un usuario con privilegio para crear roles; en local y en la CI
    es el superusuario del servicio. No se ejecuta desde la migración.
    """
    with engine.begin() as connection:
        _crear_si_falta(connection, PROPIETARIO)
        _sin_login(connection, PROPIETARIO)
        for rol, variable in ROLES_CON_PASSWORD.items():
            _crear_si_falta(connection, rol)
            password = os.environ.get(variable, "").strip()
            if password:
                _con_password(connection, rol, password)
            else:
                _sin_login(connection, rol)


def _crear_si_falta(connection: Connection, rol: str) -> None:
    existe = connection.execute(
        sa.text("SELECT 1 FROM pg_roles WHERE rolname = :rol"), {"rol": rol}
    ).scalar()
    if not existe:
        connection.exec_driver_sql(f"CREATE ROLE {rol} NOLOGIN")


def _sin_login(connection: Connection, rol: str) -> None:
    connection.exec_driver_sql(f"ALTER ROLE {rol} NOLOGIN")


def _con_password(connection: Connection, rol: str, password: str) -> None:
    # Los nombres de rol son constantes de este módulo; la contraseña se
    # escapa duplicando la comilla simple, que es lo que admite un literal.
    literal = "'" + password.replace("'", "''") + "'"
    connection.exec_driver_sql(f"ALTER ROLE {rol} LOGIN PASSWORD {literal}")


def main() -> None:
    """Punto de entrada de `scripts/apply-audit-roles.sh`."""
    from app.db.session import get_engine

    ensure_audit_roles(get_engine())
    print("roles de auditoría listos: " + ", ".join(ROLES))


if __name__ == "__main__":
    main()
