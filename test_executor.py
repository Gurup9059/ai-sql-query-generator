from database_executor import execute_sql


sql = """
SELECT customer_name, city
FROM customers
WHERE city = 'Chennai'
"""

columns, results = execute_sql(sql)

print("Columns:")
print(columns)

print("\nResults:")

for row in results:
    print(row)