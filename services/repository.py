"""Capa de acceso con caché para Streamlit. Los servicios puros no dependen de Streamlit; aquí se cachean."""
from __future__ import annotations

import pandas as pd
import streamlit as st

from config import settings
from services import content as content_service
from services import database
from services.content import ContentIndex
from services.database import LoadReport


@st.cache_data(ttl=settings.CACHE_TTL_SECONDS, show_spinner=False)
def _records(signature: float) -> tuple[pd.DataFrame, LoadReport]:
    return database.load_records()


@st.cache_data(ttl=settings.CACHE_TTL_SECONDS, show_spinner=False)
def _content(signature: float) -> tuple[ContentIndex, LoadReport]:
    return content_service.load_content()


def get_records() -> pd.DataFrame:
    """Registros normalizados. `signature` cambia cuando se edita un archivo, así la caché se renueva sola."""
    return _records(content_service.content_signature())[0]


def get_content() -> ContentIndex:
    return _content(content_service.content_signature())[0]


def get_reports() -> list[LoadReport]:
    sig = content_service.content_signature()
    return [_records(sig)[1], _content(sig)[1]]
