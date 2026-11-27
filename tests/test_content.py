import io
from pathlib import Path

import pytest
from PIL import Image

from config import settings
from services import content as ct
from services.frontmatter import as_list, parse_frontmatter
from services.markdown_engine import render_markdown
from utils import links
from utils.images import image_data_uri, is_inside
from utils.text import fold, format_date_es, is_valid_slug


def make_image(path: Path, color=(30, 90, 200), size=(40, 20)):
    path.parent.mkdir(parents=True, exist_ok=True)
    Image.new("RGB", size, color).save(path, "PNG")


def test_frontmatter_scalars_inline_and_block_lists():
    meta, body = parse_frontmatter(
        "---\ntitle: Hola: mundo\ndraft: false\ntags: [a, b c]\nplayers:\n  - uno\n  - dos\n# nota\n---\nCuerpo")
    assert meta == {"title": "Hola: mundo", "draft": False, "tags": ["a", "b c"], "players": ["uno", "dos"]}
    assert body == "Cuerpo"
    assert parse_frontmatter("Sin metadatos") == ({}, "Sin metadatos")
    assert as_list("a, b") == ["a", "b"] and as_list(None) == []


def test_text_helpers():
    assert fold("Modrić Nedvěd") == "modric nedved"
    assert format_date_es("2023-10-30") == "30 de octubre de 2023"
    assert format_date_es("no-fecha") == "no-fecha"
    assert is_valid_slug("messi-2023") and not is_valid_slug("../x") and not is_valid_slug("A b")


def test_url_helpers_reject_bad_input():
    assert links.safe_slug("../../etc/passwd") is None
    assert links.safe_year("abc") is None and links.safe_year("2023") == 2023 and links.safe_year("99999") is None
    assert links.record_url("balon-de-oro", 2023) == "?p=historia&c=balon-de-oro&y=2023"


def test_markdown_images_keep_exact_order_and_captions(tmp_path):
    for n in ("z-last", "a-first"):
        make_image(tmp_path / "images" / f"{n}.png")
    md = "Uno\n\n![A](images/z-last.png \"Primera\")\n\nDos\n\n![B](images/a-first.png \"Segunda\")\n"
    html_out, missing = render_markdown(md, tmp_path)
    assert missing == []
    assert html_out.index("Primera") < html_out.index("Dos") < html_out.index("Segunda")  # orden del Markdown, no alfabético
    assert html_out.count("<figure") == 2 and "<figcaption>Primera</figcaption>" in html_out
    assert "<p><figure" not in html_out and "data:image/png;base64" in html_out


def test_missing_image_shows_placeholder_not_error(tmp_path):
    html_out, missing = render_markdown("![x](images/no-existe.jpg \"Pie\")", tmp_path)
    assert missing == ["images/no-existe.jpg"]
    assert "fc10-figure-missing" in html_out and "data:image/svg+xml" in html_out


def test_image_path_traversal_is_blocked(tmp_path):
    secret = tmp_path / "secreto.png"
    make_image(secret)
    folder = tmp_path / "art"
    folder.mkdir()
    html_out, missing = render_markdown("![x](../secreto.png)", folder)
    assert missing and "fc10-figure-missing" in html_out
    assert not is_inside(secret, folder)


def test_raw_html_and_dangerous_links_are_neutralised(tmp_path):
    md = "<script>alert(1)</script>\n\n[mal](javascript:alert(1)) [rel](otro.html) [ok](https://example.com)"
    html_out, _ = render_markdown(md, tmp_path)
    assert "<script" not in html_out and "&lt;script&gt;" in html_out
    assert 'href="javascript' not in html_out and 'href="otro.html"' not in html_out
    assert 'href="https://example.com"' in html_out and 'rel="noopener noreferrer"' in html_out


def test_internal_links_resolve_or_degrade_gracefully():
    def resolver(kind, rest):
        return {"player/lionel-messi": "?p=perfil&k=player&s=lionel-messi"}.get(f"{kind}/{rest}")
    html_out, _ = render_markdown("[Messi](fc10:player/lionel-messi) y [Nadie](fc10:player/nadie)", None, resolver)
    assert '<a href="?p=perfil&amp;k=player&amp;s=lionel-messi"' in html_out
    assert "fc10-link-missing" in html_out and "<span" in html_out and "</span>" in html_out
    assert 'href="fc10:' not in html_out


def test_markdown_supports_required_blocks(tmp_path):
    md = "# H1\n\n## H2\n\n### H3\n\n**negrita** *cursiva*\n\n> cita\n\n1. a\n2. b\n\n- x\n- y\n"
    h, _ = render_markdown(md, tmp_path)
    for tag in ("<h1>", "<h2>", "<h3>", "<strong>", "<em>", "<blockquote>", "<ol>", "<ul>"):
        assert tag in h


def _site(tmp_path):
    a = tmp_path / "articles" / "messi-2023"
    a.mkdir(parents=True)
    make_image(a / "images" / "01.png")
    (a / "article.md").write_text(
        "---\ntitle: Messi 2023\ndate: 2023-10-30\nmain_image: images/01.png\nplayers: [lionel-messi, fantasma]\n"
        "records:\n  - balon-de-oro:2023\ntags: [balon]\n---\nTexto\n\n## Fuentes\n\n- [x](https://e.com)\n", encoding="utf-8")
    b = tmp_path / "articles" / "otro"
    b.mkdir()
    (b / "article.md").write_text("---\ntitle: Otro\ndate: 2024-01-01\nplayers: [lionel-messi]\n---\nHola\n", encoding="utf-8")
    d = tmp_path / "articles" / "borrador"
    d.mkdir()
    (d / "article.md").write_text("---\ntitle: B\ndraft: true\n---\nx", encoding="utf-8")
    (tmp_path / "articles" / "_plantilla").mkdir()
    p = tmp_path / "players" / "lionel-messi"
    p.mkdir(parents=True)
    (p / "profile.md").write_text("---\nname: Lionel Messi\nnationality: Argentina\nclubs: [A, B]\n---\n\n## Fuentes\n\n- x\n", encoding="utf-8")
    return tmp_path


def test_content_discovery_and_links(tmp_path):
    idx, rep = ct.load_content(_site(tmp_path))
    assert set(idx.articles) == {"messi-2023", "otro"}                  # borrador y plantilla ignorados
    art = idx.article_for_record("balon-de-oro", 2023)
    assert art and art.slug == "messi-2023" and art.main_image is not None
    assert idx.article_for_record("balon-de-oro", 2024) is None          # → «Esta historia todavía está en preparación»
    assert idx.profile("player", "lionel-messi").lists["clubs"] == ["A", "B"]
    assert idx.profile("player", "fantasma") is None
    assert [a.slug for a in idx.articles_for_profile("player", "lionel-messi")] == ["otro", "messi-2023"]
    assert [a.slug for a in idx.related_articles(idx.articles["messi-2023"])] == ["otro"]
    assert idx.resolve_link("player", "lionel-messi") == "?p=perfil&k=player&s=lionel-messi"
    assert idx.resolve_link("player", "fantasma") is None
    assert idx.resolve_link("article", "no-existe") is None
    assert idx.resolve_link("record", "balon-de-oro/2023") == "?p=historia&c=balon-de-oro&y=2023"
    assert any("fantasma" in m for m in rep.messages)                    # aviso para el administrador
    assert any("Fuentes" in m and "otro" in m for m in rep.messages)     # artículo sin sección de fuentes


def test_invalid_record_reference_and_missing_main_image(tmp_path):
    a = tmp_path / "articles" / "x"
    a.mkdir(parents=True)
    (a / "article.md").write_text("---\ntitle: X\nmain_image: images/no.jpg\nrecords: [inventado:1]\n---\nT", encoding="utf-8")
    idx, _ = ct.load_content(tmp_path)
    art = idx.articles["x"]
    assert art.main_image is None and art.records == [] and len(art.warnings) >= 2


def test_empty_content_dir_is_fine(tmp_path):
    idx, rep = ct.load_content(tmp_path)
    assert idx.articles == {} and rep.errors == []


def test_image_data_uri_resizes_and_handles_missing(tmp_path):
    big = tmp_path / "big.jpg"
    Image.new("RGB", (3000, 1000), (10, 20, 30)).save(big, "JPEG")
    uri = image_data_uri(big, max_width=800)
    assert uri.startswith("data:image/jpeg;base64,")
    import base64
    im = Image.open(io.BytesIO(base64.b64decode(uri.split(",", 1)[1])))
    assert im.size == (800, 267)
    assert image_data_uri(tmp_path / "no.jpg") is None
    (tmp_path / "x.txt").write_text("hola")
    assert image_data_uri(tmp_path / "x.txt") is None


def test_shipped_content_is_valid_and_example_article_is_linked():
    idx, rep = ct.load_content()
    assert rep.errors == []
    art = idx.article_for_record("balon-de-oro", 2023)
    assert art is not None and art.slug == "messi-balon-de-oro-2023"
    assert idx.profile("player", "lionel-messi") and idx.profile("competition", "balon-de-oro")
    assert "## Fuentes" in art.body
    html_out, missing = render_markdown(art.body, art.dir, idx.resolve_link)
    assert len(missing) == 2                       # las fotos reales las agrega el administrador
    assert html_out.count("<figure") == 2


def test_community_form_url_is_the_requested_one():
    assert settings.FORM_URL == (
        "https://forms.cloud.microsoft/Pages/ResponsePage.aspx?id="
        "d1_RKkjT-02kscIk7Mr-aMAwOq-IwwpMmEXR7soT7LNUQlRTMEhJRkxHSTJWNFBFMldJTUJYTjc3SS4u")
