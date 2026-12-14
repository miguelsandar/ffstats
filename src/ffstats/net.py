"""Cliente HTTP común: identificación clara, tiempos de espera y descargas."""

from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any

import httpx

USER_AGENT = "FFStats/0.1 (proyecto personal, no comercial)"


def make_client(headers: dict[str, str] | None = None, **kwargs) -> httpx.Client:
    base = {"User-Agent": USER_AGENT}
    if headers:
        base.update(headers)
    return httpx.Client(headers=base, timeout=60, follow_redirects=True, **kwargs)


def polite_get(client: httpx.Client, url: str, delay: float = 1.0, **kwargs) -> httpx.Response:
    """GET con una pausa previa para no saturar a la fuente."""
    time.sleep(delay)
    return client.get(url, **kwargs)


def download(client: httpx.Client, url: str, dest: Path, delay: float = 0.0) -> Path:
    """Descarga un fichero por streaming. Si ya existe, no lo vuelve a bajar.

    ``delay`` es la pausa previa, que solo se hace si hay que descargar de verdad.
    """
    if dest.exists() and dest.stat().st_size > 0:
        return dest
    time.sleep(delay)
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_suffix(dest.suffix + ".part")
    with client.stream("GET", url) as resp:
        resp.raise_for_status()
        with tmp.open("wb") as f:
            for chunk in resp.iter_bytes():
                f.write(chunk)
    tmp.rename(dest)
    return dest


def download_json(client: httpx.Client, url: str, dest: Path, delay: float = 0.0) -> Any:
    """Descarga (o reutiliza) un JSON y lo devuelve ya parseado."""
    return json.loads(download(client, url, dest, delay).read_text())
