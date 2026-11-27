"""Vista de un artículo histórico (se llega desde «Ver la historia» o desde enlaces internos)."""
from __future__ import annotations

from components import blocks as b
from components.layout import render_html
from config import settings
from services import repository as repo
from services.content import Article, ContentIndex
from services.markdown_engine import render_markdown
from utils.images import image_data_uri
from utils.links import palmares_url, record_url, safe_slug
from utils.text import esc, fold, format_date_es


def _strip_duplicate_title(body: str, title: str) -> str:
    """Si el Markdown repite el título como primer «# ...», se omite para no mostrarlo dos veces."""
    lines = body.splitlines()
    for i, line in enumerate(lines):
        if not line.strip():
            continue
        if line.startswith("# ") and fold(line[2:]) == fold(title):
            return "\n".join(lines[i + 1:])
        break
    return body


def _related_chips(article: Article, content: ContentIndex) -> str:
    rows: list[tuple[str, str | None]] = []
    for cid, year in article.records:
        label = f"{settings.COLLECTION_BY_ID[cid].label} {year}"
        rows.append((label, record_url(cid, year)))
    for kind, attr in (("competition", "competitions"), ("player", "players"), ("club", "clubs")):
        for slug in getattr(article, attr):
            profile = content.profile(kind, slug)
            rows.append(b.profile_chip(kind, slug, profile.name if profile else slug.replace("-", " ").title(), profile is not None))
    if not rows:
        return ""
    return b.eyebrow("Relacionado").replace('class="fc10-eyebrow"', 'class="fc10-eyebrow" style="margin-top:48px"') + b.chips(rows)


def render_article(article: Article, back_url: str | None = None, back_label: str = "Volver al Palmarés") -> None:
    content = repo.get_content()
    back = back_url or palmares_url()
    body_html, _ = render_markdown(_strip_duplicate_title(article.body, article.title), article.dir, content.resolve_link)

    meta = []
    if article.date:
        meta.append(f"<span>Publicado el <strong>{esc(format_date_es(article.date))}</strong></span>")
    if article.subject:
        meta.append(f"<span>Tema: <strong>{esc(article.subject)}</strong></span>")
    sub = f'<p class="fc10-lead">{esc(article.subtitle)}</p>' if article.subtitle else ""
    hero = ""
    if article.main_image and image_data_uri(article.main_image):
        hero = f'<div class="fc10-article-hero">{b.image(article.main_image, "Imagen principal: " + article.title)}</div>'

    render_html(
        f'<a class="fc10-link fc10-backlink" href="{esc(back)}" target="_self">← {esc(back_label)}</a>'
        f'<header class="fc10-article-head">{b.eyebrow(article.category)}{b.heading(1, article.title)}{sub}'
        f'<div class="fc10-meta">{"".join(meta)}</div></header>{hero}'
        f'<article class="fc10-prose">{body_html}{_related_chips(article, content)}</article>')

    related = content.related_articles(article)
    if related:
        render_html('<section class="fc10-related">' + b.eyebrow("Sigue leyendo") + b.heading(2, "Historias relacionadas")
                    + b.grid([b.article_card(a) for a in related]) + "</section>")


def render(params: dict) -> None:
    slug = safe_slug(params.get("s"))
    article = repo.get_content().articles.get(slug) if slug else None
    if article is None:
        render_html(b.empty_state("No encontramos esa historia", "Puede que el enlace sea incorrecto o que la historia aún no esté publicada.",
                                  ("Volver al Palmarés", palmares_url())))
        return
    render_article(article)
