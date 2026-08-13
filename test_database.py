import sqlite3

connection = sqlite3.connect("company.db")

cursor = connection.cursor()

cursor.execute("""
    SELECT
        customers.customer_name,
        SUM(products.price * orders.quantity) AS total_sales
    FROM orders
    JOIN customers
        ON orders.customer_id = customers.customer_id
    JOIN products
        ON orders.product_id = products.product_id
    GROUP BY customers.customer_name
    ORDER BY total_sales DESC
    LIMIT 5
""")

results = cursor.fetchall()

for row in results:
    print(row)

connection.close()