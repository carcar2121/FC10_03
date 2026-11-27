"""Sustituto mínimo de `streamlit` para pruebas de humo y para exportar una versión estática.
No renderiza nada: guarda el HTML que cada vista intentó mostrar.

Con `static=True` (lo usa export_static.py) los campos de búsqueda y el selector se convierten en HTML
con clases propias, y las columnas se agrupan en una fila, para poder abrir el sitio sin Streamlit."""
from __future__ import annotations

import types
from contextlib import contextmanager

from utils.text import esc


def build(widget_values: dict | None = None, query: dict | None = None, static: bool = False):
    st = types.ModuleType("streamlit")
    st.output: list[str] = []
    st.widgets = widget_values if widget_values is not None else {}
    st.query_params = dict(query or {})
    st._current = None
    st._groups: list[list[list[str]]] = []

    def emit(html_text: str) -> None:
        (st.output if st._current is None else st._current).append(html_text)

    def cache_data(*a, **k):
        if a and callable(a[0]) and not k:
            return a[0]
        return lambda fn: fn

    @contextmanager
    def _plain():
        yield

    def markdown(body, unsafe_allow_html=False, **k):
        emit(body)

    def columns(spec, **k):
        n = spec if isinstance(spec, int) else len(spec)
        if not static:
            return [_plain() for _ in range(n)]
        bufs: list[list[str]] = [[] for _ in range(n)]
        st._groups.append(bufs)
        emit(f"@@COLS{len(st._groups) - 1}@@")

        def make(buf):
            @contextmanager
            def ctx():
                prev = st._current
                st._current = buf
                try:
                    yield
                finally:
                    st._current = prev
            return ctx()
        return [make(b) for b in bufs]

    def text_input(label, key=None, value="", placeholder="", **k):
        if static:
            emit(f'<input type="search" class="fc10-static-search" data-key="{esc(key)}" placeholder="{esc(placeholder or label)}" '
                 f'aria-label="{esc(label)}" autocomplete="off">')
        return st.widgets.get(key, value)

    def radio(label, options, key=None, **k):
        current = st.widgets.get(key, options[0])
        if static:
            pills = "".join(
                f'<a class="fc10-pill{" active" if o == current else ""}" target="_self" '
                f'href="?p=palmares&amp;c=balon-de-oro{"&amp;g=f" if o == "Femenino" else ""}">{esc(o)}</a>' for o in options)
            emit(f'<div class="fc10-static-radio">{pills}</div>')
        return current

    def resolve(html_text: str) -> str:
        """Sustituye los marcadores de columnas por una fila con el contenido de cada columna (modo estático)."""
        for i, bufs in enumerate(st._groups):
            row = '<div class="fc10-cols">' + "".join(f"<div>{''.join(b)}</div>" for b in bufs) + "</div>"
            html_text = html_text.replace(f"@@COLS{i}@@", row)
        return html_text

    st.cache_data = cache_data
    st.markdown = markdown
    st.columns = columns
    st.text_input = text_input
    st.radio = radio
    st.set_page_config = lambda **k: None
    st.resolve = resolve
    return st
