"""S190 B1 (auditor's note, 24.12.2026): the 21:00 summary cut a version title with an inner bracket: "S189 (4"."""

from pathlib import Path

import pytest

from core.otonom import changelog_title

MISSING = "CHANGELOG'da başlık yok"
HEADS = """# x
## v1.2.3 – 23.12.2026 (S189 (4): çıktı yazan her komut önce utf8_output çağırır)
- satır (başka)
## v1.2.4 – 24.12.2026 (düz başlık)
## v1.2.5 – 25.12.2026 (a (b) c (d)) sonek (e)
## v1.2.6 – 26.12.2026 (kapanmayan (iç) başlık
## v1.2.7 – 27.12.2026
- (gövde)
"""


@pytest.mark.parametrize("version, title", [
    ("1.2.3", "S189 (4): çıktı yazan her komut önce utf8_output çağırır"),
    ("1.2.4", "düz başlık"),
    ("1.2.5", "a (b) c (d)"),
    ("1.2.6", MISSING),
    ("1.2.7", MISSING),
    ("1.2", MISSING),
])
def test_title_keeps_inner_brackets(version, title):
    assert changelog_title(version, HEADS) == title


def test_real_changelog_s189():
    text = (Path(__file__).resolve().parents[1] / "CHANGELOG.md").read_text(encoding="utf-8")
    assert changelog_title("0.99.189", text).startswith("S189 (4): ")
