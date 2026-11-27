"""Sección 4 · RÉCORDS Y ESTADÍSTICAS. Todo se calcula a partir de los registros cargados."""
from __future__ import annotations

import pandas as pd
import streamlit as st

from components import blocks as b
from components.layout import render_html
from config import settings
from services import repository as repo
from services import statistics
from utils.text import fold


def _section(title: str, explanation: str) -> None:
    render_html(f'<section class="fc10-section" style="margin-bottom:24px">{b.heading(2, title)}'
                f'<p class="fc10-lead" style="margin-top:0 !important">{b.esc(explanation)}</p></section>')


def render(params: dict) -> None:
    records = repo.get_records()
    render_html('<div class="fc10-page-head">' + b.eyebrow("Récords y estadísticas")
                + b.heading(1, "Lo que dicen los registros")
                + '<p class="fc10-lead">Todas las cifras de esta página se calculan únicamente con los registros del archivo de FC10. '
                  'Si algo no se puede calcular con fiabilidad a partir de esos datos, no se muestra.</p></div>')
    if records.empty:
        render_html(b.empty_state("Todavía no hay registros", "Cuando la base de datos tenga información, las estadísticas aparecerán aquí."))
        return

    ov = statistics.overview(records)
    summary = statistics.collection_summary(records)

    render_html('<div style="height:28px"></div>' + b.stats_grid([
        (str(ov["total_records"]), "Registros en total (suma de todas las colecciones)"),
        (str(ov["distinct_winners"]), "Nombres distintos con al menos un título o premio"),
        (f'{ov["year_min"]}–{ov["year_max"]}', "Años cubiertos por el archivo"),
        (str(ov["collections"]), "Colecciones"),
    ]))

    # ---- Distribución por colección ---------------------------------------------------------------
    _section("Registros por colección", "Cuántas ediciones tiene cada colección en el archivo. Mide la cobertura de la base de datos, no la importancia de cada premio.")
    render_html('<div class="fc10-card">' + b.hbar_chart([(r["colección"], int(r["registros"])) for _, r in summary.iterrows()], navy_first=False) + "</div>")

    # ---- Más títulos, colección por colección -----------------------------------------------------
    _section("Quién más ha ganado", "Títulos dentro de una misma colección. Nunca se suman títulos de colecciones distintas: un Balón de Oro y una Bota de Oro son premios diferentes. "
             "Si una edición tiene varios ganadores, se cuenta como título para cada uno.")
    cards = []
    for c in settings.COLLECTIONS:
        tc = statistics.title_counts(records, c.id, top=5)
        if tc.empty:
            continue
        shared = int(tc["compartidos"].sum())
        foot = f'<p class="fc10-muted" style="font-size:13px;margin-top:14px !important">Incluye {shared} título(s) compartido(s).</p>' if shared else ""
        cards.append('<div class="fc10-card">' + b.hbar_chart([(r["ganador"], int(r["títulos"])) for _, r in tc.iterrows()], title=c.label) + foot + "</div>")
    render_html(b.grid(cards, "two"))

    # ---- Comparación entre colecciones ------------------------------------------------------------
    _section("Comparación entre colecciones", "Cómo se compone cada colección: ediciones con ganador confirmado, ediciones por confirmar, ediciones sin entrega y nombres distintos.")
    cmp_df = summary[["colección", "registros", "con_ganador", "por_confirmar", "sin_entrega", "ganadores_distintos", "desde", "hasta"]].rename(columns={
        "registros": "Registros", "con_ganador": "Con ganador", "por_confirmar": "Por confirmar", "sin_entrega": "Sin entrega",
        "ganadores_distintos": "Ganadores distintos", "desde": "Desde", "hasta": "Hasta", "colección": "Colección"})
    nums = ["Registros", "Con ganador", "Por confirmar", "Sin entrega", "Ganadores distintos", "Desde", "Hasta"]
    render_html(b.html_table(cmp_df, numeric=nums))

    # ---- Tabla histórica con búsqueda -------------------------------------------------------------
    _section("Tabla histórica", "Los ganadores de cada año, lado a lado, tal como aparecen en la base de datos. Cada columna es una competición distinta.")
    query = st.text_input("Buscar en la tabla histórica", key="q_history", placeholder="Buscar año o ganador", label_visibility="collapsed", max_chars=100)
    table = statistics.history_table(records)
    terms = fold(query).split()
    if terms:
        mask = table.apply(lambda r: all(any(t in fold(f"{r.name} {v}") for v in r.values) for t in terms), axis=1)
        table = table[mask]
    render_html('<div style="height:16px"></div>')
    if table.empty:
        render_html(b.empty_state("No encontramos resultados", "Prueba con un año o con otro nombre."))
    else:
        t = table.reset_index().rename(columns={"year": "Año"})
        render_html(b.html_table(t, year_col="Año"))

    render_html(b.note("Lo que no se muestra: países, goles, marcadores o minutos no están en la base de datos actual, "
                       "por lo que FC10 no calcula estadísticas sobre ellos.").replace('class="fc10-note"', 'class="fc10-note" style="margin-top:32px"'))
