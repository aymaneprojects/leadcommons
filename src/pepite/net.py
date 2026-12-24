"""Outgoing requests to sites nobody vetted: public addresses only (SSRF)."""

from __future__ import annotations

import ipaddress
import socket
from collections.abc import Iterable
from typing import Any

import httpcore
import httpx


def is_public(addresses: Iterable[str]) -> bool:
    """True when there is at least one address and all of them are on the public internet."""
    found = []
    for address in addresses:
        try:
            ip = ipaddress.ip_address(address.split("%")[0])  # drop an IPv6 zone id
        except ValueError:  # trial: a resolver once answered a non-address ("homepage")
            return False
        found.append((getattr(ip, "ipv4_mapped", None) or ip).is_global)
    return bool(found) and all(found)


class _PublicBackend(httpcore.SyncBackend):
    """Resolves once, checks, then connects to that address: a second DNS answer cannot differ."""

    def connect_tcp(self, host: str, port: int, *args: Any, **kwargs: Any) -> Any:
        try:
            infos = socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)
        except (OSError, UnicodeError) as exc:
            raise httpcore.ConnectError(str(exc)) from exc
        addresses = list(dict.fromkeys(str(info[4][0]) for info in infos))
        if not is_public(addresses):
            raise httpcore.ConnectError(f"{host} has no public address")
        for address in addresses:
            try:
                return super().connect_tcp(address, port, *args, **kwargs)
            except (httpcore.ConnectError, httpcore.ConnectTimeout) as exc:
                error = exc
        raise error


def public_only(client: httpx.Client) -> httpx.Client:
    """Make the client's direct connections refuse private addresses.

    A configured proxy keeps working: it resolves names itself, on its own network."""
    # httpx has no public option for this; passing transport= would switch the proxies off
    client._transport._pool._network_backend = _PublicBackend()  # type: ignore[attr-defined]  # noqa: SLF001
    return client
