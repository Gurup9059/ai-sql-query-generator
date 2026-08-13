import sqlite3


DATABASE_NAME = "company.db"


def create_database():
    connection = sqlite3.connect(DATABASE_NAME)
    cursor = connection.cursor()

    # Create customers table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS customers (
            customer_id INTEGER PRIMARY KEY,
            customer_name TEXT NOT NULL,
            city TEXT NOT NULL
        )
    """)

    # Create products table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS products (
            product_id INTEGER PRIMARY KEY,
            product_name TEXT NOT NULL,
            category TEXT NOT NULL,
            price REAL NOT NULL
        )
    """)

    # Create orders table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS orders (
            order_id INTEGER PRIMARY KEY,
            customer_id INTEGER,
            product_id INTEGER,
            quantity INTEGER NOT NULL,
            order_date TEXT NOT NULL,
            FOREIGN KEY (customer_id) REFERENCES customers(customer_id),
            FOREIGN KEY (product_id) REFERENCES products(product_id)
        )
    """)

    # Insert customers
    customers = [
        (1, "Arun", "Chennai"),
        (2, "Priya", "Madurai"),
        (3, "Rahul", "Coimbatore"),
        (4, "Divya", "Chennai"),
        (5, "Karthik", "Trichy"),
        (6, "Sneha", "Madurai"),
        (7, "Vijay", "Chennai"),
        (8, "Anitha", "Salem"),
    ]

    cursor.executemany("""
        INSERT OR IGNORE INTO customers
        (customer_id, customer_name, city)
        VALUES (?, ?, ?)
    """, customers)

    # Insert products
    products = [
        (1, "Laptop", "Electronics", 65000),
        (2, "Mobile Phone", "Electronics", 30000),
        (3, "Headphones", "Accessories", 3000),
        (4, "Keyboard", "Accessories", 2000),
        (5, "Monitor", "Electronics", 15000),
        (6, "Mouse", "Accessories", 1000),
    ]

    cursor.executemany("""
        INSERT OR IGNORE INTO products
        (product_id, product_name, category, price)
        VALUES (?, ?, ?, ?)
    """, products)

    # Insert orders
    orders = [
        (1, 1, 1, 1, "2026-01-10"),
        (2, 1, 3, 2, "2026-01-15"),
        (3, 2, 2, 1, "2026-01-20"),
        (4, 2, 5, 2, "2026-02-05"),
        (5, 3, 1, 2, "2026-02-10"),
        (6, 3, 6, 3, "2026-02-15"),
        (7, 4, 2, 2, "2026-03-01"),
        (8, 4, 3, 1, "2026-03-05"),
        (9, 5, 5, 1, "2026-03-10"),
        (10, 5, 4, 2, "2026-03-15"),
        (11, 6, 1, 1, "2026-04-01"),
        (12, 6, 6, 5, "2026-04-05"),
        (13, 7, 2, 3, "2026-04-10"),
        (14, 7, 5, 1, "2026-04-15"),
        (15, 8, 1, 1, "2026-05-01"),
        (16, 8, 3, 2, "2026-05-05"),
    ]

    cursor.executemany("""
        INSERT OR IGNORE INTO orders
        (order_id, customer_id, product_id, quantity, order_date)
        VALUES (?, ?, ?, ?, ?)
    """, orders)

    connection.commit()
    connection.close()

    print("Database created successfully!")


if __name__ == "__main__":
    create_database()