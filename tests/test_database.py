import hashlib
from pathlib import Path

import pandas as pd
import pytest

from config import settings
from services import database as db
from services import statistics as stats

ROOT = Path(__file__).resolve().parent.parent


@pytest.fixture(scope="module")
def loaded():
    return db.load_records()


def test_original_database_is_untouched():
    """La copia original conserva su huella y coincide con los datos de trabajo."""
    sums = (ROOT / "data/original/SHA256SUMS.txt").read_text().split()
    expected = dict(zip(sums[1::2], sums[0::2]))
    for name, digest in expected.items():
        assert hashlib.sha256((ROOT / "data/original" / name).read_bytes()).hexdigest() == digest
    assert (ROOT / "data/original/FC10_base_datos.csv").read_bytes() == settings.CSV_PATH.read_bytes()


def test_loads_four_collections_with_27_records_each(loaded):
    df, report = loaded
    assert report.errors == []
    assert df.groupby("collection_id").size().to_dict() == {
        "balon-de-oro": 27, "bota-de-oro": 27, "champions-league": 27, "liga-mx": 27}
    assert df["year"].min() == 2000 and df["year"].max() == 2026


def test_column_detection_ignores_accents_and_order():
    cols = ["Ganadores de Liga MX", "Ganadores de Balón de Oro", "Ganadores de Bota de Oro", "Ganadores de Champions League"]
    assert db.detect_column(cols, settings.BALON) == "Ganadores de Balón de Oro"
    assert db.detect_column(cols, settings.LIGA) == "Ganadores de Liga MX"
    assert db.detect_column(["Otra"], settings.BOTA) is None


def test_accents_survive_the_utf8_bom(loaded):
    df, _ = loaded
    names = " ".join(df["winner"])
    for expected in ("Ousmane Dembélé", "Luka Modrić", "Pavel Nedvěd", "Ronaldo Nazário", "Bayern de Múnich"):
        assert expected in names


@pytest.mark.parametrize("cell,year,label,winner,status", [
    ("2023 Lionel Messi", 2023, "2023", "Lionel Messi", "winner"),
    ("2020 No se entregó", 2020, "2020", "No se entregó", "no_award"),
    ("2026 Por confirmar", 2026, "2026", "Por confirmar", "pending"),
    ("Apertura 2023 América", 2023, "Apertura 2023", "América", "winner"),
    ("1999-2000 Real Madrid", 2000, "1999-2000", "Real Madrid", "winner"),
    ("1999-00 Real Madrid", 2000, "1999-00", "Real Madrid", "winner"),
])
def test_parse_cell(cell, year, label, winner, status):
    r = db.parse_cell(cell)
    assert (r["year"], r["season_label"], r["winner"], r["status"]) == (year, label, winner, status)


def test_parse_cell_rejects_empty_and_malformed():
    assert db.parse_cell(None) is None
    assert db.parse_cell(float("nan")) is None
    assert db.parse_cell("   ") is None
    assert db.parse_cell("Sin año") is None


def test_co_winners_are_split_but_raw_text_is_kept(loaded):
    df, _ = loaded
    row = db.get_record(df, "bota-de-oro", 2014)
    assert row["winners"] == ["Cristiano Ronaldo", "Luis Suárez"]
    assert row["winner"] == "Cristiano Ronaldo / Luis Suárez"
    assert row["raw_cell"] == "2014 Cristiano Ronaldo / Luis Suárez"


def test_special_statuses_are_not_counted_as_winners(loaded):
    df, _ = loaded
    assert db.get_record(df, "balon-de-oro", 2020)["status"] == "no_award"
    assert db.get_record(df, "liga-mx", 2026)["status"] == "pending"
    assert db.get_record(df, "balon-de-oro", 2020)["winners"] == []


def test_sorted_newest_first(loaded):
    df, _ = loaded
    years = db.records_for(df, "champions-league")["year"].tolist()
    assert years == sorted(years, reverse=True) and years[0] == 2026


def test_search_by_winner_year_and_accents(loaded):
    df, _ = loaded
    assert not db.search_records(df, "Modric").empty            # sin acento encuentra «Modrić»
    assert db.search_records(df, "MESSI")["winner"].str.contains("Messi").all()
    assert (db.search_records(df, "2023")["year"] == 2023).all()
    assert len(db.search_records(df, "2023 messi")) >= 1         # varios términos
    assert len(db.search_records(df, "")) == len(df)


def test_search_empty_state_and_hostile_input(loaded):
    df, _ = loaded
    assert db.search_records(df, "zzzz-no-existe").empty
    assert db.search_records(df, "<script>alert(1)</script>").empty
    assert db.search_records(df, "x" * 10_000).empty


def test_missing_and_broken_files_are_reported(tmp_path):
    df, rep = db.load_records(tmp_path / "nope.csv", None)
    assert df.empty and rep.errors
    bad = tmp_path / "bad.csv"
    bad.write_text("Ganadores de Balón de Oro\nsin formato\n\n2001 Alguien\n", encoding="utf-8")
    df, rep = db.load_records(bad, None)
    assert len(df) == 1 and any("no tiene el formato" in e for e in rep.errors)
    assert any("Bota de Oro" in e for e in rep.errors)  # columna ausente


def test_optional_female_file_activates_selector_data(tmp_path):
    f = tmp_path / "f.csv"
    f.write_text(f"{settings.FEMALE_COLUMN}\n2024 Persona de Prueba\n", encoding="utf-8-sig")
    df, rep = db.load_records(settings.CSV_PATH, f)
    assert rep.errors == []
    assert len(db.records_for(df, settings.BALON_FEMENINO.id)) == 1


def test_xlsx_equals_csv():
    ok, problems = db.validate_xlsx_matches_csv()
    assert ok, problems


def test_statistics(loaded):
    df, _ = loaded
    o = stats.overview(df)
    assert (o["total_records"], o["year_min"], o["year_max"], o["collections"]) == (108, 2000, 2026, 4)
    balon = stats.title_counts(df, "balon-de-oro")
    assert balon.iloc[0].tolist()[:2] == ["Lionel Messi", 8]
    assert balon["títulos"].sum() == 26                          # 27 ediciones − 1 sin entrega
    champ = stats.title_counts(df, "champions-league")
    assert champ.iloc[0].tolist()[:2] == ["Real Madrid", 8]
    bota = stats.title_counts(df, "bota-de-oro")
    assert bota.set_index("ganador").loc["Luis Suárez", "compartidos"] == 1
    liga = stats.collection_summary(df).set_index("collection_id").loc["liga-mx"]
    assert (liga["con_ganador"], liga["por_confirmar"]) == (26, 1)
    assert stats.history_table(df).shape == (27, 4)


def test_statistics_on_empty_data():
    empty = db.empty_records()
    assert stats.overview(empty)["total_records"] == 0
    assert stats.title_counts(empty, "balon-de-oro").empty
    assert isinstance(stats.collection_summary(empty), pd.DataFrame)
