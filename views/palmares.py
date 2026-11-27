"""Sección 3 · PALMARÉS: pestañas por colección, buscador y tarjetas de registros."""
from __future__ import annotations

import streamlit as st

from components import blocks as b
from components.layout import render_html
from config import settings
from services import database
from services import repository as repo
from utils.links import palmares_url
from utils.text import esc

GENDERS = ("Masculino", "Femenino")


def _tabs(active_id: str) -> str:
    items = "".join(
        f'<a class="fc10-tab{" active" if c.id == active_id else ""}" href="{esc(palmares_url(c.id))}" target="_self">{esc(c.tab)}</a>'
        for c in settings.COLLECTIONS)
    return f'<div class="fc10-tabs" role="tablist">{items}</div>'


def render(params: dict) -> None:
    records = repo.get_records()
    content = repo.get_content()

    requested = params.get("c")
    tab_id = requested if requested in {c.id for c in settings.COLLECTIONS} else settings.BALON.id
    if requested == settings.BALON_FEMENINO.id:
        tab_id = settings.BALON.id

    render_html(
        '<div class="fc10-page-head">' + b.eyebrow("Palmarés") + b.heading(1, "El archivo, año por año")
        + '<p class="fc10-lead">Selecciona una colección, busca un ganador y descubre la historia detrás de cada edición.</p></div>'
        + _tabs(tab_id))

    collection = settings.COLLECTION_BY_ID[tab_id]
    if tab_id == settings.BALON.id:
        gender = st.radio("Categoría del Balón de Oro", GENDERS, horizontal=True, key="balon_gender", label_visibility="collapsed")
        if gender == "Femenino":
            collection = settings.BALON_FEMENINO
        render_html('<div style="height:24px"></div>')

    coll_records = database.records_for(records, collection.id)

    # Primero el buscador (columna derecha) para poder mostrar el conteo filtrado junto al título (columna izquierda).
    left, right = st.columns([3, 2], vertical_alignment="bottom")
    with right:
        query = st.text_input("Buscar año o ganador", key=f"q_{collection.id}", placeholder="Buscar año o ganador",
                              label_visibility="collapsed", max_chars=database.MAX_QUERY_LEN)
    results = database.search_records(coll_records, query)
    total = len(coll_records)
    count_text = (f"{len(results)} de {total} registros" if query.strip() else f"{total} registros disponibles") if total else "Sin registros disponibles"
    with left:
        render_html(
            f'<div>{b.heading(2, collection.label)}<p class="fc10-p" style="margin-top:0 !important;max-width:620px">{esc(collection.intro)}</p>'
            f'<p class="fc10-count">{esc(count_text)}</p></div>')

    render_html('<div style="height:20px"></div>')
    if collection.context:
        render_html(b.note(collection.context))

    if collection.id == settings.BALON_FEMENINO.id and not total:
        render_html(b.empty_state(
            "Los registros del Balón de Oro Femenino todavía no están en el archivo",
            "FC10 no publica ediciones que no hayan sido verificadas. Esta categoría se activará cuando se incorporen "
            f"los registros confirmados (archivo data/{settings.FEMALE_CSV_PATH.name})."))
    elif not total:
        render_html(b.empty_state("Esta colección todavía no tiene registros", "Cuando se agreguen a la base de datos aparecerán aquí."))
    elif results.empty:
        render_html(b.empty_state("No encontramos resultados",
                                  f"Ninguna edición coincide con «{query.strip()}». Prueba con un año (por ejemplo 2023) o con otro nombre."))
    else:
        cards = [b.record_card(r.to_dict(), has_story=content.has_record_article(collection.id, int(r["year"])))
                 for _, r in results.iterrows()]
        render_html(b.grid(cards))
