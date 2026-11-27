"""Estructura común del sitio: CSS global, barra de navegación y pie de página."""
from __future__ import annotations

from datetime import date

import streamlit as st

from components.blocks import one_line
from config import settings
from utils.images import logo_uri
from utils.links import url
from utils.text import esc


def render_html(html_text: str) -> None:
    """Único punto donde se inyecta HTML propio de FC10. Todo texto dinámico ya viene escapado por los bloques."""
    st.markdown(one_line(html_text), unsafe_allow_html=True)


def inject_css() -> None:
    css = (settings.STYLES_DIR / "main.css").read_text(encoding="utf-8")
    st.markdown(f"<style>{css}</style>", unsafe_allow_html=True)


def _logo_html() -> str:
    uri = logo_uri(on_dark=True)
    if uri is None:  # solo si la imagen no carga se usa el texto
        return f'<span class="fc10-logo-text">{esc(settings.SITE_NAME)}</span>'
    pill = " fc10-logo-pill" if settings.LOGO_ON_DARK != "white" else ""
    return f'<span class="{pill.strip()}"><img src="{uri}" alt="FC10, la enciclopedia de la historia del fútbol"></span>'


def navbar(active: str) -> None:
    links = "".join(
        f'<a class="fc10-nav-link{" active" if pid == active else ""}" href="{esc(url(pid))}" target="_self">{esc(label)}</a>'
        for pid, label in settings.NAV)
    render_html(
        f'<nav class="fc10-nav" aria-label="Navegación principal"><div class="fc10-nav-inner">'
        f'<a class="fc10-logo" href="{esc(url("inicio"))}" target="_self">{_logo_html()}</a>'
        f'<div class="fc10-nav-links">{links}</div></div></nav>')


def footer() -> None:
    links = "".join(f'<a href="{esc(url(pid))}" target="_self">{esc(label)}</a>' for pid, label in settings.NAV)
    render_html(
        f'<footer class="fc10-footer"><div class="fc10-footer-inner"><div>{_logo_html()}'
        f'<p>{esc(settings.SITE_TAGLINE)}. Un archivo que prioriza la precisión histórica y distingue entre lo verificado y lo pendiente.</p></div>'
        f'<div class="fc10-footer-links">{links}</div></div>'
        f'<p class="fc10-footer-copy">© {date.today().year} FC10 · Todos los textos son de redacción propia.</p></footer>')
