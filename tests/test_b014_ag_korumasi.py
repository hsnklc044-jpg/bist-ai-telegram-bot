"""B-014 (denetim 28.11.2026): the network guard of the test suite (tests/network_guard.py) is itself tested.

1. The rules: what counts as outside the machine (a public name or address, the configured proxy even when it sits on a
   loopback address) and what does not (127.x, ::1, localhost); the proxy list keeps host and port only.
2. The behaviour, in a REAL second pytest run in a temporary folder with the guard as its only fixture:
   a test that swallows a blocked DNS lookup or connect still fails; the failure names what was tried; a test that
   stays on the machine passes; `@pytest.mark.allow_network` leaves a test alone.

No test here touches the real network: the second run only tries names that cannot resolve (.invalid, RFC 6761) or
addresses that are not routable (192.0.2.1, RFC 5737), and the guard stops those before the socket layer anyway.
"""

import os
import subprocess
import sys
import textwrap
from pathlib import Path

import pytest

from tests.network_guard import is_external, proxy_addresses

ROOT = Path(__file__).resolve().parents[1]


class TestRules:
    @pytest.mark.parametrize("host", ["api.telegram.org", "query.yahoo.com", "8.8.8.8", "93.184.216.34", "example.invalid"])
    def test_public_names_and_addresses_are_outside(self, host):
        assert is_external(host, 443, proxies=set())

    @pytest.mark.parametrize("host", ["127.0.0.1", "127.1.2.3", "::1", "localhost", "0.0.0.0", ""])
    def test_the_machine_itself_is_open(self, host):
        assert not is_external(host, 8080, proxies=set())

    def test_the_proxy_counts_as_outside_even_on_a_loopback_address_but_only_on_its_port(self):
        proxies = {("127.0.0.1", 3128)}
        assert is_external("127.0.0.1", 3128, proxies)
        assert not is_external("127.0.0.1", 3129, proxies)  # a local server on another port stays open
        assert not is_external("localhost", 3128, proxies)

    def test_proxy_variables_keep_host_and_port_only(self):
        found = proxy_addresses({"HTTPS_PROXY": "http://someuser:s3cret@10.1.2.3:3128", "http_proxy": "10.9.9.9:80",
                                 "ALL_PROXY": "", "PATH": "/usr/bin", "NO_PROXY": "localhost"})

        assert found == {("10.1.2.3", 3128), ("10.9.9.9", 80)}
        assert "s3cret" not in repr(found) and "someuser" not in repr(found)

    def test_no_proxy_variable_means_no_proxy(self):
        assert proxy_addresses({"PATH": "/usr/bin"}) == set()


GUARDED = textwrap.dedent(
    '''
    import socket

    import pytest


    def swallows(call):
        try:
            call()
        except OSError:
            pass  # the code treats an unreachable network as normal, as the bot does


    def test_swallowed_dns_lookup():
        swallows(lambda: socket.getaddrinfo("registry.example.invalid", 443))


    def test_swallowed_connect():
        swallows(lambda: socket.create_connection(("192.0.2.1", 80), timeout=1))


    def test_swallowed_raw_connect_to_an_address():
        sock = socket.socket()
        sock.settimeout(1)
        swallows(lambda: sock.connect(("192.0.2.1", 80)))
        sock.close()


    def test_connect_ex_to_an_address():
        sock = socket.socket()
        sock.settimeout(1)
        sock.connect_ex(("192.0.2.1", 80))  # returns an error code, raises nothing
        sock.close()


    def test_loopback_is_open():
        server = socket.socket()
        server.bind(("127.0.0.1", 0))
        server.listen()
        client = socket.socket()
        client.connect(server.getsockname())
        client.close()
        server.close()


    def test_no_network_at_all():
        assert 1 + 1 == 2


    @pytest.mark.allow_network
    def test_marked_test_is_left_alone():
        swallows(lambda: socket.getaddrinfo("registry.example.invalid", 443))
    '''
)


@pytest.fixture(scope="module")
def nested(tmp_path_factory):
    """One real pytest run of GUARDED with the guard registered the way tests/conftest.py registers it."""

    folder = tmp_path_factory.mktemp("guarded")
    (folder / "conftest.py").write_text("from tests.network_guard import no_network  # noqa: F401\n", encoding="utf-8")
    (folder / "pytest.ini").write_text("[pytest]\nmarkers =\n    allow_network: needs the network\n", encoding="utf-8")
    (folder / "test_guarded.py").write_text(GUARDED, encoding="utf-8")
    env = {**os.environ, "PYTHONPATH": str(ROOT), "PYTHONUTF8": "1"}
    done = subprocess.run([sys.executable, "-m", "pytest", "-p", "no:cacheprovider", "-rA", "--tb=short",
                           "-c", str(folder / "pytest.ini"), "--rootdir", str(folder), str(folder)],
                          cwd=folder, env=env, capture_output=True, text=True, encoding="utf-8", timeout=120)
    return done.stdout + done.stderr


def outcome(output, name):
    """FAILED / ERROR / PASSED / MISSING of one test from `pytest -rA`'s summary lines.

    pytest reports the call and the teardown separately: a test that passes and then fails in the guard's teardown has
    a PASSED line and an ERROR line, and the worse one is its outcome.
    """

    seen = {line.split(" ")[0] for line in output.splitlines()
            if line.split(" ")[0] in {"PASSED", "FAILED", "ERROR"} and name in line}
    for bad in ("FAILED", "ERROR"):
        if bad in seen:
            return bad
    return "PASSED" if "PASSED" in seen else "MISSING"


class TestGuardedRun:
    def test_a_swallowed_dns_lookup_fails_the_test_anyway(self, nested):
        assert outcome(nested, "test_swallowed_dns_lookup") in {"FAILED", "ERROR"}, nested
        assert "DNS lookup registry.example.invalid" in nested

    def test_a_swallowed_connect_fails_the_test_anyway(self, nested):
        assert outcome(nested, "test_swallowed_connect") in {"FAILED", "ERROR"}, nested

    def test_the_failure_says_how_to_fix_it(self, nested):
        assert "fake the call" in nested and "allow_network" in nested

    def test_loopback_and_pure_tests_pass(self, nested):
        assert outcome(nested, "test_loopback_is_open") == "PASSED", nested
        assert outcome(nested, "test_no_network_at_all") == "PASSED", nested

    def test_a_marked_test_is_left_alone(self, nested):
        assert outcome(nested, "test_marked_test_is_left_alone") == "PASSED", nested

    def test_a_raw_connect_and_a_connect_ex_are_recorded_too(self, nested):
        assert outcome(nested, "test_swallowed_raw_connect_to_an_address") in {"FAILED", "ERROR"}, nested
        assert outcome(nested, "test_connect_ex_to_an_address") in {"FAILED", "ERROR"}, nested
        assert "connect 192.0.2.1" in nested

    def test_exactly_the_four_attempts_failed(self, nested):
        failed = [n for n in ("test_swallowed_dns_lookup", "test_swallowed_connect",
                              "test_swallowed_raw_connect_to_an_address", "test_connect_ex_to_an_address")
                  if outcome(nested, n) in {"FAILED", "ERROR"}]
        assert len(failed) == 4, nested
        assert "7 passed" in nested and "4 errors" in nested, nested  # the call phases pass, the guard's teardown errors
