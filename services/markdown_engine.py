"""Motor de Markdown de FC10.

Seguridad: el HTML escrito dentro del Markdown se escapa (no se ejecuta). Solo se permiten enlaces
http, https, mailto, #ancla y los enlaces internos `fc10:`.

Enlaces internos:
    [Lionel Messi](fc10:player/lionel-messi)
    [Balón de Oro](fc10:competition/balon-de-oro)
    [Otra historia](fc10:article/otro-slug)
    [Edición 2023](fc10:record/balon-de-oro/2023)
Si el destino no existe, el texto se muestra sin enlace (nunca un enlace roto).

Imágenes: `![Texto alternativo](images/01-foto.jpg "Pie de foto")`. Salen exactamente en el lugar
donde se escriben. Si el archivo falta, se muestra un marcador limpio.
"""
from __future__ import annotations

from pathlib import Path
from typing import Callable

from markdown_it import MarkdownIt

from utils.images import image_data_uri, is_inside, placeholder_uri
from utils.text import esc

Resolver = Callable[[str, str], "str | None"]  # (tipo, resto) -> URL interna o None
ALLOWED_SCHEMES = ("http://", "https://", "mailto:", "#", "fc10:")


def _image_rule(tokens, idx, options, env):
    token = tokens[idx]
    src = token.attrGet("src") or ""
    alt = token.content or ""
    caption = token.attrGet("title") or ""
    base: Path | None = env.get("base_dir")
    uri = None
    if base is not None and src and not src.startswith(("http://", "https://", "data:", "//")):
        target = (base / src).resolve()
        if is_inside(target, base):
            uri = image_data_uri(target)
    missing = uri is None
    if missing:
        env.setdefault("missing_images", []).append(src)
        uri = placeholder_uri("Imagen pendiente", 1200, 675)
    cap = f"<figcaption>{esc(caption)}</figcaption>" if caption else ""
    cls = "fc10-figure fc10-figure-missing" if missing else "fc10-figure"
    return f'<figure class="{cls}"><img src="{uri}" alt="{esc(alt)}" loading="lazy">{cap}</figure>'


def _para_open(tokens, idx, options, env):
    nxt = tokens[idx + 1] if idx + 1 < len(tokens) else None
    if nxt is not None and nxt.type == "inline" and nxt.children and len(nxt.children) == 1 and nxt.children[0].type == "image":
        return ""  # un párrafo con solo una imagen se convierte en <figure>, sin <p> alrededor
    return "<p>"


def _para_close(tokens, idx, options, env):
    prev = tokens[idx - 1] if idx > 0 else None
    if prev is not None and prev.type == "inline" and prev.children and len(prev.children) == 1 and prev.children[0].type == "image":
        return "\n"
    return "</p>\n"


def build_md(resolver: Resolver | None = None) -> MarkdownIt:
    md = MarkdownIt("commonmark", {"html": False, "linkify": False, "breaks": False}).enable("table")
    md.renderer.rules["image"] = _image_rule
    md.renderer.rules["paragraph_open"] = _para_open
    md.renderer.rules["paragraph_close"] = _para_close

    def fix_links(state):
        for block in state.tokens:
            if block.type != "inline" or not block.children:
                continue
            kids = block.children
            for i, tok in enumerate(kids):
                if tok.type != "link_open":
                    continue
                href = tok.attrGet("href") or ""
                close = next((k for k in kids[i + 1:] if k.type == "link_close"), None)
                if href.startswith("fc10:"):
                    kind, _, rest = href[5:].partition("/")
                    target = resolver(kind, rest) if resolver else None
                    if target:
                        tok.attrs = {"href": target, "target": "_self", "class": "fc10-link"}
                        continue
                    tok.tag, tok.attrs = "span", {"class": "fc10-link-missing", "title": "Esta página todavía está en preparación"}
                elif href.lower().startswith(("http://", "https://")):
                    tok.attrs = {"href": href, "target": "_blank", "rel": "noopener noreferrer", "class": "fc10-link-ext"}
                    continue
                elif href.lower().startswith(("mailto:", "#")):
                    continue
                else:  # esquema no permitido o ruta relativa: se neutraliza
                    tok.tag, tok.attrs = "span", {"class": "fc10-link-missing"}
                if close is not None:
                    close.tag = "span"

    md.core.ruler.push("fc10_links", fix_links)
    return md


def render_markdown(text: str, base_dir: Path | None = None, resolver: Resolver | None = None) -> tuple[str, list[str]]:
    """Convierte Markdown a HTML seguro. Devuelve (html, lista de imágenes no encontradas)."""
    env: dict = {"base_dir": base_dir.resolve() if base_dir else None}
    html_out = build_md(resolver).render(text or "", env)
    return html_out, env.get("missing_images", [])


def first_h1(text: str) -> str | None:
    for line in (text or "").splitlines():
        if line.startswith("# "):
            return line[2:].strip()
    return None


def has_sources_section(text: str) -> bool:
    return any(line.strip().lower().lstrip("# ").startswith(("fuentes", "referencias")) and line.lstrip().startswith("#")
               for line in (text or "").splitlines())
