"""Revisa la base de datos y el contenido sin abrir el sitio.

    py check_content.py

Muestra errores (algo no se puede mostrar) y avisos (algo se puede mejorar), por ejemplo:
un artículo sin «## Fuentes», una imagen que no existe o un perfil enlazado que todavía no se creó.
"""
from __future__ import annotations

import sys

from services import content, database


def main() -> int:
    exit_code = 0
    records, db_report = database.load_records()
    print(f"Base de datos: {len(records)} registros.")
    ok, problems = database.validate_xlsx_matches_csv()
    print("CSV y XLSX equivalentes: " + ("sí" if ok else "NO"))
    for p in problems:
        print("  ·", p)
    index, c_report = content.load_content()
    print(f"Artículos: {len(index.articles)} · " + " · ".join(f"{k}: {len(v)}" for k, v in index.profiles.items()))
    for title, items in (("ERRORES", db_report.errors + c_report.errors), ("AVISOS", db_report.messages + c_report.messages)):
        if items:
            print(f"\n{title}")
            for item in items:
                print("  ·", item)
    if db_report.errors or c_report.errors or not ok:
        exit_code = 1
    if not (db_report.errors or c_report.errors):
        print("\nSin errores.")
    return exit_code


if __name__ == "__main__":
    sys.exit(main())
