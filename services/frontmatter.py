"""Lector sencillo de metadatos al inicio de un archivo Markdown (sin dependencias externas).

Formato soportado (subconjunto de YAML):

    ---
    title: Texto
    draft: false
    tags: [uno, dos]          # lista en una línea
    players:                   # lista en varias líneas
      - lionel-messi
    ---
"""
from __future__ import annotations

import re

_KEY_RE = re.compile(r"^([A-Za-z_][A-Za-z0-9_-]*)\s*:\s*(.*)$")


def _scalar(value: str):
    v = value.strip()
    if len(v) >= 2 and v[0] == v[-1] and v[0] in "\"'":
        return v[1:-1]
    low = v.lower()
    if low in ("true", "sí", "si", "yes"):
        return True
    if low in ("false", "no"):
        return False
    return v


def _inline_list(value: str) -> list[str]:
    inner = value.strip()[1:-1]
    return [str(_scalar(p)) for p in inner.split(",") if p.strip()]


def split_frontmatter(text: str) -> tuple[str | None, str]:
    text = text.lstrip("﻿")
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return None, text
    for i in range(1, len(lines)):
        if lines[i].strip() == "---":
            return "\n".join(lines[1:i]), "\n".join(lines[i + 1:]).lstrip("\n")
    return None, text


def parse_frontmatter(text: str) -> tuple[dict, str]:
    """Devuelve (metadatos, cuerpo). Sin bloque de metadatos devuelve ({}, texto)."""
    block, body = split_frontmatter(text)
    meta: dict = {}
    if block is None:
        return meta, body
    current: str | None = None
    for line in block.splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        if current is not None and line.strip().startswith("- "):
            if isinstance(meta.get(current), list):
                meta[current].append(str(_scalar(line.strip()[2:])))
            continue
        m = _KEY_RE.match(line)
        if not m:
            continue
        key, value = m.group(1).lower().replace("-", "_"), m.group(2).strip()
        if value == "":
            meta[key] = []
            current = key
        elif value.startswith("[") and value.endswith("]"):
            meta[key] = _inline_list(value)
            current = None
        else:
            meta[key] = _scalar(value)
            current = None
    return meta, body


def as_list(value) -> list[str]:
    """Normaliza un valor de metadatos a lista de textos (acepta texto suelto, lista o vacío)."""
    if value in (None, "", []):
        return []
    if isinstance(value, list):
        return [str(v).strip() for v in value if str(v).strip()]
    return [p.strip() for p in str(value).split(",") if p.strip()]
