"""Sección 5 · COMUNIDAD."""
from __future__ import annotations

from components import blocks as b
from components.layout import render_html
from config import settings

IDEAS = (
    ("Una final histórica", "Un partido que cambió una época."),
    ("Un jugador legendario", "Alguien que merece un perfil en el archivo."),
    ("Un club", "Su historia, sus temporadas, sus títulos."),
    ("Una temporada", "Un año que vale la pena contar completo."),
    ("Un récord", "Una marca que aún se recuerda."),
    ("Un hecho importante", "Un momento que marcó al fútbol."),
)
STEPS = (
    ("1. Cuéntanos", "Llena el formulario con tu propuesta. No necesitas cuenta ni registro."),
    ("2. Revisamos", "Evaluamos cada propuesta y buscamos fuentes confiables que la respalden."),
    ("3. Publicamos", "Las historias seleccionadas se publican en FC10 con sus fuentes."),
)


def render(params: dict) -> None:
    render_html(
        '<div class="fc10-page-head">' + b.eyebrow("Comunidad") + b.heading(1, "Propón una historia.")
        + '<p class="fc10-lead">El fútbol tiene miles de historias. Ayúdanos a descubrirlas.</p>'
        + '<p class="fc10-p" style="max-width:720px">Cualquier persona puede sugerir un tema. Revisamos todas las propuestas y las historias '
          'seleccionadas pueden publicarse en FC10 una vez verificadas.</p>'
        + f'<div style="margin-top:28px">{b.button("Enviar mi propuesta", settings.FORM_URL, external=True)}</div></div>')

    render_html('<section class="fc10-section">' + b.eyebrow("Qué puedes proponer") + b.heading(2, "Todo lo que merece recordarse")
                + b.grid([b.feature(t, d) for t, d in IDEAS]) + "</section>")

    render_html('<section class="fc10-section">' + b.eyebrow("Cómo funciona") + b.heading(2, "Sencillo y sin registro")
                + b.grid([b.feature(t, d) for t, d in STEPS]) + "</section>")

    render_html('<section class="fc10-section">' + b.note(
        "El formulario se abre en una pestaña nueva (Microsoft Forms). No es necesario crear una cuenta en FC10. "
        "Enviar una propuesta no garantiza su publicación: todas se revisan y deben poder respaldarse con fuentes.") + "</section>")
