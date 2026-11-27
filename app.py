"""FC10 · La enciclopedia de la historia del fútbol.

Ejecutar en Windows:   py -m streamlit run app.py

La navegación vive en la URL (?p=<página>), de modo que cada página se puede compartir.
"""
from __future__ import annotations

import streamlit as st

from config import settings
from utils.images import favicon_image
from utils.text import esc

PARAM_KEYS = ("p", "c", "y", "s", "k")


def _params() -> dict:
    return {k: st.query_params.get(k) for k in PARAM_KEYS}


def _page_title(params: dict) -> str:
    """Título de la pestaña según la página. Si algo falla, se usa el título general."""
    base = f"{settings.SITE_NAME} · {settings.SITE_TAGLINE}"
    try:
        page = params.get("p") or "inicio"
        labels = {pid: label.title() for pid, label in settings.NAV}
        if page == "articulo" and params.get("s"):
            from services import repository as repo
            art = repo.get_content().articles.get(params["s"])
            return f"{art.title} · {settings.SITE_NAME}" if art else base
        if page == "perfil" and params.get("s"):
            from services import repository as repo
            prof = repo.get_content().profile(params.get("k") or "", params["s"])
            return f"{prof.name} · {settings.SITE_NAME}" if prof else base
        if page in labels and page != "inicio":
            return f"{labels[page]} · {settings.SITE_NAME}"
    except Exception:
        pass
    return base


params = _params()
st.set_page_config(page_title=_page_title(params), page_icon=favicon_image(), layout="wide", initial_sidebar_state="collapsed")

# Los módulos que usan Streamlit se importan después de set_page_config.
from components import blocks as b  # noqa: E402
from components.layout import footer, inject_css, navbar, render_html  # noqa: E402
from services import repository as repo  # noqa: E402
from utils.links import url  # noqa: E402
from views import articulo, comunidad, estadisticas, historia, inicio, nosotros, palmares, perfil  # noqa: E402

ROUTES = {
    "inicio": inicio.render, "nosotros": nosotros.render, "palmares": palmares.render,
    "estadisticas": estadisticas.render, "comunidad": comunidad.render,
    # Páginas internas: se llega a ellas desde enlaces, no desde la barra.
    "historia": historia.render, "articulo": articulo.render, "perfil": perfil.render,
}


def main() -> None:
    inject_css()
    page = params.get("p") or "inicio"
    active = page if page in dict(settings.NAV) else settings.INTERNAL_PAGES.get(page, "inicio")
    navbar(active)

    try:
        records = repo.get_records()
        problems = [e for report in repo.get_reports() for e in report.errors]
        if records.empty:
            detail = " ".join(problems) or "La base de datos no contiene registros."
            render_html(b.empty_state("No se pudo cargar el archivo", detail, ("Volver al inicio", url("inicio"))))
        elif page in ROUTES:
            ROUTES[page](params)
        else:
            render_html(b.empty_state("Página no encontrada", "El enlace no corresponde a ninguna página de FC10.", ("Volver al inicio", url("inicio"))))
    except Exception as exc:  # error inesperado: mensaje útil y sin romper el diseño
        render_html(b.empty_state("Algo salió mal al cargar esta página",
                                  f"Detalle técnico para el administrador: {type(exc).__name__}: {exc}", ("Volver al inicio", url("inicio"))))
    footer()


main()
