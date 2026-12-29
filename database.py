import sqlite3

conn = sqlite3.connect('greenleaf.db')
cur = conn.cursor()

cur.execute('''CREATE TABLE IF NOT EXISTS users
(id INTEGER PRIMARY KEY, username TEXT, password TEXT, role TEXT)''')

cur.execute('''CREATE TABLE IF NOT EXISTS products
(product_id INTEGER PRIMARY KEY, name TEXT, category TEXT,
unit TEXT, price REAL, stock_qty INTEGER, reorder_level INTEGER, expiry_date TEXT)''')

cur.execute('''CREATE TABLE IF NOT EXISTS suppliers
(supplier_id INTEGER PRIMARY KEY, name TEXT, phone TEXT, email TEXT)''')

cur.execute('''CREATE TABLE IF NOT EXISTS sales
(sale_id INTEGER PRIMARY KEY, sale_date TEXT, sale_time TEXT, total_amount REAL)''')

cur.execute('''CREATE TABLE IF NOT EXISTS sale_items
(item_id INTEGER PRIMARY KEY, sale_id INTEGER, product_id INTEGER, quantity INTEGER, price REAL)''')

cur.execute("INSERT OR IGNORE INTO users VALUES (1, 'admin', 'admin123', 'admin')")
cur.execute("INSERT OR IGNORE INTO users VALUES (2, 'cashier', 'cash123', 'cashier')")

conn.commit()
print("Database Ready!")
conn.close()