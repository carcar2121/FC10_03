"""Resolución segura de imágenes locales y marcadores de posición (sin tocar los archivos originales)."""
from __future__ import annotations

import base64
import io
from functools import lru_cache
from pathlib import Path
from xml.sax.saxutils import escape as xml_escape

from PIL import Image

from config import settings

EXTENSIONS = (".jpg", ".jpeg", ".png", ".webp", ".gif", ".svg")
MAX_WIDTH = 1600


def _b64(data: bytes, mime: str) -> str:
    return f"data:{mime};base64,{base64.b64encode(data).decode('ascii')}"


def is_inside(path: Path, base: Path) -> bool:
    """True si `path` está dentro de `base` (evita rutas tipo ../../archivo)."""
    try:
        path.resolve().relative_to(base.resolve())
        return True
    except (ValueError, OSError):
        return False


@lru_cache(maxsize=256)
def _data_uri(path_str: str, mtime: float, max_width: int) -> str | None:
    path = Path(path_str)
    try:
        if path.suffix.lower() == ".svg":
            return _b64(path.read_bytes(), "image/svg+xml")
        with Image.open(path) as im:
            im.load()
            if im.width > max_width:
                im = im.resize((max_width, round(im.height * max_width / im.width)), Image.LANCZOS)
            buf = io.BytesIO()
            if im.mode in ("RGBA", "LA", "P") or path.suffix.lower() == ".png":
                im.convert("RGBA").save(buf, "PNG", optimize=True)
                return _b64(buf.getvalue(), "image/png")
            im.convert("RGB").save(buf, "JPEG", quality=86, optimize=True)
            return _b64(buf.getvalue(), "image/jpeg")
    except Exception:
        return None


def image_data_uri(path: Path | None, max_width: int = MAX_WIDTH) -> str | None:
    """Devuelve la imagen como data URI o None si no existe / no se puede leer."""
    if path is None or not path.is_file() or path.suffix.lower() not in EXTENSIONS:
        return None
    return _data_uri(str(path), path.stat().st_mtime, max_width)


def find_asset(folder: str, stem: str) -> Path | None:
    """Busca assets/<folder>/<stem>.(jpg|png|...). Reemplazar la imagen = reemplazar el archivo."""
    base = settings.ASSETS_DIR / folder
    for ext in EXTENSIONS:
        candidate = base / f"{stem}{ext}"
        if candidate.is_file():
            return candidate
    return None


def placeholder_uri(label: str = "Imagen pendiente", width: int = 1200, height: int = 800, dark: bool = False) -> str:
    """Marcador limpio en SVG. No es una foto histórica: solo indica dónde irá una imagen."""
    bg, fg, line = ("#0E2A4F", "#8FB3E8", "#1B3B66") if dark else ("#E9EEF5", "#6C7B90", "#D5DDE8")
    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" preserveAspectRatio="xMidYMid slice">'
        f'<rect width="{width}" height="{height}" fill="{bg}"/>'
        f'<circle cx="{width / 2}" cy="{height / 2 - 30}" r="{min(width, height) * 0.16}" fill="none" stroke="{line}" stroke-width="6"/>'
        f'<path d="M{width / 2 - 60} {height / 2 - 30} h120 M{width / 2} {height / 2 - 90} v120" stroke="{line}" stroke-width="6"/>'
        f'<text x="{width / 2}" y="{height / 2 + min(width, height) * 0.27}" text-anchor="middle" '
        f'font-family="Arial, Helvetica, sans-serif" font-size="{max(22, width // 38)}" fill="{fg}">{xml_escape(label)}</text></svg>'
    )
    return _b64(svg.encode("utf-8"), "image/svg+xml")


@lru_cache(maxsize=4)
def _logo_uri(variant: str, mtime: float) -> str | None:
    path = settings.LOGO_PATH
    try:
        with Image.open(path) as im:
            gray = im.convert("L")
            # Recorte automático de los márgenes blancos (solo en memoria; el PNG original no cambia).
            bbox = gray.point(lambda p: 255 if p < 200 else 0).getbbox()
            pad = 12
            if bbox:
                bbox = (max(0, bbox[0] - pad), max(0, bbox[1] - pad), min(im.width, bbox[2] + pad), min(im.height, bbox[3] + pad))
            if variant == "white":
                g = gray.crop(bbox) if bbox else gray
                alpha = g.point(lambda p: max(0, min(255, int((255 - p) * 1.15))))
                out = Image.new("RGBA", g.size, (255, 255, 255, 0))
                out.putalpha(alpha)
            else:
                out = im.convert("RGB").crop(bbox) if bbox else im.convert("RGB")
            buf = io.BytesIO()
            out.save(buf, "PNG", optimize=True)
            return _b64(buf.getvalue(), "image/png")
    except Exception:
        return None


def favicon_image() -> Image.Image | None:
    """Ícono de pestaña: el logo (sin modificar su forma) en blanco sobre azul marino. Se genera en memoria."""
    uri = logo_uri(on_dark=True) if settings.LOGO_ON_DARK == "white" else None
    try:
        if uri is None:
            return None
        logo = Image.open(io.BytesIO(base64.b64decode(uri.split(",", 1)[1]))).convert("RGBA")
        size = 128
        canvas = Image.new("RGBA", (size, size), settings.PALETTE["navy"])
        scale = (size - 20) / logo.width
        logo = logo.resize((size - 20, max(1, round(logo.height * scale))), Image.LANCZOS)
        canvas.alpha_composite(logo, (10, (size - logo.height) // 2))
        return canvas
    except Exception:
        return None


def logo_uri(on_dark: bool = True) -> str | None:
    if not settings.LOGO_PATH.is_file():
        return None
    variant = settings.LOGO_ON_DARK if on_dark and settings.LOGO_ON_DARK == "white" else "original"
    return _logo_uri(variant, settings.LOGO_PATH.stat().st_mtime)
