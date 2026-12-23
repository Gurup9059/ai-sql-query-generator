import pytest
from sql_validator import validate_sql
from database_executor import execute_sql


def test_select_query_allowed():
    assert validate_sql("SELECT * FROM customers")[0] is True


def test_cte_query_allowed():
    sql = "WITH c AS (SELECT * FROM customers) SELECT * FROM c"
    assert validate_sql(sql)[0] is True


@pytest.mark.parametrize("sql", [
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
])
def test_risky_sql_blocked(sql):
    assert validate_sql(sql)[0] is False


def test_read_only_database():
    with pytest.raises(RuntimeError):
        execute_sql("DELETE FROM customers")


def test_row_limit():
    sql = """
    WITH RECURSIVE n(x) AS (
        SELECT 1 UNION ALL SELECT x+1 FROM n WHERE x<501
    )
    SELECT x FROM n
    """
    with pytest.raises(RuntimeError, match="maximum limit"):
        execute_sql(sql)
def test_query_timeout():
    sql = """
    WITH RECURSIVE n(x) AS (
        SELECT 1
        UNION ALL
        SELECT x + 1 FROM n WHERE x < 100000000
    )
    SELECT SUM(x) FROM n
    """

    with pytest.raises(RuntimeError, match="interrupted"):
        execute_sql(sql)