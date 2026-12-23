
import sqlglot
from sqlglot import exp


def validate_sql(sql):
    """
    Validate generated SQLite SQL using SQLGlot.
    Allow only one read-only SELECT statement.
    Supports CTEs and nested queries.
    """

    if not sql or not sql.strip():
        return False, "SQL query is empty."

    sql = sql.replace("```sql", "")
    sql = sql.replace("```SQL", "")
    sql = sql.replace("```", "").strip()

    try:
        statements = sqlglot.parse(sql, read="sqlite")

        # Reject empty or multiple statements
        if not statements or len(statements) != 1:
            return False, "Exactly one SQL statement is allowed."

        parsed = statements[0]

        if parsed is None:
            return False, "Invalid SQL query."

        # Only SELECT statements and SELECT-based CTEs
        if not isinstance(parsed, exp.Query):
            return False, "Only SELECT queries are allowed."

        # Reject SELECT INTO
        if parsed.args.get("into") is not None:
            return False, "SELECT INTO is not allowed."

        return True, sql

    except sqlglot.errors.ParseError:
        return False, "Invalid SQL syntax. Please check the query."
