from sql_generator import generate_sql


question = "Show me all customers from Chennai."

sql = generate_sql(question)

print("Generated SQL:")
print(sql)