"""Copy a V6 SQLite database into an empty, migrated PostgreSQL: python migrate_sqlite.py instance/db.sqlite"""
import os, sys
from sqlalchemy import create_engine, inspect, select, text, func
from models import Base
def copy(sqlite_path, url):
    src, dst = create_engine(f"sqlite:///{sqlite_path}"), create_engine(url)
    with src.connect() as s, dst.begin() as d:
        for t in Base.metadata.sorted_tables:
            if d.scalar(select(func.count()).select_from(t)): raise SystemExit(f"{t.name} is not empty")
            if not inspect(s).has_table(t.name): continue
            rows = [dict(r) for r in s.execute(text(f"select * from {t.name}")).mappings()]
            for r in rows:
                if t.name == "users" and r["org_id"] == 0: r["org_id"] = None
            if rows: d.execute(t.insert(), rows)
            if "id" in t.c: d.execute(text(f"select setval(pg_get_serial_sequence('{t.name}','id'), coalesce(max(id),0)+1, false) from {t.name}"))
            print(t.name, len(rows))
if __name__ == "__main__": copy(sys.argv[1], os.environ["DATABASE_URL"])
