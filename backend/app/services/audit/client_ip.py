"""IP del cliente detrás del proxy (ACO-039, P2).

`X-Forwarded-For` solo se mira cuando la conexión directa viene de un proxy de
confianza: cualquiera puede escribir esa cabecera si la petición le llega
directamente. La lista de proxies se lee de `TRUSTED_PROXIES` y está vacía por
defecto, así que sin configuración se guarda la IP del socket y nada más.

La configuración de Caddy que garantiza la cabecera es de ACO-054.
"""

from __future__ import annotations

import ipaddress
import os
from collections.abc import Iterable

VARIABLE = "TRUSTED_PROXIES"

Red = ipaddress.IPv4Network | ipaddress.IPv6Network
Direccion = ipaddress.IPv4Address | ipaddress.IPv6Address


def trusted_proxies_from_env() -> tuple[Red, ...]:
    """Redes de `TRUSTED_PROXIES`, separadas por comas. Vacía: ninguna.

    Una entrada que no sea una dirección o una red es un error de
    configuración y falla: es mejor que dejar de confiar en el proxy en
    silencio.
    """
    valor = os.environ.get(VARIABLE, "")
    return tuple(
        _red(parte) for parte in valor.split(",") if parte.strip()
    )


def client_ip(
    peer: str | None,
    forwarded_for: str | None,
    trusted_proxies: Iterable[str | Red] = (),
) -> str | None:
    """IP del cliente o `None` si no se puede determinar.

    1. Si `peer` no es de confianza, se devuelve `peer` y no se mira la
       cabecera.
    2. Si lo es, se recorre `X-Forwarded-For` de derecha a izquierda y se
       devuelve el primer valor que no es de confianza.
    3. Si la cabecera falta o está vacía, o todos sus valores son de
       confianza, se devuelve `peer`.
    4. Un valor que no sea una IP se descarta; si no queda ninguno, `None`.
    """
    direccion_par = _direccion(peer)
    if direccion_par is None:
        return None

    redes = tuple(_red(red) for red in trusted_proxies)
    if not _es_de_confianza(direccion_par, redes):
        return str(direccion_par)

    valores = [
        valor.strip() for valor in (forwarded_for or "").split(",") if valor.strip()
    ]
    if not valores:
        return str(direccion_par)

    validos = 0
    for valor in reversed(valores):
        direccion = _direccion(valor)
        if direccion is None:
            continue
        validos += 1
        if not _es_de_confianza(direccion, redes):
            return str(direccion)

    # Un valor inválido no es un salto de confianza: si no queda ninguna IP,
    # no hay nada que devolver (regla 4). Si todas eran de confianza, el
    # cliente es el par (regla 3).
    return str(direccion_par) if validos else None


def _direccion(valor: str | None) -> Direccion | None:
    if valor is None:
        return None
    try:
        return ipaddress.ip_address(valor.strip())
    except ValueError:
        return None


def _red(valor: str | Red) -> Red:
    if isinstance(
        valor, (ipaddress.IPv4Network, ipaddress.IPv6Network)
    ):
        return valor
    return ipaddress.ip_network(str(valor).strip(), strict=False)


def _es_de_confianza(direccion: Direccion, redes: Iterable[Red]) -> bool:
    return any(direccion in red for red in redes)
