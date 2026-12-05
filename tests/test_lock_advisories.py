"""
Locked packages with a known advisory (DECISIONS K-142, the owner's approval 05.12.2026). The weekly
pip-audit run (.github/workflows/security.yml) was red on 16.11, 23.11 and 30.11.2026 for the two pins
below. Each entry is the first version that carries the fix, so the lock cannot fall back below it,
for example when it is regenerated with pip freeze from an older environment.
"""

import unittest
from pathlib import Path

from packaging.version import Version

ROOT = Path(__file__).resolve().parents[1]

FIXED = {
    # GHSA-mf5v-w3w3-f6cg (CVE-2026-126360): traceparent extraction in quadratic time
    "opentelemetry-api": "1.45.2",
    # GHSA-mmhr-3c5m-f64f (CVE-2026-126190): descendant combinator in polynomial time
    "soupsieve": "4.0",
}


def pins() -> dict[str, str]:
    found = {}
    for raw in (ROOT / "requirements.lock").read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if line and not line.startswith("#"):
            name, _, version = line.partition("==")
            found[name.strip().lower().replace("_", "-")] = version.strip()
    return found


class LockAdvisoryTest(unittest.TestCase):
    def test_pins_carry_the_fix(self):
        found = pins()
        for name, fixed in FIXED.items():
            with self.subTest(package=name):
                self.assertIn(name, found)
                self.assertGreaterEqual(Version(found[name]), Version(fixed),
                                        f"{name}=={found[name]} is below {fixed}, the first version with the fix")


if __name__ == "__main__":
    unittest.main()
