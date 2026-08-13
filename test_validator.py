from sql_validator import validate_sql


# Safe query
safe_sql = """
SELECT customer_name, city
FROM customers
WHERE city = 'Chennai'
"""

is_valid, result = validate_sql(safe_sql)

print("Safe query:")
print("Valid:", is_valid)
print("Result:", result)


# Dangerous query
dangerous_sql = """
DROP TABLE customers
"""

is_valid, result = validate_sql(dangerous_sql)

print("\nDangerous query:")
print("Valid:", is_valid)
print("Result:", result)