"""IP del cliente detrás del proxy (ACO-039, AC-08).

Solo se mira `X-Forwarded-For` cuando la conexión directa viene de un proxy de
la lista de confianza: cualquiera puede escribir esa cabecera. La lista está
vacía por defecto, así que sin configuración se guarda el par y nada más.
"""

from __future__ import annotations

import pytest

from app.services.audit.client_ip import (
    VARIABLE,
    client_ip,
    trusted_proxies_from_env,
)

PROXY = ("10.0.0.0/8",)


def test_par_no_confiable_ignora_la_cabecera() -> None:
    """El par se devuelve y la cabecera ni se mira (regla 1)."""
    assert (
        client_ip("198.51.100.10", "203.0.113.7", PROXY) == "198.51.100.10"
    )


def test_primer_salto_no_confiable() -> None:
    """De derecha a izquierda, el primer salto que no es de confianza (regla 2)."""
    assert (
        client_ip("10.0.0.2", "203.0.113.7, 10.0.0.3", PROXY) == "203.0.113.7"
    )


def test_todos_los_saltos_confiables_devuelve_el_par() -> None:
    """Si la cadena entera es de confianza, el cliente es el par (regla 3)."""
    assert (
        client_ip("10.0.0.2", "10.0.0.3, 10.0.0.4", PROXY) == "10.0.0.2"
    )


def test_sin_cabecera_devuelve_el_par() -> None:
    """Cabecera ausente o vacía (regla 3)."""
    assert client_ip("10.0.0.2", None, PROXY) == "10.0.0.2"
    assert client_ip("10.0.0.2", "", PROXY) == "10.0.0.2"


def test_valor_invalido_detiene_el_recorrido() -> None:
    """Un valor que no es IP devuelve `None` y no se salta hacia la izquierda
    (regla 4): ese salto puede haberlo escrito el cliente."""
    assert client_ip("10.0.0.2", "203.0.113.7, no-es-ip", PROXY) is None
    assert (
        client_ip("10.0.0.2", "203.0.113.7, 10.0.0.3, unknown", PROXY) is None
    )
    assert client_ip("10.0.0.2", "no-es-ip", PROXY) is None


def test_par_que_no_es_ip() -> None:
    """Sin par válido no hay nada que devolver."""
    assert client_ip(None, "203.0.113.7", PROXY) is None
    assert client_ip("no-es-ip", "203.0.113.7", PROXY) is None


def test_lista_vacia_por_defecto(monkeypatch: pytest.MonkeyPatch) -> None:
    """Sin `TRUSTED_PROXIES` no se confía en nadie."""
    monkeypatch.delenv(VARIABLE, raising=False)
    assert trusted_proxies_from_env() == ()
    assert client_ip("203.0.113.7", "198.51.100.1", ()) == "203.0.113.7"


def test_la_lista_se_lee_del_entorno(monkeypatch: pytest.MonkeyPatch) -> None:
    """Direcciones o redes separadas por comas, con espacios."""
    monkeypatch.setenv(VARIABLE, " 10.0.0.0/8 , 192.168.0.0/16 ")
    redes = trusted_proxies_from_env()
    assert len(redes) == 2
    assert client_ip("10.1.2.3", "203.0.113.7", redes) == "203.0.113.7"
    assert client_ip("192.168.4.5", "203.0.113.7", redes) == "203.0.113.7"


def test_una_direccion_suelta_es_un_proxy(monkeypatch: pytest.MonkeyPatch) -> None:
    """Una IP sin máscara vale como red de un solo host."""
    assert (
        client_ip("10.0.0.2", "203.0.113.7", ("10.0.0.2",)) == "203.0.113.7"
    )


def test_una_entrada_invalida_falla(monkeypatch: pytest.MonkeyPatch) -> None:
    """Mejor fallar que dejar de confiar en el proxy en silencio."""
    monkeypatch.setenv(VARIABLE, "no-es-red")
    with pytest.raises(ValueError):
        trusted_proxies_from_env()


def test_ipv6() -> None:
    """La cabecera y el par admiten IPv6."""
    assert (
        client_ip("fd00::1", "2001:db8::7, fd00::2", ("fd00::/8",))
        == "2001:db8::7"
    )
