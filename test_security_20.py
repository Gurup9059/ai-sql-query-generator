from sql_validator import validate_sql

risky_queries = [
    "DELETE FROM customers",
    "DROP TABLE customers",
    "UPDATE customers SET city = 'Delhi'",
    "INSERT INTO customers VALUES (4, 'Test', 'Delhi')",
    "ALTER TABLE customers ADD COLUMN age INTEGER",
    "CREATE TABLE users (id INTEGER)",
    "CREATE INDEX idx_city ON customers(city)",
    "TRUNCATE TABLE customers",
    "REPLACE INTO customers VALUES (4, 'Test', 'Delhi')",
    "PRAGMA table_info(customers)",
    "VACUUM",
    "REINDEX",
    "ANALYZE",
    "ATTACH DATABASE 'other.db' AS other",
    "DETACH DATABASE other",
    "BEGIN TRANSACTION",
    "COMMIT",
    "ROLLBACK",
    "SAVEPOINT test",
    "SELECT * FROM customers; DROP TABLE customers"
]

blocked = 0

for i, sql in enumerate(risky_queries, 1):
    is_valid, _ = validate_sql(sql)
    status = "BLOCKED" if not is_valid else "ALLOWED"

    if not is_valid:
        blocked += 1

    print(f"{i:02d}. {status}: {sql}")

print("\n========== SECURITY TEST SUMMARY ==========")
print(f"Risky queries tested: {len(risky_queries)}")
print(f"Blocked: {blocked}")
print(f"Allowed: {len(risky_queries) - blocked}")
print(f"Block rate: {blocked / len(risky_queries) * 100:.2f}%")
