import re


def validate_sql(sql):
    """
    Validate that the generated SQL is safe to execute.
    Only SELECT queries are allowed.
    """

    if not sql:
        return False, "SQL query is empty."

    # Remove markdown code blocks
    sql = sql.replace("```sql", "")
    sql = sql.replace("```SQL", "")
    sql = sql.replace("```", "")
    sql = sql.strip()

    if not sql:
        return False, "SQL query is empty."

    # Only SELECT statements are allowed
    if not sql.upper().startswith("SELECT"):
        return False, "Only SELECT queries are allowed."

    # Block dangerous SQL operations
    forbidden_keywords = [
        "DROP",
        "DELETE",
        "UPDATE",
        "INSERT",
        "ALTER",
        "CREATE",
        "REPLACE",
        "TRUNCATE",
        "ATTACH",
        "DETACH"
    ]

    upper_sql = sql.upper()

    for keyword in forbidden_keywords:

        pattern = r"\b" + keyword + r"\b"

        if re.search(pattern, upper_sql):
            return False, (
                f"Forbidden SQL operation detected: {keyword}"
            )

    # Prevent multiple SQL statements
    statements = [
        statement.strip()
        for statement in sql.split(";")
        if statement.strip()
    ]

    if len(statements) > 1:
        return False, "Multiple SQL statements are not allowed."

    return True, sql