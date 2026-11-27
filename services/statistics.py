"""Estadísticas calculadas EXCLUSIVAMENTE a partir de los registros cargados. Nada se estima ni se inventa."""
from __future__ import annotations

from collections import Counter

import pandas as pd

from config import settings


def _winner_rows(records: pd.DataFrame, collection_id: str | None = None) -> pd.DataFrame:
    sub = records[records["status"] == "winner"]
    return sub if collection_id is None else sub[sub["collection_id"] == collection_id]


def overview(records: pd.DataFrame) -> dict:
    """Cifras generales de la portada. `distinct_winners` cuenta nombres distintos (personas y clubes) en todas las colecciones."""
    if records.empty:
        return {"total_records": 0, "distinct_winners": 0, "year_min": None, "year_max": None, "collections": 0}
    names = {n for ws in _winner_rows(records)["winners"] for n in ws}
    return {
        "total_records": int(len(records)),
        "distinct_winners": len(names),
        "year_min": int(records["year"].min()),
        "year_max": int(records["year"].max()),
        "collections": int(records["collection_id"].nunique()),
    }


def collection_summary(records: pd.DataFrame) -> pd.DataFrame:
    """Una fila por colección: registros, ediciones con ganador confirmado, pendientes, sin entrega y cobertura."""
    rows = []
    for c in settings.ALL_COLLECTIONS:
        sub = records[records["collection_id"] == c.id]
        if sub.empty:
            continue
        rows.append({
            "collection_id": c.id, "colección": c.label, "registros": len(sub),
            "con_ganador": int((sub["status"] == "winner").sum()),
            "por_confirmar": int((sub["status"] == "pending").sum()),
            "sin_entrega": int((sub["status"] == "no_award").sum()),
            "desde": int(sub["year"].min()), "hasta": int(sub["year"].max()),
            "ganadores_distintos": len({n for ws in sub[sub["status"] == "winner"]["winners"] for n in ws}),
        })
    return pd.DataFrame(rows)


def title_counts(records: pd.DataFrame, collection_id: str, top: int | None = None) -> pd.DataFrame:
    """Títulos por ganador DENTRO de una misma colección. Una edición compartida cuenta como título para cada co-ganador."""
    counter: Counter[str] = Counter()
    shared: Counter[str] = Counter()
    for ws in _winner_rows(records, collection_id)["winners"]:
        for n in ws:
            counter[n] += 1
            if len(ws) > 1:
                shared[n] += 1
    rows = [{"ganador": n, "títulos": c, "compartidos": shared[n]} for n, c in counter.items()]
    out = pd.DataFrame(rows, columns=["ganador", "títulos", "compartidos"])
    out = out.sort_values(["títulos", "ganador"], ascending=[False, True], kind="stable").reset_index(drop=True)
    return out.head(top) if top else out


def history_table(records: pd.DataFrame) -> pd.DataFrame:
    """Tabla año × colección con el texto exacto de la base (incluye «No se entregó» / «Por confirmar»)."""
    if records.empty:
        return pd.DataFrame()
    labels = {c.id: c.tab for c in settings.COLLECTIONS}
    sub = records[records["collection_id"].isin(labels)].copy()
    sub["col"] = sub["collection_id"].map(labels)
    table = sub.pivot_table(index="year", columns="col", values="winner", aggfunc=lambda s: " · ".join(s))
    table = table.reindex(columns=[labels[c.id] for c in settings.COLLECTIONS if labels[c.id] in table.columns])
    return table.sort_index(ascending=False).fillna("—")
