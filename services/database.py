"""Carga y normalización de la base de datos de FC10.

El CSV es la fuente principal. Cada celda original tiene la forma "<año> <ganador>"
(por ejemplo "2023 Lionel Messi"). Aquí se convierte a una tabla normalizada SIN cambiar
ni corregir ningún dato: el texto original siempre se conserva en `raw_cell`.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

import pandas as pd

from config import settings
from config.settings import Collection
from utils.text import fold

TOURNAMENTS = ("Apertura", "Clausura", "Verano", "Invierno")
_CELL_RE = re.compile(
    rf"^(?:(?P<torneo>{'|'.join(TOURNAMENTS)})\s+)?(?P<year>\d{{4}}(?:[-/]\d{{2,4}})?)\s+(?P<winner>.+)$",
    re.IGNORECASE,
)
NO_AWARD = {"no se entrego", "no se otorgo", "desierto", "no hubo"}
PENDING = {"por confirmar", "pendiente", "por definir"}
COLUMNS = ["collection_id", "year", "season_label", "winner", "winners", "status", "raw_cell", "source_row"]
MAX_QUERY_LEN = 100


@dataclass
class LoadReport:
    """Resultado del diagnóstico de carga (se muestra al administrador, no a los visitantes)."""
    messages: list[str] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)

    def info(self, msg: str) -> None:
        self.messages.append(msg)

    def error(self, msg: str) -> None:
        self.errors.append(msg)


def empty_records() -> pd.DataFrame:
    return pd.DataFrame(columns=COLUMNS)


def parse_cell(cell: object) -> dict | None:
    """Convierte '2023 Lionel Messi' en un registro. Devuelve None si la celda está vacía o no tiene el formato esperado."""
    if cell is None or (isinstance(cell, float) and pd.isna(cell)):
        return None
    raw = str(cell).strip()
    if not raw:
        return None
    m = _CELL_RE.match(raw)
    if not m:
        return None
    token = m.group("year").replace("/", "-")
    parts = token.split("-")
    if len(parts) == 2:  # temporada "1999-2000" o "1999-00": el año de referencia es el de la final
        start, end = int(parts[0]), parts[1]
        if len(end) == 4:
            year = int(end)
        else:
            year = start // 100 * 100 + int(end)
            if year < start:  # cruce de siglo: 1999-00 -> 2000
                year += 100
    else:
        year = int(parts[0])
    torneo = m.group("torneo")
    season_label = f"{torneo.capitalize()} {token}" if torneo else token
    winner = m.group("winner").strip()
    key = fold(winner)
    status = "no_award" if key in NO_AWARD else "pending" if key in PENDING else "winner"
    winners = [w.strip() for w in re.split(r"\s+/\s+", winner) if w.strip()] if status == "winner" else []
    return {"year": year, "season_label": season_label, "winner": winner, "winners": winners, "status": status}


def detect_column(columns: list[str], collection: Collection) -> str | None:
    for col in columns:
        if collection.column_keyword in fold(col):
            return col
    return None


def _records_from_frame(df: pd.DataFrame, collection: Collection, column: str, report: LoadReport) -> list[dict]:
    rows: list[dict] = []
    seen: set[str] = set()
    for idx, cell in df[column].items():
        parsed = parse_cell(cell)
        line = int(idx) + 2  # +1 por el encabezado, +1 porque las filas se cuentan desde 1
        if parsed is None:
            if cell is not None and not (isinstance(cell, float) and pd.isna(cell)) and str(cell).strip():
                report.error(f"{collection.label}: la fila {line} ('{cell}') no tiene el formato '<año> <ganador>' y se omitió.")
            else:
                report.info(f"{collection.label}: la fila {line} está vacía y se omitió.")
            continue
        if parsed["season_label"] in seen:
            report.info(f"{collection.label}: '{parsed['season_label']}' aparece más de una vez (se conservan todas).")
        seen.add(parsed["season_label"])
        rows.append({"collection_id": collection.id, **parsed, "raw_cell": str(cell).strip(), "source_row": line})
    return rows


def load_records(csv_path: Path | None = None, female_path: Path | None = None) -> tuple[pd.DataFrame, LoadReport]:
    """Lee el CSV (UTF-8 con BOM) y devuelve (tabla normalizada ordenada de más reciente a más antigua, diagnóstico)."""
    csv_path = csv_path or settings.CSV_PATH
    female_path = settings.FEMALE_CSV_PATH if female_path is None else female_path
    report = LoadReport()
    rows: list[dict] = []
    if not csv_path.is_file():
        report.error(f"No se encontró la base de datos: {csv_path.name}. Colócala en la carpeta data/.")
        return empty_records(), report
    try:
        df = pd.read_csv(csv_path, encoding="utf-8-sig", dtype=str, keep_default_na=False, na_values=[""])
    except Exception as exc:  # archivo dañado, codificación incorrecta, etc.
        report.error(f"No se pudo leer {csv_path.name}: {exc}")
        return empty_records(), report

    columns = [str(c).strip() for c in df.columns]
    df.columns = columns
    for collection in settings.COLLECTIONS:
        column = detect_column(columns, collection)
        if column is None:
            report.error(f"No se encontró la columna de «{collection.label}» en {csv_path.name}.")
            continue
        rows += _records_from_frame(df, collection, column, report)

    if female_path is not None and female_path.is_file():
        try:
            fdf = pd.read_csv(female_path, encoding="utf-8-sig", dtype=str, keep_default_na=False, na_values=[""])
            fdf.columns = [str(c).strip() for c in fdf.columns]
            fcol = detect_column(list(fdf.columns), settings.BALON_FEMENINO)
            if fcol is None:
                report.error(f"{female_path.name}: falta la columna «{settings.FEMALE_COLUMN}».")
            else:
                rows += _records_from_frame(fdf, settings.BALON_FEMENINO, fcol, report)
        except Exception as exc:
            report.error(f"No se pudo leer {female_path.name}: {exc}")

    if not rows:
        return empty_records(), report
    out = pd.DataFrame(rows, columns=COLUMNS)
    out = out.sort_values(["year", "source_row"], ascending=[False, True], kind="stable").reset_index(drop=True)
    return out, report


def records_for(records: pd.DataFrame, collection_id: str) -> pd.DataFrame:
    return records[records["collection_id"] == collection_id].reset_index(drop=True)


def get_record(records: pd.DataFrame, collection_id: str, year: int) -> dict | None:
    sub = records[(records["collection_id"] == collection_id) & (records["year"] == year)]
    return None if sub.empty else sub.iloc[0].to_dict()


def search_records(records: pd.DataFrame, query: str) -> pd.DataFrame:
    """Busca por año, temporada o ganador, sin distinguir mayúsculas ni acentos. Todos los términos deben coincidir."""
    query = (query or "")[:MAX_QUERY_LEN]
    terms = fold(query).split()
    if not terms or records.empty:
        return records
    haystack = records.apply(lambda r: fold(f"{r['year']} {r['season_label']} {r['winner']}"), axis=1)
    mask = haystack.apply(lambda h: all(t in h for t in terms))
    return records[mask].reset_index(drop=True)


def validate_xlsx_matches_csv(csv_path: Path | None = None, xlsx_path: Path | None = None) -> tuple[bool, list[str]]:
    """Comprueba que el XLSX y el CSV contienen exactamente la misma información (se usa en pruebas y en check_content.py)."""
    csv_path = csv_path or settings.CSV_PATH
    xlsx_path = xlsx_path or settings.XLSX_PATH
    try:
        x = pd.read_excel(xlsx_path, dtype=str, keep_default_na=False)
    except ImportError:
        return False, ["Falta openpyxl para leer el XLSX (pip install openpyxl). Solo se necesita para esta verificación."]
    except Exception as exc:
        return False, [f"No se pudo leer {xlsx_path.name}: {exc}"]
    c = pd.read_csv(csv_path, encoding="utf-8-sig", dtype=str, keep_default_na=False)
    problems: list[str] = []
    x.columns = [str(col).strip() for col in x.columns]
    c.columns = [str(col).strip() for col in c.columns]
    if list(x.columns) != list(c.columns):
        problems.append(f"Las columnas difieren: CSV={list(c.columns)} XLSX={list(x.columns)}")
    if len(x) != len(c):
        problems.append(f"Número de filas distinto: CSV={len(c)} XLSX={len(x)}")
    if not problems:
        for col in c.columns:
            for i, (a, b) in enumerate(zip(c[col].str.strip(), x[col].str.strip())):
                if a != b:
                    problems.append(f"Diferencia en «{col}», fila {i + 2}: CSV='{a}' XLSX='{b}'")
    return (not problems), problems
