"""Bloques HTML reutilizables (tarjetas, rejillas, gráficas, tablas). Sin dependencia de Streamlit.

Regla de seguridad: TODO texto dinámico pasa por `esc()`. El HTML se devuelve en una sola línea
(sin sangrías ni líneas en blanco) para que Markdown no lo interprete como bloque de código.
"""
from __future__ import annotations

from typing import Iterable

import pandas as pd

from config import settings
from utils.images import find_asset, image_data_uri, placeholder_uri
from utils.links import article_url, palmares_url, profile_url, record_url
from utils.text import esc, format_date_es


def one_line(html_text: str) -> str:
    # Sin líneas en blanco ni sangrías (Markdown las leería como bloque de código); un espacio conserva los saltos suaves.
    return " ".join(line.strip() for line in html_text.splitlines() if line.strip())


def heading(level: int, text: str, cls: str = "") -> str:
    return f'<h{level} class="fc10-h{level} {cls}">{esc(text)}</h{level}>'


def eyebrow(text: str, light: bool = False) -> str:
    return f'<p class="fc10-eyebrow{" light" if light else ""}">{esc(text)}</p>'


def button(label: str, href: str, ghost: bool = False, external: bool = False) -> str:
    target = ' target="_blank" rel="noopener noreferrer"' if external else ' target="_self"'
    return f'<a class="fc10-btn{" ghost" if ghost else ""}" href="{esc(href)}"{target}>{esc(label)}</a>'


def image(path, alt: str, label: str = "Imagen pendiente", dark: bool = False, w: int = 1200, h: int = 800, max_width: int = 1600) -> str:
    """<img> con la imagen real o, si falta, un marcador limpio. El alt siempre es descriptivo."""
    uri = image_data_uri(path, max_width) if path else None
    uri = uri or placeholder_uri(label, w, h, dark)
    return f'<img src="{uri}" alt="{esc(alt)}" loading="lazy">'


def media(path, alt: str, label: str = "Imagen pendiente", dark: bool = False, extra_cls: str = "") -> str:
    return f'<div class="fc10-media {extra_cls}">{image(path, alt, label, dark)}</div>'


def stat(number: str, label: str) -> str:
    return f'<div class="fc10-stat"><div class="fc10-stat-num">{esc(number)}</div><div class="fc10-stat-label">{esc(label)}</div></div>'


def stats_grid(items: Iterable[tuple[str, str]]) -> str:
    return '<div class="fc10-stats">' + "".join(stat(n, l) for n, l in items) + "</div>"


def feature(title: str, text: str, badge: tuple[str, str] | None = None) -> str:
    b = f'<span class="fc10-badge {esc(badge[0])}">{esc(badge[1])}</span>' if badge else ""
    return f'<div class="fc10-feature">{b}<h4 class="fc10-h4">{esc(title)}</h4><p>{esc(text)}</p></div>'


def grid(cards: Iterable[str], cls: str = "") -> str:
    return f'<div class="fc10-grid {cls}">' + "".join(cards) + "</div>"


def note(text: str) -> str:
    return f'<div class="fc10-note">{esc(text)}</div>'


def empty_state(title: str, text: str, action: tuple[str, str] | None = None) -> str:
    act = f'<div style="margin-top:22px">{button(action[0], action[1])}</div>' if action else ""
    return f'<div class="fc10-empty"><h3 class="fc10-h3">{esc(title)}</h3><p>{esc(text)}</p>{act}</div>'


def record_card(record: dict, has_story: bool = True) -> str:
    """Tarjeta del Palmarés: año/temporada (azul), ganador (negrita) y enlace «Ver la historia»."""
    status = record["status"]
    name_cls = "fc10-record-name" + ("" if status == "winner" else " status")
    if status == "winner":
        foot = f'<a class="fc10-link" href="{esc(record_url(record["collection_id"], record["year"]))}" target="_self">Ver la historia →</a>'
        if not has_story:
            foot += '<div class="fc10-muted">Historia en preparación</div>'
    else:
        foot = '<span class="fc10-muted">Sin historia asociada</span>'
    return (f'<div class="fc10-card fc10-record"><div class="fc10-record-year">{esc(record["season_label"])}</div>'
            f'<div class="{name_cls}">{esc(record["winner"])}</div><div class="fc10-record-foot">{foot}</div></div>')


def collection_card(collection: settings.Collection, records_count: int, year_min: int | None, year_max: int | None) -> str:
    img = media(find_asset("collections", collection.id), f"Colección {collection.label}", collection.label, dark=True)
    cover = f"{records_count} ediciones · {year_min}–{year_max}" if records_count else "Sin registros todavía"
    return (f'<a class="fc10-collection" href="{esc(palmares_url(collection.id))}" target="_self">{img}'
            f'<div class="fc10-collection-body"><h3 class="fc10-h3">{esc(collection.label)}</h3>'
            f'<p>{esc(collection.blurb)}</p><p style="margin-top:6px !important">{esc(cover)}</p>'
            f'<span class="fc10-link">Explorar →</span></div></a>')


def article_card(article) -> str:
    img = media(article.main_image, f"Imagen principal: {article.title}", "Imagen pendiente")
    date = f'<p class="fc10-muted" style="font-size:13px;margin-top:8px !important">{esc(format_date_es(article.date))}</p>' if article.date else ""
    sub = f"<p>{esc(article.subtitle)}</p>" if article.subtitle else ""
    return (f'<a class="fc10-collection" href="{esc(article_url(article.slug))}" target="_self">{img}'
            f'<div class="fc10-collection-body"><p class="fc10-eyebrow" style="margin:0 0 8px">{esc(article.category)}</p>'
            f'<h3 class="fc10-h3">{esc(article.title)}</h3>{sub}{date}</div></a>')


def chips(items: list[tuple[str, str | None]]) -> str:
    """Etiquetas; las que tienen URL son enlaces, las demás se muestran sin enlace (nunca enlaces rotos)."""
    out = []
    for label, href in items:
        if href:
            out.append(f'<a class="fc10-chip" href="{esc(href)}" target="_self">{esc(label)}</a>')
        else:
            out.append(f'<span class="fc10-chip plain" title="Perfil en preparación">{esc(label)}</span>')
    return '<div class="fc10-chips">' + "".join(out) + "</div>"


def hbar_chart(items: list[tuple[str, int]], title: str = "", navy_first: bool = True) -> str:
    """Barras horizontales en HTML/CSS con la paleta FC10. `items` = [(etiqueta, valor)]."""
    if not items:
        return ""
    top = max(v for _, v in items) or 1
    rows = []
    for i, (label, value) in enumerate(items):
        cls = "fc10-bar-fill navy" if (navy_first and i == 0) else "fc10-bar-fill"
        pct = max(2.0, 100.0 * value / top)
        rows.append(f'<div class="fc10-bar-row"><div class="fc10-bar-label">{esc(label)}</div>'
                    f'<div class="fc10-bar-track"><div class="{cls}" style="width:{pct:.1f}%"></div></div>'
                    f'<div class="fc10-bar-value">{int(value)}</div></div>')
    t = f'<div class="fc10-chart-title">{esc(title)}</div>' if title else ""
    return f'<div class="fc10-chart">{t}{"".join(rows)}</div>'


def html_table(df: pd.DataFrame, numeric: Iterable[str] = (), year_col: str | None = None, index: bool = False) -> str:
    """Tabla HTML con estilo FC10. Todos los valores se escapan."""
    numeric = set(numeric)
    data = df.reset_index() if index else df
    head = "".join(f'<th class="{"num" if c in numeric else ""}">{esc(c)}</th>' for c in data.columns)
    body = []
    for _, row in data.iterrows():
        cells = []
        for c in data.columns:
            cls = "num" if c in numeric else ("year" if c == year_col else "")
            cells.append(f'<td class="{cls}">{esc(row[c])}</td>')
        body.append("<tr>" + "".join(cells) + "</tr>")
    return f'<div class="fc10-table-wrap"><table class="fc10-table"><thead><tr>{head}</tr></thead><tbody>{"".join(body)}</tbody></table></div>'


def profile_chip(kind: str, slug: str, name: str, exists: bool) -> tuple[str, str | None]:
    return (name, profile_url(kind, slug) if exists else None)
