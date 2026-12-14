#!/usr/bin/env bash
# Purga los registros de auditoría vencidos (ACO-039, ADR-024 §8).
#
# La ejecuta un job independiente con el rol audit_retention, que solo puede
# EXECUTE la función: no lee ni borra directamente. La función calcula el
# corte, sin fechas por parámetro, y devuelve cuántas filas borró.
#
# Usa python3 y psycopg, que ya forman parte del stack, como
# `apply-audit-roles.sh`: el job necesita el mismo entorno que la aplicación y
# no un cliente de PostgreSQL aparte.
#
# Uso: AUDIT_RETENTION_PASSWORD=... scripts/purge-audit.sh
# El calendario lo pone ACO-054.

set -euo pipefail

: "${AUDIT_RETENTION_PASSWORD:?falta AUDIT_RETENTION_PASSWORD}"

repo_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "${repo_root}/backend"

exec python3 - <<'PY'
import os

import psycopg

with psycopg.connect(
    host=os.environ.get("AUDIT_DB_HOST", "127.0.0.1"),
    port=int(os.environ.get("AUDIT_DB_PORT", "5432")),
    dbname=os.environ.get("AUDIT_DB_NAME", "acompas"),
    user="audit_retention",
    password=os.environ["AUDIT_RETENTION_PASSWORD"],
    autocommit=True,
) as connection:
    borradas = connection.execute(
        "SELECT public.auditoria_purgar()"
    ).fetchone()[0]

print(f"registros de auditoría purgados: {borradas}")
PY
