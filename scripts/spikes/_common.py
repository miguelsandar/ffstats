"""Utilidades compartidas por los scripts de prueba de fuentes (fase 0)."""

import json
from datetime import UTC, datetime
from typing import Any

from ffstats.paths import spike_dir


def save_result(name: str, result: dict[str, Any]) -> None:
    """Guarda el resultado de una prueba en data/fase0/<name>.json."""
    result = {"checked_at": datetime.now(UTC).isoformat(timespec="seconds"), **result}
    path = spike_dir() / f"{name}.json"
    path.write_text(json.dumps(result, indent=2, ensure_ascii=False, default=str))
    print(f"\nResultado guardado en {path}")


def table(rows: list[dict[str, Any]], columns: list[str]) -> None:
    """Imprime una tabla Markdown sencilla."""
    print("| " + " | ".join(columns) + " |")
    print("|" + "---|" * len(columns))
    for row in rows:
        print("| " + " | ".join(str(row.get(c, "")) for c in columns) + " |")
