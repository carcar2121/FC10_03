"""Pruebas de humo de las vistas con un `streamlit` simulado. Verifican lógica y contenido del HTML,
NO la apariencia real en el navegador (eso se revisa a mano con `py -m streamlit run app.py`)."""
import importlib
import re
import sys

import pytest

from config import settings
from tests import fake_streamlit

OUR_PREFIXES = ("components", "views", "services.repository")


@pytest.fixture()
def app(monkeypatch):
    def make(widgets=None):
        st = fake_streamlit.build(widgets)
        monkeypatch.setitem(sys.modules, "streamlit", st)
        for name in [m for m in sys.modules if m.startswith(OUR_PREFIXES)]:
            monkeypatch.delitem(sys.modules, name, raising=False)

        def run(view, **params):
            st.output.clear()
            mod = importlib.import_module(f"views.{view}")
            mod.render(params)
            html = "\n".join(st.output)
            for chunk in st.output:  # ningún bloque debe contener líneas en blanco ni sangrías (Markdown los rompería)
                assert "\n\n" not in chunk and not re.search(r"\n {4}", chunk)
            return html
        run.st = st
        return run
    return make


def test_inicio(app):
    html = app()("inicio")
    for text in ("EL FÚTBOL TIENE MEMORIA", "Cada trofeo guarda una época.", "Explorar el archivo",
                 "La historia también se juega fuera de la cancha.", "Registros en el archivo", "2000–2026"):
        assert text in html
    assert 'href="?p=palmares"' in html
    for cid in ("balon-de-oro", "bota-de-oro", "champions-league", "liga-mx"):
        assert f'href="?p=palmares&amp;c={cid}"' in html
    assert ">108<" in html and ">51<" in html and ">4<" in html          # cifras reales, no inventadas
    assert "Historias publicadas" in html                                  # existe el artículo de ejemplo


def test_palmares_tabs_cards_and_sorting(app):
    html = app()("palmares")
    assert html.count("fc10-tab") >= 4 and html.index("Balón de Oro") < html.index("Bota de Oro") < html.index("Liga MX") < html.index("Champions")
    assert re.search(r'fc10-tab active"[^>]*>Balón de Oro<', html)
    assert html.count("fc10-record-year") == 27
    assert html.index(">2026<") < html.index(">2025<") < html.index(">2000<")   # de más reciente a más antiguo
    assert "El archivo, año por año" in html and "27 registros disponibles" in html
    assert 'href="?p=historia&amp;c=balon-de-oro&amp;y=2023"' in html
    assert "No se entregó" in html and "Sin historia asociada" in html


@pytest.mark.parametrize("cid,expected", [("bota-de-oro", "Bota de Oro"), ("liga-mx", "Verano, Invierno, Apertura y Clausura"),
                                          ("champions-league", "año de la final")])
def test_palmares_each_collection(app, cid, expected):
    html = app()("palmares", c=cid)
    assert html.count("fc10-record-year") == 27 and expected in html.replace("El año mostrado corresponde al de la final", "año de la final")
    assert re.search(r'fc10-tab active"[^>]*>' + re.escape(settings.COLLECTION_BY_ID[cid].tab) + "<", html)


def test_palmares_search_by_winner_year_and_empty(app):
    run = app({"q_balon-de-oro": "messi"})
    html = run("palmares")
    assert html.count("fc10-record-year") == 8 and "8 de 27 registros" in html
    assert html.count("Cristiano") == 0
    html = app({"q_balon-de-oro": "2023"})("palmares")
    assert html.count("fc10-record-year") == 1 and ">2023<" in html
    html = app({"q_balon-de-oro": "<script>alert(1)</script>"})("palmares")
    assert "No encontramos resultados" in html and "<script>" not in html and "&lt;script&gt;" in html


def test_palmares_female_selector_does_not_fabricate(app):
    html = app({"balon_gender": "Femenino"})("palmares")
    assert "todavía no están en el archivo" in html and html.count("fc10-record-year") == 0


def test_palmares_unknown_collection_falls_back(app):
    assert app()("palmares", c="inventada").count("fc10-record-year") == 27


def test_historia_with_article_and_without(app):
    html = app()("historia", c="balon-de-oro", y="2023")
    assert "Messi y el octavo Balón de Oro" in html and "Volver a Balón de Oro" in html
    assert 'href="?p=perfil&amp;k=player&amp;s=lionel-messi"' in html                  # perfil existente: enlace
    assert 'href="?p=perfil&amp;k=competition&amp;s=balon-de-oro"' in html
    assert "Inter Miami" in html and 'k=club&amp;s=inter-miami' not in html            # club sin perfil: sin enlace roto
    assert html.count("fc10-figure-missing") == 2 and "<h2>Fuentes</h2>" in html
    html = app()("historia", c="balon-de-oro", y="2024")
    assert "Esta historia todavía está en preparación." in html and "Volver a Balón de Oro" in html and "Rodri" in html


@pytest.mark.parametrize("params", [dict(c="balon-de-oro", y="1850"), dict(c="x", y="2023"), dict(c="../..", y="abc"), dict()])
def test_historia_invalid_input(app, params):
    html = app()("historia", **params)
    assert "No encontramos esa edición" in html


def test_articulo_and_perfil_routes(app):
    run = app()
    assert "Messi y el octavo Balón de Oro" in run("articulo", s="messi-balon-de-oro-2023")
    assert "No encontramos esa historia" in run("articulo", s="no-existe")
    assert "No encontramos esa historia" in run("articulo", s="../../etc/passwd")
    html = run("perfil", k="player", s="lionel-messi")
    assert "Lionel Messi" in html and "Argentina" in html and "Retrato pendiente" in html or "data:image" in html
    assert "Historias sobre Lionel Messi" in html
    html = run("perfil", k="competition", s="balon-de-oro")
    assert "Ganadores históricos" in html and "Harry Kane" in html and "France Football" in html
    assert "en preparación" in run("perfil", k="club", s="no-existe")
    assert "en preparación" in run("perfil", k="hacker", s="x")


def test_estadisticas(app):
    html = app()("estadisticas")
    for text in ("Registros por colección", "Quién más ha ganado", "Comparación entre colecciones", "Tabla histórica", "Lionel Messi", "Real Madrid"):
        assert text in html
    assert re.search(r'fc10-bar-label">Lionel Messi</div>.*?fc10-bar-value">8<', html)
    assert "no están en la base de datos" in html
    filtered = app({"q_history": "kane"})("estadisticas")
    assert "Tabla histórica" in filtered


def test_comunidad_and_nosotros(app):
    run = app()
    html = run("comunidad")
    assert "Propón una historia." in html and "Enviar mi propuesta" in html and settings.FORM_URL in html
    assert 'target="_blank" rel="noopener noreferrer"' in html
    html = run("nosotros")
    for text in ("Una memoria del fútbol.", "¿Qué es FC10?", "Nuestra misión", "Información verificada", "Interpretación histórica", "Pendiente de verificar"):
        assert text in html
    assert "'" not in html.split("Información verificada")[1][:400].split("</p>")[0].replace("&#x27;", "")


def test_navbar_has_exactly_five_sections_and_active_state(app):
    run = app()
    layout = importlib.import_module("components.layout")
    run.st.output.clear()
    layout.navbar("palmares")
    html = run.st.output[0]
    assert len(re.findall(r'<a class="fc10-nav-link', html)) == 5
    for label in ("INICIO", "NOSOTROS", "PALMARÉS", "RÉCORDS Y ESTADÍSTICAS", "COMUNIDAD"):
        assert f">{label}<" in html
    assert re.search(r'fc10-nav-link active"[^>]*>PALMARÉS<', html) and "data:image/png;base64" in html


def test_css_uses_arial_palette_and_no_external_fonts():
    css = (settings.STYLES_DIR / "main.css").read_text(encoding="utf-8")
    assert "font-family: Arial" in css and "@import" not in css and "googleapis" not in css and "serif" not in css.replace("sans-serif", "")
    for hexcolor in ("#081A33", "#1769E0", "#F3F6FA", "#FFFFFF", "#14243B", "#6C7B90", "#E5EAF1"):
        assert hexcolor in css
    for query in ("max-width: 1100px", "max-width: 820px", "max-width: 640px"):
        assert query in css
