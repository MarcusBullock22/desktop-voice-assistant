"""Run with Mai stopped. SQLite online backup includes committed WAL data."""

import argparse
import sqlite3
from contextlib import closing
from datetime import datetime
from pathlib import Path

FILES = ("memory.sqlite3", "workspace.sqlite3", "lists.sqlite3")


def copy(src, dest, *, restore=False):
    dest.mkdir(parents=True, exist_ok=True)
    for name in FILES:
        source = src / name
        if not source.is_file():
            continue
        with closing(sqlite3.connect(source.as_uri() + "?mode=ro", uri=True)) as db:
            if db.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
                raise ValueError("Damaged database")
            tmp = dest / (name + ".new")
            with closing(sqlite3.connect(tmp)) as out:
                db.backup(out)
                if restore and name == "workspace.sqlite3" and (dest / name).is_file():
                    # A restore should never reset this PC's monthly spending counters.
                    out.execute("ATTACH DATABASE ? AS live", (str(dest / name),))
                    with out:
                        out.execute("""INSERT INTO charges SELECT * FROM live.charges
                        WHERE month IN (SELECT month FROM live.charges EXCEPT SELECT month FROM main.charges)""")
                        for month, count, spent in out.execute(
                            "SELECT month,count(*),sum(cents) FROM live.charges GROUP BY month"
                        ).fetchall():
                            n, total = out.execute(
                                "SELECT count(*),sum(cents) FROM main.charges WHERE month=?",
                                (month,),
                            ).fetchone()
                            if count >= n and spent >= total:
                                out.execute(
                                    "DELETE FROM main.charges WHERE month=?", (month,)
                                )
                                out.execute(
                                    "INSERT INTO main.charges SELECT * FROM live.charges WHERE month=?",
                                    (month,),
                                )
                            elif count > n or spent > total:
                                raise ValueError("Conflicting budget histories")
            tmp.replace(dest / name)


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("--restore", type=Path)
    args = cli.parse_args()
    root = Path.home() / ".mai"
    backup = root / "backups" / datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    copy(root, backup)
    print("Snapshot", backup)
    if args.restore:
        if not any((args.restore / f).is_file() for f in FILES):
            cli.error("No backup found")
        copy(args.restore.resolve(), root, restore=True)
