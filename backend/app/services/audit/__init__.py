"""Auditoría: IP del cliente detrás del proxy (ACO-039)."""

from __future__ import annotations

from .client_ip import VARIABLE, client_ip, trusted_proxies_from_env

__all__ = ["VARIABLE", "client_ip", "trusted_proxies_from_env"]
