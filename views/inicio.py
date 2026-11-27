"""Sección 1 · INICIO."""
from __future__ import annotations

from components import blocks as b
from components.layout import render_html
from config import settings
from services import repository as repo
from services import statistics
from utils.images import find_asset
from utils.links import palmares_url


def render(params: dict) -> None:
    records = repo.get_records()
    content = repo.get_content()
    ov = statistics.overview(records)
    summary = statistics.collection_summary(records)
    per_collection = {row["collection_id"]: row for _, row in summary.iterrows()} if not summary.empty else {}

    # ---- Hero: foto a la izquierda, panel azul marino a la derecha -------------------------------
    render_html(
        '<section class="fc10-hero">'
        f'<div class="fc10-hero-img">{b.image(find_asset("home", "hero"), "Fotografía principal de FC10", "Fotografía principal pendiente", dark=True, w=1400, h=1000)}</div>'
        '<div class="fc10-hero-copy">'
        f'{b.eyebrow("EL FÚTBOL TIENE MEMORIA", light=True)}'
        f'{b.heading(1, "Cada trofeo guarda una época.")}'
        '<p class="fc10-lead">FC10 es una enciclopedia digital de la historia del fútbol: reúne campeones, premios individuales '
        'y competiciones en un archivo que se explora año por año, con las historias que hay detrás de cada edición.</p>'
        f'{b.button("Explorar el archivo", palmares_url())}'
        '</div></section>')

    # ---- Introducción ------------------------------------------------------------------------------
    render_html(
        '<section class="fc10-section fc10-split">'
        f'{b.media(find_asset("home", "intro"), "Imagen histórica del fútbol", "Imagen histórica pendiente")}'
        '<div>'
        f'{b.eyebrow("Qué es FC10")}'
        f'{b.heading(2, "La historia también se juega fuera de la cancha.", "")}'
        '<p class="fc10-p">FC10 organiza registros históricos y los acompaña con narrativas que explican el contexto de cada edición: '
        'quién ganó, en qué circunstancias y por qué importó. Los datos del archivo se conservan tal como fueron registrados, '
        'y cada historia debe citar sus fuentes.</p>'
        '<p class="fc10-p">No es un sitio de noticias ni un tablero de resultados: es un archivo que crece con rigor, '
        'una colección y una historia a la vez.</p>'
        '</div></section>')

    # ---- Cifras reales calculadas de la base de datos ----------------------------------------------
    if ov["total_records"]:
        render_html(
            '<section class="fc10-section">'
            + b.stats_grid([
                (f'{ov["total_records"]}', "Registros en el archivo"),
                (f'{ov["distinct_winners"]}', "Ganadores y equipos distintos"),
                (f'{ov["year_min"]}–{ov["year_max"]}', "Cobertura histórica"),
                (f'{ov["collections"]}', "Colecciones"),
            ]) + "</section>")

    # ---- Colecciones destacadas --------------------------------------------------------------------
    cards = []
    for c in settings.HOME_ORDER:
        row = per_collection.get(c.id)
        cards.append(b.collection_card(c, int(row["registros"]) if row is not None else 0,
                                       int(row["desde"]) if row is not None else None,
                                       int(row["hasta"]) if row is not None else None))
    render_html(
        '<section class="fc10-section">' + b.eyebrow("Colecciones") + b.heading(2, "Cuatro formas de recorrer el archivo")
        + b.grid(cards, "four") + "</section>")

    # ---- Historias publicadas (solo si existen) ----------------------------------------------------
    if content.articles:
        latest = sorted(content.articles.values(), key=lambda a: a.date, reverse=True)[:3]
        render_html(
            '<section class="fc10-section">' + b.eyebrow("Historias") + b.heading(2, "Historias publicadas")
            + b.grid([b.article_card(a) for a in latest]) + "</section>")
