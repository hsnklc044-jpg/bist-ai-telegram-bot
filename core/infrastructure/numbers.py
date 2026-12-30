"""Numbers typed by the user, in Turkish or in dotted-decimal form."""

from __future__ import annotations

import math
import re

# "1.250" and "12.500.000": a dot before groups of exactly three digits separates thousands.
# A leading zero ("0.125") is a decimal point.
_THOUSANDS = re.compile(r"-?[1-9]\d{0,2}(\.\d{3})+")


def parse_tr_number(text: str) -> float:
    """"1.250,5", "240,5", "1.250" (= 1250) and "240.5"; ValueError for anything not finite."""

    s = text.strip().replace(" ", "")
    if "," in s:
        if "." in s[s.index(","):]:  # "1,250.50": English grouping must not be read as 1.2505
            raise ValueError(f"not a Turkish number: {text!r}")
        s = s.replace(".", "").replace(",", ".")
    elif _THOUSANDS.fullmatch(s):
        s = s.replace(".", "")
    value = float(s)
    if not math.isfinite(value):
        raise ValueError(f"not a finite number: {text!r}")
    return value
