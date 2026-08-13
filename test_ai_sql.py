from sql_generator import generate_sql
from sql_validator import validate_sql
from database_executor import execute_sql


question = "Who are the top 5 customers by sales?"


print("User Question:")
print(question)

print("\nGenerating SQL...")

sql = generate_sql(question)

print("\nGenerated SQL:")
print(sql)


print("\nValidating SQL...")

is_valid, validation_result = validate_sql(sql)

if not is_valid:
    print("SQL rejected!")
    print(validation_result)

else:
    print("SQL is valid!")

    print("\nExecuting SQL...")

    columns, results = execute_sql(validation_result)

    print("\nColumns:")
    print(columns)

    print("\nResults:")

    for row in results:
        print(row)