"""B-014 (denetim 28.11.2026): a test never leaves the machine, and one that tries fails even if the code swallows it.

Until now the network was closed for three modules by hand (health, ping, macro in tests/conftest.py). Every other
path (Yahoo, KAP, Telegram, GitHub, a second price source) depended on the author remembering to fake it, and a test
that forgot usually still passed: the code treats an unreachable network as a normal case and carries on.

This fixture patches the socket layer for every test:

* a connect or a DNS lookup to anything but the machine itself raises `NetworkBlocked` (an OSError, so the code under
  test behaves as it would offline) and is RECORDED;
* when the test ends, a recorded attempt fails the test, whatever the code did with the error;
* the machine itself stays open: 127.x, ::1, localhost (the event loop's self-pipe on Windows is a loopback connect);
* the proxy named by HTTP(S)_PROXY / ALL_PROXY counts as outside even when it listens on a loopback address, matched
  by host AND port (the sandbox's proxy is a loopback address), so a request through it is not a hole in the guard;
* a test that really needs the network (none today) carries `@pytest.mark.allow_network` and is left alone.

Measured before it was added (02.12.2026, a probe with the same rules, checked against a control that it does catch a
DNS lookup, an IP connect and an httpx request through the proxy): 0 of 2236 tests tried to leave the machine.
"""

from __future__ import annotations

import errno
import os
import socket
from urllib.parse import urlparse

import pytest

LOCAL_NAMES = {"localhost", "::1", "0.0.0.0", ""}
PROXY_VARIABLES = ("http_proxy", "https_proxy", "all_proxy")


class NetworkBlocked(OSError):
    """Raised instead of reaching a host outside the machine."""


def proxy_addresses(environ=None) -> set[tuple[str, int | None]]:
    """(host, port) of the configured proxies. Only these two parts are kept: never the user or password."""

    found = set()
    for key, value in (environ if environ is not None else os.environ).items():
        if key.lower() in PROXY_VARIABLES and value:
            parsed = urlparse(value if "://" in value else "http://" + value)
            if parsed.hostname:
                found.add((parsed.hostname, parsed.port))
    return found


def is_external(host, port=None, proxies=None) -> bool:
    host = str(host)
    if (host, port) in (proxies if proxies is not None else proxy_addresses()):
        return True
    return not (host in LOCAL_NAMES or host.startswith("127."))


def _host_port(address):
    if isinstance(address, tuple):
        return address[0], (address[1] if len(address) > 1 else None)
    return str(address), None


@pytest.fixture(autouse=True)
def no_network(request, monkeypatch):
    if request.node.get_closest_marker("allow_network"):
        yield []
        return

    attempts: list[str] = []
    proxies = proxy_addresses()
    real_connect, real_connect_ex, real_getaddrinfo = socket.socket.connect, socket.socket.connect_ex, socket.getaddrinfo

    def inet(sock):
        return sock.family in (socket.AF_INET, socket.AF_INET6)

    def connect(self, address):
        host, port = _host_port(address)
        if inet(self) and is_external(host, port, proxies):
            attempts.append("connect to the proxy" if (host, port) in proxies else f"connect {host}")
            raise NetworkBlocked(errno.ENETUNREACH, "network blocked in tests")
        return real_connect(self, address)

    def connect_ex(self, address):
        host, port = _host_port(address)
        if inet(self) and is_external(host, port, proxies):
            attempts.append("connect to the proxy" if (host, port) in proxies else f"connect {host}")
            return errno.ECONNREFUSED
        return real_connect_ex(self, address)

    def getaddrinfo(host, *args, **kwargs):
        if host is not None and is_external(host, None, proxies):
            attempts.append(f"DNS lookup {host}")
            raise socket.gaierror(socket.EAI_NONAME, "network blocked in tests")
        return real_getaddrinfo(host, *args, **kwargs)

    monkeypatch.setattr(socket.socket, "connect", connect)
    monkeypatch.setattr(socket.socket, "connect_ex", connect_ex)
    monkeypatch.setattr(socket, "getaddrinfo", getaddrinfo)
    yield attempts
    if attempts:
        pytest.fail(
            f"{request.node.nodeid} tried to leave the machine ({'; '.join(dict.fromkeys(attempts))}). A test never "
            "reaches the network (K-54): fake the call. A test that really needs it carries @pytest.mark.allow_network.",
            pytrace=False,
        )
