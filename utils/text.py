"""Utilidades de texto: normalización, escape seguro, slugs y fechas en español."""
from __future__ import annotations

import html
import re
import unicodedata
from datetime import date

SLUG_RE = re.compile(r"^[a-z0-9][a-z0-9-]{0,80}$")
MESES = ("enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto",
         "septiembre", "octubre", "noviembre", "diciembre")


def esc(value: object) -> str:
    """Escapa cualquier valor para insertarlo en HTML."""
    return html.escape("" if value is None else str(value), quote=True)


def fold(value: object) -> str:
    """Minúsculas y sin acentos, para búsquedas tolerantes ("Modric" encuentra "Modrić")."""
    text = unicodedata.normalize("NFKD", "" if value is None else str(value))
    text = "".join(ch for ch in text if not unicodedata.combining(ch))
    return re.sub(r"\s+", " ", text).strip().lower()


def is_valid_slug(value: object) -> bool:
    return isinstance(value, str) and bool(SLUG_RE.match(value))


def slugify(value: str) -> str:
    text = re.sub(r"[^a-z0-9]+", "-", fold(value)).strip("-")
    return text[:80]


def format_date_es(value: object) -> str:
    """'2023-10-30' -> '30 de octubre de 2023'. Si no es una fecha válida devuelve el texto original."""
    raw = "" if value is None else str(value).strip()
    try:
        d = date.fromisoformat(raw)
    except ValueError:
        return raw
    return f"{d.day} de {MESES[d.month - 1]} de {d.year}"
