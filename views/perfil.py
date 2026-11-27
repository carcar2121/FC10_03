"""Perfiles enciclopédicos: jugadores, clubes y competiciones (todos con la misma plantilla)."""
from __future__ import annotations

from components import blocks as b
from components.layout import render_html
from config import settings
from services import database
from services import repository as repo
from services.content import Profile
from services.markdown_engine import render_markdown
from utils.links import palmares_url, record_url, safe_slug
from utils.text import esc

PLACEHOLDER_LABEL = {"player": "Retrato pendiente", "club": "Logo pendiente", "competition": "Logo pendiente"}


def _winners_table(profile: Profile) -> str:
    """Ganadores históricos tomados de la base de datos (solo si el perfil lleva el nombre de una colección)."""
    if profile.slug not in settings.COLLECTION_BY_ID:
        return ""
    content = repo.get_content()
    recs = database.records_for(repo.get_records(), profile.slug)
    if recs.empty:
        return ""
    rows = []
    for _, r in recs.iterrows():
        link = ""
        if r["status"] == "winner" and content.has_record_article(profile.slug, int(r["year"])):
            link = f'<a class="fc10-link" href="{esc(record_url(profile.slug, int(r["year"])))}" target="_self">Ver la historia</a>'
        rows.append(f'<tr><td class="year">{esc(r["season_label"])}</td><td>{esc(r["winner"])}</td><td>{link}</td></tr>')
    cov = f'{int(recs["year"].min())}–{int(recs["year"].max())}'
    return (b.heading(3, "Ganadores históricos").replace("<h3", '<h3 style="margin:40px 0 8px !important"')
            + f'<p class="fc10-muted" style="font-size:14px;margin-bottom:14px !important">Según el archivo de FC10 ({cov}). '
              'La base de datos no cubre las ediciones anteriores.</p>'
            + f'<div class="fc10-table-wrap"><table class="fc10-table"><thead><tr><th>Edición</th><th>Ganador</th><th></th></tr></thead>'
              f'<tbody>{"".join(rows)}</tbody></table></div>')


def render(params: dict) -> None:
    kind, slug = params.get("k"), safe_slug(params.get("s"))
    content = repo.get_content()
    profile = content.profile(kind, slug) if kind in settings.PROFILE_KINDS and slug else None
    if profile is None:
        render_html(b.empty_state("Este perfil todavía está en preparación", "No encontramos la página que buscas.", ("Ir al Palmarés", palmares_url())))
        return

    spec = settings.PROFILE_KINDS[kind]
    facts = "".join(f'<div class="fc10-fact"><div class="fc10-fact-label">{esc(label)}</div><div class="fc10-fact-value">{esc(profile.fields[key])}</div></div>'
                    for key, label in spec["facts"] if key in profile.fields)
    alt = spec["label"] + ": " + profile.name
    media_html = b.media(profile.image, alt, PLACEHOLDER_LABEL[kind], extra_cls="" if kind == "player" else "logo")
    facts = facts or '<div class="fc10-fact-value">Datos en preparación</div>'
    side = f'<aside class="fc10-profile-side">{media_html}<div class="fc10-profile-facts">{facts}</div></aside>'

    lists = ""
    for key, label in spec["lists"]:
        items = profile.lists.get(key)
        if items:
            lists += b.heading(3, label).replace("<h3", '<h3 style="margin:36px 0 4px !important"') \
                + '<ul class="fc10-list">' + "".join(f"<li>{esc(i)}</li>" for i in items) + "</ul>"

    body_html, _ = render_markdown(profile.body, profile.dir, content.resolve_link)
    summary = f'<p class="fc10-lead">{esc(profile.summary)}</p>' if profile.summary else ""
    main = (f'<div class="fc10-profile-main">{b.eyebrow(spec["label"])}{b.heading(1, profile.name)}{summary}'
            f'{lists}<div class="fc10-prose">{body_html}</div>{_winners_table(profile)}</div>')
    render_html(f'<a class="fc10-link fc10-backlink" href="{esc(palmares_url())}" target="_self">← Volver al Palmarés</a>'
                f'<section class="fc10-profile">{side}{main}</section>')

    related = content.articles_for_profile(kind, slug)
    if related:
        render_html('<section class="fc10-related">' + b.eyebrow("Historias") + b.heading(2, f"Historias sobre {profile.name}")
                    + b.grid([b.article_card(a) for a in related]) + "</section>")
