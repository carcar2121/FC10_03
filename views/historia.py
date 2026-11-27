"""«Ver la historia»: abre el artículo asociado a una edición del palmarés o avisa que está en preparación."""
from __future__ import annotations

from components import blocks as b
from components.layout import render_html
from config import settings
from services import database
from services import repository as repo
from utils.links import palmares_url, safe_year
from utils.text import esc
from views.articulo import render_article


def render(params: dict) -> None:
    cid = params.get("c")
    year = safe_year(params.get("y"))
    collection = settings.COLLECTION_BY_ID.get(cid or "")
    record = database.get_record(repo.get_records(), cid, year) if collection and year else None

    if record is None:
        render_html(b.empty_state("No encontramos esa edición", "Revisa el enlace o vuelve al archivo para elegir otra.",
                                  ("Volver al Palmarés", palmares_url(cid if collection else None))))
        return

    back_url, back_label = palmares_url(collection.id), f"Volver a {collection.label}"
    article = repo.get_content().article_for_record(collection.id, year)
    if article is not None:
        render_article(article, back_url, back_label)
        return

    kicker = collection.label + " · " + str(record["season_label"])
    winner = str(record["winner"])
    render_html(
        f'<a class="fc10-link fc10-backlink" href="{esc(back_url)}" target="_self">← {esc(back_label)}</a>'
        f'<div class="fc10-page-head">{b.eyebrow(kicker)}{b.heading(1, winner)}</div>'
        + b.empty_state("Esta historia todavía está en preparación.",
                        "Cada historia de FC10 se escribe con fuentes verificadas. Aún no publicamos la de esta edición; no inventamos relatos para llenar el espacio.",
                        (back_label, back_url)))
