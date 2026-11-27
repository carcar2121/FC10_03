"""Configuración central de FC10: rutas, paleta, colecciones y textos base."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
ASSETS_DIR = ROOT / "assets"
CONTENT_DIR = ROOT / "content"
STYLES_DIR = ROOT / "styles"
ARTICLES_DIR = CONTENT_DIR / "articles"

CSV_PATH = DATA_DIR / "FC10_base_datos.csv"
XLSX_PATH = DATA_DIR / "FC10_base_datos.xlsx"
# Archivo OPCIONAL. Se activa solo cuando el administrador agrega registros verificados.
FEMALE_CSV_PATH = DATA_DIR / "FC10_balon_de_oro_femenino.csv"
FEMALE_COLUMN = "Ganadoras de Balón de Oro Femenino"

LOGO_PATH = ASSETS_DIR / "logo_fc10.png"
# El archivo del logo NUNCA se modifica. Esta opción solo cambia cómo se muestra sobre la barra azul marino:
#   "white"    -> el trazo negro se muestra en blanco (derivado en memoria, el PNG queda intacto)
#   "original" -> se muestra tal cual, dentro de una pastilla blanca
LOGO_ON_DARK = "white"

SITE_NAME = "FC10"
SITE_TAGLINE = "La enciclopedia de la historia del fútbol"
FORM_URL = (
    "https://forms.cloud.microsoft/Pages/ResponsePage.aspx?id="
    "d1_RKkjT-02kscIk7Mr-aMAwOq-IwwpMmEXR7soT7LNUQlRTMEhJRkxHSTJWNFBFMldJTUJYTjc3SS4u"
)
CACHE_TTL_SECONDS = 30  # los cambios en content/ y data/ aparecen en ~30 s

PALETTE = {
    "navy": "#081A33", "blue": "#1769E0", "bg": "#F3F6FA", "white": "#FFFFFF",
    "text": "#14243B", "muted": "#6C7B90", "border": "#E5EAF1",
}

# (id de página, etiqueta). Exactamente cinco secciones principales.
NAV = (
    ("inicio", "INICIO"),
    ("nosotros", "NOSOTROS"),
    ("palmares", "PALMARÉS"),
    ("estadisticas", "RÉCORDS Y ESTADÍSTICAS"),
    ("comunidad", "COMUNIDAD"),
)
# Páginas internas (no aparecen en la barra) y la sección que resaltan.
INTERNAL_PAGES = {"historia": "palmares", "articulo": "palmares", "perfil": "palmares"}


@dataclass(frozen=True)
class Collection:
    id: str
    label: str            # nombre completo
    tab: str              # etiqueta en las pestañas de Palmarés
    column_keyword: str   # fragmento (sin acentos, minúsculas) para detectar la columna del CSV
    intro: str
    blurb: str            # texto corto para la portada
    context: str = ""     # nota histórica visible en Palmarés


BALON = Collection(
    "balon-de-oro", "Balón de Oro", "Balón de Oro", "balon de oro",
    "El reconocimiento individual más conocido del fútbol, creado por la revista France Football en 1956.",
    "El premio individual creado por France Football en 1956.",
    "FC10 conserva cada edición tal como aparece en su base de datos. Una edición sin entrega se muestra como tal.",
)
BOTA = Collection(
    "bota-de-oro", "Bota de Oro", "Bota de Oro", "bota de oro",
    "El premio al máximo goleador de las ligas europeas, año por año.",
    "Los máximos goleadores de las ligas europeas.",
    "Cuando la base registra más de un ganador en una edición, los nombres aparecen separados con «/».",
)
LIGA = Collection(
    "liga-mx", "Liga MX", "Liga MX", "liga mx",
    "Los campeones del fútbol mexicano registrados en el archivo de FC10.",
    "Los campeones del fútbol mexicano.",
    "El torneo ha usado formatos como Verano, Invierno, Apertura y Clausura. FC10 conserva los nombres de "
    "torneo tal como estén en la base y no los simplifica. La base actual registra un campeón por año.",
)
CHAMPIONS = Collection(
    "champions-league", "Champions League", "Champions", "champions league",
    "La máxima competición de clubes de Europa, desde la Copa de Europa hasta la Champions League.",
    "La historia de la máxima competición europea de clubes.",
    "La competición histórica incluye la era de la Copa de Europa (desde 1955-56) y la era de la Champions "
    "League (desde 1992-93). El año mostrado corresponde al de la final: la edición 1999-2000 se registra "
    "como 2000. FC10 no confunde la temporada con el año natural.",
)
BALON_FEMENINO = Collection(
    "balon-de-oro-femenino", "Balón de Oro Femenino", "Femenino", "ganadoras de balon de oro femenino",
    "El reconocimiento individual a la mejor futbolista del año.",
    "El reconocimiento a la mejor futbolista del año.",
)

COLLECTIONS = (BALON, BOTA, LIGA, CHAMPIONS)       # orden de las pestañas de Palmarés
HOME_ORDER = (BALON, BOTA, CHAMPIONS, LIGA)        # orden de las tarjetas de la portada
ALL_COLLECTIONS = COLLECTIONS + (BALON_FEMENINO,)
COLLECTION_BY_ID = {c.id: c for c in ALL_COLLECTIONS}

# Perfiles enciclopédicos: carpeta, etiquetas y campos que se muestran.
PROFILE_KINDS = {
    "player": {
        "dir": "players", "label": "Jugador", "plural": "Jugadores", "assets": "players",
        "facts": (("nationality", "Nacionalidad"), ("birth_date", "Nacimiento"), ("position", "Posición")),
        "lists": (("clubs", "Clubes"), ("achievements", "Logros importantes"),
                  ("awards", "Premios individuales"), ("records", "Récords")),
    },
    "club": {
        "dir": "clubs", "label": "Club", "plural": "Clubes", "assets": "clubs",
        "facts": (("country", "País"), ("founded", "Fundación")),
        "lists": (("titles", "Títulos"), ("important_seasons", "Temporadas importantes"),
                  ("related_players", "Jugadores relacionados")),
    },
    "competition": {
        "dir": "competitions", "label": "Competición", "plural": "Competiciones", "assets": "competitions",
        "facts": (("organizer", "Organizador"), ("first_edition", "Primera edición"), ("format", "Formato")),
        "lists": (("important_editions", "Ediciones importantes"),),
    },
}
