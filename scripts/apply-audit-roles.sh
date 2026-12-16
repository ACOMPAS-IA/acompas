#!/usr/bin/env bash
# Crea o ajusta los cinco roles de auditoría (ACO-039).
#
# Los roles los crea el despliegue, no la migración (ADR-024 §4). Este script
# es el punto de entrada para local, la CI y el despliegue, y es idempotente.
#
# Con AUDIT_APP_PASSWORD, AUDIT_READER_PASSWORD, AUDIT_RETENTION_PASSWORD y
# AUDIT_ERASURE_PASSWORD definidas, el rol correspondiente tiene LOGIN y esa
# contraseña. Sin ellas, el rol se queda sin LOGIN, como en la CI y en los
# tests, que aplican los privilegios con SET ROLE. audit_owner nunca tiene
# LOGIN.
#
# Necesita DATABASE_URL y un usuario que pueda crear roles.
#
# Uso: scripts/apply-audit-roles.sh

set -euo pipefail

repo_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "${repo_root}/backend"

exec python3 -m app.db.audit_roles
