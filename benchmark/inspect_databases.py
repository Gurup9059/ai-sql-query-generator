import sqlite3
from pathlib import Path

ROOT = Path("benchmark/bird_package/minidev/MINIDEV/dev_databases")

expected = [
    "california_schools",
    "card_games",
    "codebase_community",
    "debit_card_specializing",
    "european_football_2",
    "financial",
    "formula_1",
    "student_club",
    "superhero",
    "thrombosis_prediction",
    "toxicology",
]

files = [
    p for p in ROOT.rglob("*")
    if p.is_file() and p.suffix.lower() in (".sqlite", ".db")
]

passed = 0

for name in expected:
    matches = [
        p for p in files
        if p.stem == name or p.parent.name == name
    ]

    if not matches:
        print(f"FAIL: {name} - database file not found")
        continue

    db_path = matches[0]

    try:
        with sqlite3.connect(
            db_path.resolve().as_uri() + "?mode=ro", uri=True
        ) as conn:
            integrity = conn.execute("PRAGMA integrity_check").fetchone()[0]
            tables = conn.execute(
                "SELECT name FROM sqlite_master "
                "WHERE type='table' AND name NOT LIKE 'sqlite_%' "
                "ORDER BY name"
            ).fetchall()

        if integrity == "ok" and tables:
            print(f"PASS: {name} | Tables: {len(tables)}")
            passed += 1
        else:
            print(f"FAIL: {name} | Integrity: {integrity}")

    except Exception as e:
        print(f"FAIL: {name} | {e}")

print(f"\nDatabase inspection: {passed}/{len(expected)} passed")
