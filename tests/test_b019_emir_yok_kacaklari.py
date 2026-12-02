"""B-019 (denetim 28.11.2026): the "no order leaves the code" scan (K-54) missed ways to send an HTTP write.

`tests/test_no_orders.py::test_http_post_only_where_allowed` only sees a CALL of the form `X.post(...)`. Today's
real counter-example: `core/reports/daily.py` sends Telegram messages with `post = post or httpx.post`, a
REFERENCE, then `post(url, ...)`; the scan never sees it, so its docstring ("the only HTTP POST is the KAP search")
was wrong. This file closes the bypass forms the audit named, without touching the old test:

  A. a reference (not a call) to a write method of an HTTP library, or `from httpx import post`;
  B. `request("POST", ...)`, `Request("PUT", ...)`, `method="PATCH"` and friends;
  C. `urlopen(url, data=...)` / `Request(url, data=...)`, which turns a GET into a POST;
  D. the files that may send a write are named, and each may name only its own host
     (KAP search: www.kap.org.tr, Telegram messages: api.telegram.org).

Limits (said openly): a URL built from variables or concatenation is invisible to D; a write sent through a library
that is not listed (e.g. the python-telegram-bot request object) is out of reach of any AST scan. The scan is a net,
not a proof; the owner-visible guarantee stays "no broker SDK, no order endpoint, paper books offline" (K-54).
"""

import ast
import unittest
from urllib.parse import urlparse

from tests.test_no_orders import SOURCES, _rel, _tree

WRITE_METHODS = {"post", "put", "patch", "delete"}
HTTP_LIBS = {"httpx", "requests", "aiohttp", "urllib3"}
REQUEST_CALLS = {"request", "stream", "send", "Request", "urlopen"}
WRITE_VERBS = {"post", "put", "patch", "delete"}
# reviewed files that may send an HTTP write, and the only host each may name (non-trading endpoints)
REVIEWED = {
    "core/market/kap.py": {"www.kap.org.tr"},  # disclosure search: a POST with a query body, reads only
    "core/reports/daily.py": {"api.telegram.org"},  # Telegram sendMessage: the owner's own bot chat
}


def _root(node):
    while isinstance(node, ast.Attribute):
        node = node.value
    return node.id if isinstance(node, ast.Name) else None


def write_references(tree):
    """Lines that name a write method of an HTTP library, called or not, or import one by name."""

    found = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Attribute) and node.attr in WRITE_METHODS and _root(node.value) in HTTP_LIBS:
            found.append(node.lineno)
        elif isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
            if node.module.split(".")[0] in HTTP_LIBS and any(a.name in WRITE_METHODS for a in node.names):
                found.append(node.lineno)
    return found


def write_verb_calls(tree):
    """Lines of request/send style calls that pass a write verb as a string, or a body to urlopen/Request."""

    found = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        name = node.func.attr if isinstance(node.func, ast.Attribute) else getattr(node.func, "id", "")
        if name not in REQUEST_CALLS:
            continue
        args = list(node.args) + [k.value for k in node.keywords if k.arg == "method"]
        verbs = [a.value.lower() for a in args if isinstance(a, ast.Constant) and isinstance(a.value, str)]
        has_body = name in {"urlopen", "Request"} and any(
            k.arg == "data" and not (isinstance(k.value, ast.Constant) and k.value.value is None)
            for k in node.keywords
        )
        if set(verbs) & WRITE_VERBS or has_body:
            found.append(node.lineno)
    return found


def hosts(tree):
    """Hosts of every http(s) literal, including the fixed start of an f-string."""

    found = set()
    for node in ast.walk(tree):
        text = None
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            text = node.value
        elif isinstance(node, ast.JoinedStr) and node.values and isinstance(node.values[0], ast.Constant):
            text = node.values[0].value
        if isinstance(text, str) and text.lower().startswith(("http://", "https://", "wss://")):
            found.add(urlparse(text).netloc)
    return found


class WriteScanTest(unittest.TestCase):
    def test_http_writes_only_in_reviewed_files(self):
        where = {_rel(p) for p in SOURCES if write_references(_tree(p))}
        self.assertLessEqual(where, set(REVIEWED), "an HTTP write appears outside the reviewed files")

    def test_reviewed_files_exist_and_still_send(self):
        for rel in REVIEWED:  # a stale list would hide a later move of the code
            path = next(p for p in SOURCES if _rel(p) == rel)
            self.assertTrue(write_references(_tree(path)), f"{rel} no longer sends a write: update REVIEWED")

    def test_reviewed_files_name_only_their_own_host(self):
        for rel, allowed in REVIEWED.items():
            path = next(p for p in SOURCES if _rel(p) == rel)
            self.assertEqual(hosts(_tree(path)) - allowed, set(), rel)

    def test_no_request_call_carries_a_write_verb_or_body(self):
        bad = [f"{_rel(p)}:{n}" for p in SOURCES for n in write_verb_calls(_tree(p))]
        self.assertEqual(bad, [])


class ScannerCatchesEachBypassTest(unittest.TestCase):
    def references(self, code):
        return write_references(ast.parse(code))

    def verbs(self, code):
        return write_verb_calls(ast.parse(code))

    def test_alias_reference_is_caught(self):
        self.assertEqual(self.references("post = post or httpx.post\n"), [1])

    def test_import_by_name_is_caught(self):
        self.assertEqual(self.references("from httpx import post\n"), [1])
        self.assertEqual(self.references("from requests import put as send_it\n"), [1])

    def test_delete_and_patch_references_are_caught(self):
        self.assertEqual(self.references("f = requests.delete\ng = aiohttp.patch\n"), [1, 2])

    def test_request_with_a_write_verb_is_caught(self):
        self.assertEqual(self.verbs('httpx.request("POST", url)\n'), [1])
        self.assertEqual(self.verbs('client.send(httpx.Request("PUT", url))\n'), [1])
        self.assertEqual(self.verbs('client.request(method="patch", url=u)\n'), [1])

    def test_urlopen_with_a_body_is_caught(self):
        self.assertEqual(self.verbs("urllib.request.urlopen(url, data=b'x')\n"), [1])
        self.assertEqual(self.verbs("urllib.request.Request(url, data=payload)\n"), [1])

    def test_reads_are_not_flagged(self):
        code = (
            "get = requests.get\n"
            "httpx.get(url)\n"
            'httpx.request("GET", url)\n'
            "urllib.request.urlopen(url, timeout=15)\n"
            "urllib.request.Request(url, headers=h)\n"
            "urllib.request.Request(url, data=None)\n"
        )
        self.assertEqual(self.references(code), [])
        self.assertEqual(self.verbs(code), [])

    def test_host_of_an_fstring_is_read_from_its_fixed_start(self):
        tree = ast.parse('u = f"https://api.telegram.org/bot{token}/sendMessage"\n')
        self.assertEqual(hosts(tree), {"api.telegram.org"})


if __name__ == "__main__":
    unittest.main()
