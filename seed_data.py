import sqlite3
import random
from datetime import date, timedelta

conn = sqlite3.connect('greenleaf.db')
conn.row_factory = sqlite3.Row

products = conn.execute("SELECT * FROM products").fetchall()

if not products:
    print("No products found. Please import products first.")
else:
    for i in range(500):
        product = random.choice(products)
        quantity = random.randint(1, 5)
        total_amount = product['price'] * quantity
        sale_date = date.today() - timedelta(days=random.randint(0, 60))

        conn.execute(
            "INSERT INTO sales (total_amount, sale_date) VALUES (?, ?)",
            (total_amount, sale_date.isoformat())
        )
        sale_id = conn.execute("SELECT last_insert_rowid()").fetchone()[0]

        conn.execute(
            "INSERT INTO sale_items (sale_id, product_id, quantity, price) VALUES (?, ?, ?, ?)",
            (sale_id, product['product_id'], quantity, product['price'])
        )

    conn.commit()
    print("500 sales records added successfully.")

conn.close()