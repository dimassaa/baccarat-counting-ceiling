"""One formatter for every committed summary.

Byte-identical reproduction requires that every float in every CSV is rendered
by the same function; a second formatting path would eventually disagree.
"""

from __future__ import annotations

import csv
import math
from pathlib import Path


def fmt(value) -> str:
    """Render a summary cell as text: ``%.12g`` floats, ``true``/``false`` bools."""
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, str):
        return value
    if isinstance(value, (int,)):
        return str(value)
    if value is None:
        return ""
    try:
        f = float(value)
    except (TypeError, ValueError):
        return str(value)
    if math.isnan(f):
        return "nan"
    if math.isinf(f):
        return "inf" if f > 0 else "-inf"
    if f.is_integer() and isinstance(value, int):
        return str(int(f))
    return f"{f:.12g}"


def write_csv(path, columns, rows) -> Path:
    """Write ``rows`` (dicts) with exactly ``columns``, ``\\n`` line endings."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.writer(fh, lineterminator="\n", quoting=csv.QUOTE_MINIMAL)
        writer.writerow(columns)
        for row in rows:
            writer.writerow([fmt(row[c]) for c in columns])
    return path
