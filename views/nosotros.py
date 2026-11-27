"""Sección 2 · NOSOTROS."""
from __future__ import annotations

from components import blocks as b
from components.layout import render_html
from services import repository as repo
from services import statistics
from utils.images import find_asset

DISCOVER = (
    ("Campeones históricos", "Quién ganó cada edición de las competiciones que cubre el archivo."),
    ("Premios individuales", "Balón de Oro y Bota de Oro, con el ganador de cada año."),
    ("Equipos", "Los clubes que aparecen en el palmarés y, con el tiempo, sus perfiles."),
    ("Jugadores", "Perfiles de futbolistas con datos verificados y fuentes."),
    ("Competiciones", "Qué es cada torneo o premio, cómo se decide y cómo ha cambiado."),
    ("Temporadas", "Las ediciones año por año, respetando los nombres originales de cada torneo."),
    ("Récords", "Estadísticas calculadas solo a partir de los registros del archivo."),
    ("Narrativas históricas", "Historias originales que explican el contexto de cada edición."),
)


def render(params: dict) -> None:
    ov = statistics.overview(repo.get_records())
    coverage = f"{ov['year_min']}–{ov['year_max']}" if ov["total_records"] else "los años disponibles"

    render_html(
        '<section class="fc10-split top" style="padding-top:24px">'
        f'<div>{b.eyebrow("Nosotros")}{b.heading(1, "Una memoria del fútbol.")}'
        '<p class="fc10-lead">FC10 existe para que la historia del fútbol no se pierda entre resultados del fin de semana.</p></div>'
        f'{b.media(find_asset("home", "nosotros"), "Imagen editorial sobre la historia del fútbol", "Imagen editorial pendiente")}'
        '</section>')

    render_html(
        '<section class="fc10-section fc10-split top">'
        f'<div>{b.eyebrow("¿Qué es FC10?")}{b.heading(2, "Una enciclopedia digital del fútbol")}'
        '<p class="fc10-p">FC10 es una enciclopedia digital dedicada a la historia del fútbol. Combina un archivo de campeones y premios '
        'con artículos que cuentan lo que ocurrió detrás de cada edición, y conecta jugadores, clubes y competiciones entre sí.</p></div>'
        f'<div>{b.eyebrow("Nuestra misión")}{b.heading(2, "Preservar y organizar")}'
        '<p class="fc10-p">Nuestra misión es preservar y organizar la información histórica del fútbol para que cualquiera pueda '
        'consultarla con claridad y confiar en lo que lee.</p></div></section>')

    render_html(
        '<section class="fc10-section">' + b.eyebrow("Qué puedes descubrir") + b.heading(2, "Lo que reúne el archivo")
        + b.grid([b.feature(t, d) for t, d in DISCOVER], "four")
        + b.note(f"El archivo crece por etapas. Hoy el palmarés cubre {coverage}; los perfiles y las historias se incorporan "
                 "a medida que se verifican. Lo que todavía no existe se indica como «en preparación» y no se inventa.")
        .replace('class="fc10-note"', 'class="fc10-note" style="margin-top:24px"') + "</section>")

    render_html(
        '<section class="fc10-section">' + b.eyebrow("Nuestros principios editoriales")
        + b.heading(2, "La precisión histórica es lo primero")
        + '<p class="fc10-lead" style="margin-bottom:28px !important">Cada dato se clasifica para que sepas qué tan firme es. '
          'Nunca inventamos fechas, marcadores, citas ni biografías.</p>'
        + b.grid([
            b.feature("Información verificada", "Hechos confirmados por fuentes confiables: organismos oficiales, sitios de competiciones y clubes, "
                      "archivos reconocidos y periodismo deportivo de prestigio.", ("ok", "Verificado")),
            b.feature("Interpretación histórica", "Lecturas y valoraciones sobre lo ocurrido. Se señalan como interpretación y nunca se "
                      "presentan como hechos.", ("interp", "Interpretación")),
            b.feature("Pendiente de verificar", "Información que aún no hemos podido confirmar. Si hay datos contradictorios, "
                      "lo explicamos en lugar de elegir uno sin respaldo.", ("pending", "Sin verificar")),
        ]) + "</section>")
