"""Enlaces internos de FC10. Toda la navegación vive en parámetros de la URL (?p=...), por lo que
cada página se puede compartir y abrir directamente."""
from __future__ import annotations

from urllib.parse import urlencode

from utils.text import is_valid_slug


def url(page: str, **params: object) -> str:
    q = {"p": page, **{k: v for k, v in params.items() if v not in (None, "")}}
    return "?" + urlencode(q)


def palmares_url(collection_id: str | None = None) -> str:
    return url("palmares", c=collection_id)


def record_url(collection_id: str, year: int) -> str:
    return url("historia", c=collection_id, y=int(year))


def article_url(slug: str) -> str:
    return url("articulo", s=slug)


def profile_url(kind: str, slug: str) -> str:
    return url("perfil", k=kind, s=slug)


def safe_slug(value: object) -> str | None:
    """Devuelve el slug si es válido; None en caso contrario (evita rutas maliciosas)."""
    return value if is_valid_slug(value) else None


def safe_year(value: object) -> int | None:
    try:
        year = int(str(value))
    except (TypeError, ValueError):
        return None
    return year if 1800 <= year <= 2200 else None
