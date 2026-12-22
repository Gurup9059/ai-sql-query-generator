import sqlite3
import json
from pathlib import Path

ROOT = Path("benchmark/bird_package/minidev/MINIDEV/dev_databases")
OUTPUT = Path("benchmark/bird_database_schemas.json")

schemas = {}

for db_file in sorted(ROOT.rglob("*.sqlite")):
    db_name = db_file.stem

    with sqlite3.connect(db_file.resolve().as_uri() + "?mode=ro", uri=True) as conn:
        tables = conn.execute("""
            SELECT name
            FROM sqlite_master
            WHERE type = 'table'
              AND name NOT LIKE 'sqlite_%'
            ORDER BY name
        """).fetchall()

        schemas[db_name] = {}

        for (table,) in tables:
            columns = conn.execute(
                f'PRAGMA table_info("{table}")'
            ).fetchall()

            schemas[db_name][table] = [
                {
                    "name": col[1],
                    "type": col[2],
                    "primary_key": bool(col[5])
                }
                for col in columns
            ]

with open(OUTPUT, "w", encoding="utf-8") as f:
    json.dump(schemas, f, indent=2, ensure_ascii=False)

print("Databases inspected:", len(schemas))
print("Total tables:", sum(len(t) for t in schemas.values()))
print("Saved:", OUTPUT)
