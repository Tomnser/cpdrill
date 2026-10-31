"""Test data as shown in the UI: decoded leniently and truncated."""

from __future__ import annotations

SHOWN_BYTES = 64 * 1024


def shown(data: bytes) -> str:
    text = data[:SHOWN_BYTES].decode("utf-8", errors="replace")
    return text + "\n… (truncated)" if len(data) > SHOWN_BYTES else text
