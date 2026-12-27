from contextlib import closing
import math
from pathlib import Path
import sqlite3

from datasette.app import Datasette
import pytest

from datasette_bearoff import prepare_connection, positions, finish_by, quantile, mean_turns
from datasette_bearoff.__main__ import build

THREE = "3,0,0,0,0,0"


def test_exact_small_distribution():
    assert finish_by(THREE, 0) == 0
    assert finish_by(THREE, 1) == pytest.approx(1/6)
    assert finish_by(THREE, 2) == finish_by(THREE, 30) == 1
    assert mean_turns(THREE) == pytest.approx(11/6)
    assert quantile(THREE, 0.1) == 1
    assert quantile(THREE, 0.9) == 2


def test_bad_imports():
    with closing(sqlite3.connect(":memory:")) as db:
        prepare_connection(db)
        for bad in [None, b"bad", 12, "0,0,0,0,0,0", "16,0,0,0,0,0",
                    "12, 4,0,0,0,0", "-1,2,0,0,0,0", "2,3", "!"*1000]:
            assert db.execute("select bo_pips(?),bo_finish_by(?,1)",(bad,bad)).fetchone() == (None,None)
        for invalid in [None, "5", -1, 0.5]:
            assert finish_by(THREE, invalid) is None
        for invalid in [None, 0, 1.1, math.nan, "0.2"]:
            assert quantile(THREE, invalid) is None


@pytest.mark.asyncio
async def test_datasette_loads_entry_point():
    ds = Datasette(memory=True)
    rows = await ds.get_database("_memory").execute(
        "select bo_pips('2,0,0,0,0,1'), bo_quantile('3,0,0,0,0,0', 0.9)")
    assert tuple(rows.rows[0]) == (8, 2)


def test_build_and_sql(tmp_path):
    path = tmp_path / "demo.db"
    assert build(path) == 54263
    with pytest.raises(FileExistsError):
        build(path)
    with closing(sqlite3.connect(path)) as db:
        prepare_connection(db)
        assert db.execute("""select count(*) from positions where
           p90 < 1 or mean_turns < 1 or by_three < 0 or by_three > 1
           or bo_finish_by(layout, p90) < 0.9
           or bo_finish_by(layout, p90 - 1) >= 0.9""").fetchone()[0] == 0
        for name in ("compare", "gaps"):
            sql = (Path(__file__).parent.parent / "examples" / (name + ".sql")).read_text()
            assert len(db.execute(sql).fetchall()) >= 2
    assert len(set(positions())) == 54263
