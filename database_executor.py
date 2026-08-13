import sqlite3


DATABASE_NAME = "company.db"


def execute_sql(sql):

    connection = sqlite3.connect(DATABASE_NAME)

    try:

        cursor = connection.cursor()

        cursor.execute(sql)

        results = cursor.fetchall()

        if cursor.description is not None:

            column_names = [
                description[0]
                for description in cursor.description
            ]

        else:

            column_names = []

        return column_names, results

    except sqlite3.Error as e:

        raise RuntimeError(
            f"Database error: {str(e)}"
        )

    finally:

        connection.close()