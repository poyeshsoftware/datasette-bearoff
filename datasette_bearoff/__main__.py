"""Create a new, directly browsable database. Existing files are never replaced."""
import argparse
from contextlib import closing
from pathlib import Path
import sqlite3

from . import positions, prepare_connection


def build(path):
    path = Path(path)
    path.touch(exist_ok=False)
    with closing(sqlite3.connect(path)) as db, db:
        prepare_connection(db)
        db.execute("""create table positions(
           layout text primary key, remaining integer, pips integer,
           mean_turns real, p90 integer, by_three real)""")
        db.executemany("""insert into positions
          select ?1, ?2, bo_pips(?1), bo_mean_turns(?1), bo_quantile(?1,0.9),
            bo_finish_by(?1,3)""",
          ((",".join(map(str, side)), sum(side)) for side in positions()))
        db.execute("create index by_pips on positions(pips, remaining, mean_turns)")
        db.execute("create index by_deadline on positions(p90, by_three)")
        return db.execute("select count(*) from positions").fetchone()[0]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("database", type=Path)
    target = parser.parse_args().database
    try:
        count = build(target)
    except FileExistsError:
        parser.error(f"{target} already exists. Choose a new path.")
    print(f"{count:,} positions written to {target}")
