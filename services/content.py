"""Descubrimiento de artículos y perfiles (jugadores, clubes, competiciones) a partir de carpetas.

Para publicar contenido NO hay que tocar el código: basta con crear una carpeta con su archivo Markdown.

    content/articles/<slug>/article.md      (+ images/)
    content/players/<slug>/profile.md       (+ imágenes opcionales)
    content/clubs/<slug>/profile.md
    content/competitions/<slug>/profile.md
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

from config import settings
from services.database import LoadReport
from services.frontmatter import as_list, parse_frontmatter
from services.markdown_engine import first_h1, has_sources_section
from utils.images import EXTENSIONS, is_inside
from utils.links import article_url, profile_url, record_url
from utils.text import fold, is_valid_slug


@dataclass
class Article:
    slug: str
    title: str
    subtitle: str
    category: str
    subject: str
    players: list[str]
    clubs: list[str]
    competitions: list[str]
    date: str
    main_image: Path | None
    tags: list[str]
    records: list[tuple[str, int]]
    related: list[str]
    body: str
    dir: Path
    warnings: list[str] = field(default_factory=list)


@dataclass
class Profile:
    kind: str
    slug: str
    name: str
    image: Path | None
    fields: dict[str, str]
    lists: dict[str, list[str]]
    summary: str
    body: str
    dir: Path
    warnings: list[str] = field(default_factory=list)


@dataclass
class ContentIndex:
    articles: dict[str, Article] = field(default_factory=dict)
    profiles: dict[str, dict[str, Profile]] = field(default_factory=lambda: {k: {} for k in settings.PROFILE_KINDS})

    # ---- consultas -------------------------------------------------------------------------
    def article_for_record(self, collection_id: str, year: int) -> Article | None:
        found = [a for a in self.articles.values() if (collection_id, int(year)) in a.records]
        return sorted(found, key=lambda a: a.date, reverse=True)[0] if found else None

    def has_record_article(self, collection_id: str, year: int) -> bool:
        return self.article_for_record(collection_id, year) is not None

    def profile(self, kind: str, slug: str) -> Profile | None:
        return self.profiles.get(kind, {}).get(slug)

    def articles_for_profile(self, kind: str, slug: str) -> list[Article]:
        attr = {"player": "players", "club": "clubs", "competition": "competitions"}[kind]
        return sorted((a for a in self.articles.values() if slug in getattr(a, attr)), key=lambda a: a.date, reverse=True)

    def related_articles(self, article: Article, limit: int = 3) -> list[Article]:
        """Primero los indicados en `related:`; después los que comparten jugadores, clubes, competiciones o etiquetas."""
        picked = [self.articles[s] for s in article.related if s in self.articles and s != article.slug]
        scored = []
        for other in self.articles.values():
            if other.slug == article.slug or other in picked:
                continue
            score = (2 * len(set(article.players) & set(other.players)) + 2 * len(set(article.clubs) & set(other.clubs))
                     + 2 * len(set(article.competitions) & set(other.competitions)) + len(set(map(fold, article.tags)) & set(map(fold, other.tags))))
            if score:
                scored.append((score, other.date, other))
        scored.sort(key=lambda t: (t[0], t[1]), reverse=True)
        return (picked + [s[2] for s in scored])[:limit]

    def resolve_link(self, kind: str, rest: str) -> str | None:
        """Resuelve destinos `fc10:` de los enlaces internos. None si el destino no existe (sin enlaces rotos)."""
        if kind in settings.PROFILE_KINDS:
            return profile_url(kind, rest) if self.profile(kind, rest) else None
        if kind == "article":
            return article_url(rest) if rest in self.articles else None
        if kind == "record":
            cid, _, year = rest.partition("/")
            return record_url(cid, int(year)) if cid in settings.COLLECTION_BY_ID and year.isdigit() else None
        return None


def _find_image(folder: Path, name: str | None, extra_dirs: tuple[Path, ...] = ()) -> Path | None:
    if not name:
        return None
    for base in (folder, *extra_dirs):
        candidate = (base / name).resolve()
        if is_inside(candidate, base) and candidate.is_file() and candidate.suffix.lower() in EXTENSIONS:
            return candidate
    return None


def _parse_records(values: list[str], warnings: list[str]) -> list[tuple[str, int]]:
    out: list[tuple[str, int]] = []
    for v in values:
        cid, _, year = v.replace("/", ":").partition(":")
        if cid in settings.COLLECTION_BY_ID and year.strip().isdigit():
            out.append((cid, int(year)))
        else:
            warnings.append(f"records: '{v}' no es válido. Usa el formato coleccion:año (por ejemplo balon-de-oro:2023).")
    return out


def load_article(folder: Path) -> Article | None:
    md_path = folder / "article.md"
    if not md_path.is_file():
        return None
    meta, body = parse_frontmatter(md_path.read_text(encoding="utf-8-sig"))
    if meta.get("draft") is True:
        return None
    warnings: list[str] = []
    slug = folder.name
    if not is_valid_slug(slug):
        warnings.append(f"El nombre de carpeta '{slug}' no es un slug válido (usa minúsculas, números y guiones).")
        return None
    if meta.get("slug") and str(meta["slug"]) != slug:
        warnings.append(f"El campo slug ('{meta['slug']}') no coincide con la carpeta ('{slug}'). Se usa la carpeta.")
    title = str(meta.get("title") or first_h1(body) or slug.replace("-", " ").title())
    if not meta.get("title"):
        warnings.append("Falta el campo title.")
    raw_date = str(meta.get("date") or meta.get("publication_date") or "")
    try:
        date.fromisoformat(raw_date)
    except ValueError:
        warnings.append(f"La fecha '{raw_date}' no tiene el formato AAAA-MM-DD.")
    if not has_sources_section(body):
        warnings.append("El artículo no tiene una sección «## Fuentes».")
    main_image = _find_image(folder, str(meta.get("main_image") or ""))
    if meta.get("main_image") and main_image is None:
        warnings.append(f"main_image '{meta['main_image']}' no existe; se mostrará sin imagen principal.")
    return Article(
        slug=slug, title=title, subtitle=str(meta.get("subtitle") or ""), category=str(meta.get("category") or "Historia"),
        subject=str(meta.get("subject") or ""), players=as_list(meta.get("players")), clubs=as_list(meta.get("clubs")),
        competitions=as_list(meta.get("competitions")), date=raw_date, main_image=main_image, tags=as_list(meta.get("tags")),
        records=_parse_records(as_list(meta.get("records")), warnings), related=as_list(meta.get("related")),
        body=body, dir=folder, warnings=warnings,
    )


def load_profile(kind: str, folder: Path) -> Profile | None:
    md_path = folder / "profile.md"
    if not md_path.is_file():
        return None
    spec = settings.PROFILE_KINDS[kind]
    meta, body = parse_frontmatter(md_path.read_text(encoding="utf-8-sig"))
    if meta.get("draft") is True or not is_valid_slug(folder.name):
        return None
    warnings: list[str] = []
    name = str(meta.get("name") or meta.get("title") or "")
    if not name:
        warnings.append("Falta el campo name.")
        name = folder.name.replace("-", " ").title()
    if not has_sources_section(body):
        warnings.append("El perfil no tiene una sección «## Fuentes».")
    image_key = "portrait" if kind == "player" else "logo"
    image = _find_image(folder, str(meta.get(image_key) or meta.get("image") or ""), (settings.ASSETS_DIR / spec["assets"],))
    if (meta.get(image_key) or meta.get("image")) and image is None:
        warnings.append(f"La imagen '{meta.get(image_key) or meta.get('image')}' no existe; se usará un marcador.")
    return Profile(
        kind=kind, slug=folder.name, name=name, image=image,
        fields={k: str(meta[k]) for k, _ in spec["facts"] if meta.get(k)},
        lists={k: as_list(meta.get(k)) for k, _ in spec["lists"] if as_list(meta.get(k))},
        summary=str(meta.get("summary") or ""), body=body, dir=folder, warnings=warnings,
    )


def load_content(content_dir: Path | None = None) -> tuple[ContentIndex, LoadReport]:
    """Recorre content/ y construye el índice. Las carpetas que empiezan con '_' se ignoran (plantillas)."""
    content_dir = content_dir or settings.CONTENT_DIR
    index, report = ContentIndex(), LoadReport()
    articles_dir = content_dir / "articles"
    if articles_dir.is_dir():
        for folder in sorted(p for p in articles_dir.iterdir() if p.is_dir() and not p.name.startswith(("_", "."))):
            article = load_article(folder)
            if article is None:
                if (folder / "article.md").is_file():
                    report.info(f"articles/{folder.name}: omitido (borrador o nombre de carpeta no válido).")
                else:
                    report.error(f"articles/{folder.name}: falta article.md.")
                continue
            index.articles[article.slug] = article
            report.messages += [f"articles/{article.slug}: {w}" for w in article.warnings]
    for kind, spec in settings.PROFILE_KINDS.items():
        base = content_dir / spec["dir"]
        if not base.is_dir():
            continue
        for folder in sorted(p for p in base.iterdir() if p.is_dir() and not p.name.startswith(("_", "."))):
            profile = load_profile(kind, folder)
            if profile is None:
                report.error(f"{spec['dir']}/{folder.name}: falta profile.md, es borrador o el nombre no es válido.")
                continue
            index.profiles[kind][profile.slug] = profile
            report.messages += [f"{spec['dir']}/{profile.slug}: {w}" for w in profile.warnings]
    # Referencias a perfiles que no existen: aviso para el administrador (en el sitio se muestran sin enlace).
    for a in index.articles.values():
        for attr, kind in (("players", "player"), ("clubs", "club"), ("competitions", "competition")):
            for slug in getattr(a, attr):
                if slug not in index.profiles[kind]:
                    report.messages.append(f"articles/{a.slug}: el perfil {kind}/{slug} todavía no existe (se muestra sin enlace).")
    return index, report


def content_signature(content_dir: Path | None = None) -> float:
    """Marca de tiempo del último cambio en content/ y data/: sirve para invalidar la caché al instante."""
    latest = 0.0
    for base in (content_dir or settings.CONTENT_DIR, settings.DATA_DIR):
        if base.is_dir():
            for p in base.rglob("*"):
                try:
                    latest = max(latest, p.stat().st_mtime)
                except OSError:
                    pass
    return latest
