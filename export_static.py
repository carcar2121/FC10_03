"""Exporta FC10 como UN solo archivo HTML (site/index.html) que se abre con doble clic, sin instalar nada.

    py export_static.py

Es una VISTA PREVIA estática del mismo diseño y los mismos datos: navegación, pestañas, tarjetas, historias,
perfiles y estadísticas funcionan; la búsqueda se hace en el navegador. El sitio completo y editable sigue
siendo la aplicación de Streamlit (app.py). Vuelve a ejecutar este comando cada vez que cambies datos o contenido.
"""
from __future__ import annotations

import importlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from tests import fake_streamlit  # noqa: E402

st = fake_streamlit.build(static=True)
sys.modules["streamlit"] = st

from components import blocks as b  # noqa: E402
from components import layout  # noqa: E402
from config import settings  # noqa: E402
from services import repository as repo  # noqa: E402
from utils.text import esc  # noqa: E402

EXTRA_CSS = """
.fc10-cols { display: grid; grid-template-columns: 3fr 2fr; gap: 28px; align-items: end; }
.fc10-static-search { width: 100%; box-sizing: border-box; height: 50px; border: 1px solid #E5EAF1; border-radius: 12px; background: #fff;
  padding: 0 16px; font: 15px Arial, Helvetica, sans-serif; color: #14243B; outline: none; }
.fc10-static-search:focus { border-color: #1769E0; box-shadow: 0 0 0 3px rgba(23,105,224,.15); }
.fc10-static-radio { display: flex; gap: 8px; flex-wrap: wrap; }
a.fc10-pill { background: #fff; border: 1px solid #E5EAF1; border-radius: 999px; padding: 9px 20px; font-size: 14px; font-weight: 700;
  color: #14243B !important; text-decoration: none !important; }
a.fc10-pill.active { background: #081A33; border-color: #081A33; color: #fff !important; }
[hidden], .fc10-page[hidden] { display: none !important; }
@media (max-width: 820px) { .fc10-cols { grid-template-columns: 1fr; gap: 14px; } }
"""

JS = r"""
const KNOWN = %KNOWN%;
const fold = s => (s || '').normalize('NFD').replace(/[̀-ͯ]/g, '').toLowerCase().replace(/\s+/g, ' ').trim();
const q = new URLSearchParams(location.search);
function pageKey() {
  const p = q.get('p') || 'inicio';
  if (p === 'palmares') {
    const c = KNOWN.collections.includes(q.get('c')) ? q.get('c') : 'balon-de-oro';
    return 'palmares|c=' + c + ((c === 'balon-de-oro' && q.get('g') === 'f') ? '|g=f' : '');
  }
  if (p === 'historia') return 'historia|c=' + q.get('c') + '|y=' + q.get('y');
  if (p === 'articulo') return 'articulo|s=' + q.get('s');
  if (p === 'perfil') return 'perfil|k=' + q.get('k') + '|s=' + q.get('s');
  return p;
}
let page = document.querySelector('.fc10-page[data-key="' + CSS.escape(pageKey()) + '"]') || document.querySelector('.fc10-page[data-key="notfound"]');
page.hidden = false;
document.title = page.dataset.title;
document.querySelectorAll('a.fc10-nav-link').forEach(a => {
  if (a.getAttribute('href') === '?p=' + page.dataset.active) a.classList.add('active');
});
// Búsqueda en el navegador (sin acentos ni mayúsculas); todos los términos deben coincidir.
page.querySelectorAll('.fc10-static-search').forEach(input => {
  const isTable = (input.dataset.key || '').startsWith('q_history');
  const items = isTable ? [...page.querySelectorAll('table.fc10-table tbody tr')] : [...page.querySelectorAll('.fc10-record')];
  const holder = isTable ? items[0] && items[0].closest('.fc10-table-wrap') : items[0] && items[0].closest('.fc10-grid');
  const count = page.querySelector('.fc10-count');
  const total = items.length;
  const empty = document.createElement('div');
  empty.className = 'fc10-empty'; empty.hidden = true; empty.style.marginTop = '16px';
  empty.innerHTML = '<h3 class="fc10-h3">No encontramos resultados</h3><p>Prueba con un año (por ejemplo 2023) o con otro nombre.</p>';
  if (holder) holder.after(empty);
  input.addEventListener('input', () => {
    const terms = fold(input.value).split(' ').filter(Boolean);
    let shown = 0;
    items.forEach(el => {
      const ok = terms.every(t => fold(el.textContent).includes(t));
      el.hidden = !ok; if (isTable) el.style.display = ok ? '' : 'none';
      if (ok) shown++;
    });
    if (holder) holder.style.display = shown ? '' : 'none';
    empty.hidden = shown !== 0;
    if (count && !isTable) count.textContent = terms.length ? shown + ' de ' + total + ' registros' : total + ' registros disponibles';
  });
});
"""


def render_page(view: str, params: dict, widgets: dict | None = None) -> str:
    st.output.clear()
    st._groups.clear()
    st.widgets.clear()
    st.widgets.update(widgets or {})
    importlib.import_module(f"views.{view}").render(params)
    return st.resolve("".join(st.output))


def main() -> None:
    records = repo.get_records()
    content = repo.get_content()
    pages: list[tuple[str, str, str, str]] = []  # (clave, sección activa, título, html)
    name = settings.SITE_NAME

    for pid, label in settings.NAV:
        pages.append((pid, pid, f"{label.title()} · {name}" if pid != "inicio" else f"{name} · {settings.SITE_TAGLINE}",
                      render_page(pid, {})))
    for c in settings.COLLECTIONS:
        pages.append((f"palmares|c={c.id}", "palmares", f"Palmarés · {c.label} · {name}", render_page("palmares", {"c": c.id})))
    pages.append(("palmares|c=balon-de-oro|g=f", "palmares", f"Palmarés · Balón de Oro Femenino · {name}",
                  render_page("palmares", {"c": "balon-de-oro"}, {"balon_gender": "Femenino"})))
    for _, r in records.iterrows():
        pages.append((f"historia|c={r['collection_id']}|y={int(r['year'])}", "palmares",
                      f"{settings.COLLECTION_BY_ID[r['collection_id']].label} {r['season_label']} · {name}",
                      render_page("historia", {"c": r["collection_id"], "y": str(int(r["year"]))})))
    for slug, art in content.articles.items():
        pages.append((f"articulo|s={slug}", "palmares", f"{art.title} · {name}", render_page("articulo", {"s": slug})))
    for kind, profs in content.profiles.items():
        for slug, prof in profs.items():
            pages.append((f"perfil|k={kind}|s={slug}", "palmares", f"{prof.name} · {name}", render_page("perfil", {"k": kind, "s": slug})))
    nf = b.empty_state("Página no encontrada", "El enlace no corresponde a ninguna página de FC10.", ("Volver al inicio", "?p=inicio"))
    pages.append(("notfound", "inicio", f"Página no encontrada · {name}", nf))

    # Barra y pie se generan una sola vez (el logo pesa) y se comparten entre todas las páginas.
    st.output.clear()
    layout.navbar("")
    nav_html = "".join(st.output)
    st.output.clear()
    layout.footer()
    foot_html = "".join(st.output)

    body = "".join(
        f'<div class="fc10-page" data-key="{esc(k)}" data-active="{esc(a)}" data-title="{esc(t)}" hidden>{h}</div>' for k, a, t, h in pages)
    known = json.dumps({"collections": [c.id for c in settings.COLLECTIONS]})
    css = (settings.STYLES_DIR / "main.css").read_text(encoding="utf-8") + EXTRA_CSS
    html = (f'<!doctype html><html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<title>{esc(name)}</title><style>body{{margin:0}}{css}</style></head><body><div class="stApp"><div data-testid="stAppViewContainer">'
            f'<div data-testid="stMain"><div data-testid="stMainBlockContainer" class="block-container">{nav_html}{body}{foot_html}'
            f'</div></div></div></div><script>{JS.replace("%KNOWN%", known)}</script></body></html>')
    out = ROOT / "site" / "index.html"
    out.parent.mkdir(exist_ok=True)
    out.write_text(html, encoding="utf-8")
    print(f"Listo: {out} ({out.stat().st_size / 1024:.0f} KB, {len(pages)} páginas). Ábrelo con doble clic.")


if __name__ == "__main__":
    main()
