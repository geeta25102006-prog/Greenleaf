from flask import Flask, render_template, request, redirect, session, Response
import sqlite3
import csv
import io

app = Flask(__name__)
app.secret_key = 'greenleaf123'

def get_db():
    conn = sqlite3.connect('greenleaf.db')
    conn.row_factory = sqlite3.Row
    return conn
@app.before_request
def restrict_cashier():
    if session.get('role') == 'cashier' and request.endpoint not in ['login', 'billing', 'logout', 'static']:
        return redirect('/billing')

@app.route('/', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        conn = get_db()
        user = conn.execute("SELECT * FROM users WHERE username=? AND password=?", (username, password)).fetchone()
        conn.close()
        if user:
            session['user'] = username
            session['role'] = user['role']
            return redirect('/dashboard')
    return render_template('login.html')
@app.route('/logout')
def logout():
    session.clear()
    return redirect('/')

@app.route('/dashboard')
def dashboard():
    if 'user' not in session:
        return redirect('/')
    conn = get_db()
    search = request.args.get('search', '')
    if search:
        products = conn.execute("SELECT * FROM products WHERE name LIKE ?", ('%' + search + '%',)).fetchall()
    else:
        products = conn.execute("SELECT * FROM products").fetchall()
    low_stock = conn.execute("SELECT * FROM products WHERE stock_qty <= 10").fetchall()
    expiry = conn.execute("SELECT * FROM products WHERE expiry_date <= date('now', '+15 days') AND expiry_date >= date('now')").fetchall()
    total = conn.execute("SELECT SUM(total_amount) FROM sales WHERE sale_date = date('now')").fetchone()[0]
    conn.close()
    return render_template('dashboard.html', products=products, low_stock=low_stock, expiry=expiry, total_sale=total or 0)

@app.route('/add_product', methods=['GET', 'POST'])
def add_product():
    if 'user' not in session:
        return redirect('/')
    if request.method == 'POST':
        name = request.form['name']
        category = request.form['category']
        unit = request.form['unit']
        price = request.form['price']
        stock_qty = request.form['stock_qty']
        expiry_date = request.form['expiry_date'] or None
        conn = get_db()
        conn.execute("INSERT INTO products (name, category, unit, price, stock_qty, expiry_date) VALUES (?, ?, ?, ?, ?, ?)", (name, category, unit, price, stock_qty, expiry_date))
        conn.commit()
        conn.close()
        return redirect('/dashboard')
    return render_template('add_product.html')

@app.route('/import_csv', methods=['GET', 'POST'])
def import_csv():
    if 'user' not in session:
        return redirect('/')
    if request.method == 'POST':
        file = request.files['file']
        if file and file.filename.endswith('.csv'):
            stream = io.StringIO(file.stream.read().decode('utf-8'))
            reader = csv.DictReader(stream)
            conn = get_db()
            for row in reader:
                conn.execute(
                    "INSERT INTO products (name, category, unit, price, stock_qty, expiry_date) VALUES (?, ?, ?, ?, ?, ?)",
                    (row['name'], row['category'], row['unit'], row['price'], row['stock_qty'], row['expiry_date'] or None)
                )
            conn.commit()
            conn.close()
            return redirect('/dashboard')
        return "Fakt CSV file upload kar! <a href='/import_csv'>Parat ja</a>"
    return '''
    <h2>Import Products from CSV</h2>
    <form method="POST" enctype="multipart/form-data">
        <input type="file" name="file" accept=".csv" required>
        <button type="submit">Upload</button>
    </form>
    <br><a href="/dashboard">Go to Dashboard</a>
    '''

@app.route('/export_csv')
def export_csv():
    if 'user' not in session:
        return redirect('/')
    conn = get_db()
    products = conn.execute("SELECT * FROM products").fetchall()
    conn.close()
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(['product_id', 'name', 'category', 'unit', 'price', 'stock_qty', 'expiry_date'])
    for p in products:
        writer.writerow([p['product_id'], p['name'], p['category'], p['unit'], p['price'], p['stock_qty'], p['expiry_date']])
    return Response(output.getvalue(), mimetype='text/csv', headers={'Content-Disposition': 'attachment; filename=products_report.csv'})

@app.route('/billing', methods=['GET', 'POST'])
def billing():
    if 'user' not in session:
        return redirect('/')
    conn = get_db()
    if request.method == 'POST':
        product_ids = request.form.getlist('product_id')
        quantities = request.form.getlist('quantity')
        discount = float(request.form.get('discount') or 0)
        if discount < 0 or discount > 100:
            conn.close()
            return "Error: Discount must be between 0 and 100. <a href='/billing'>Go Back</a>"
        items = {}
        for pid, qty in zip(product_ids, quantities):
            qty = int(qty)
            if qty <= 0:
                conn.close()
                return "Error: Quantity must be greater than 0. <a href='/billing'>Go Back</a>"
            items[int(pid)] = items.get(int(pid), 0) + qty
        bill_items = []
        subtotal = 0
        for pid, qty in items.items():
            product = conn.execute("SELECT * FROM products WHERE product_id=?", (pid,)).fetchone()
            if qty > product['stock_qty']:
                conn.close()
                return f"Error: Not enough stock for {product['name']}. <a href='/billing'>Go Back</a>"
            amount = product['price'] * qty
            subtotal += amount
            bill_items.append((product, qty, amount))
        discount_amount = subtotal * discount / 100
        total = subtotal - discount_amount
        conn.execute("INSERT INTO sales (total_amount, sale_date) VALUES (?, date('now'))", (total,))
        sale_id = conn.execute("SELECT last_insert_rowid()").fetchone()[0]
        bill_html = f"<link rel='stylesheet' href='/static/style.css'><h2>Bill No: {sale_id}</h2>"
        for product, qty, amount in bill_items:
            conn.execute("INSERT INTO sale_items (sale_id, product_id, quantity, price) VALUES (?, ?, ?, ?)", (sale_id, product['product_id'], qty, product['price']))
            conn.execute("UPDATE products SET stock_qty = stock_qty - ? WHERE product_id=?", (qty, product['product_id']))
            bill_html += f"<p>{product['name']} - {qty} x Rs.{product['price']} = Rs.{amount}</p>"
        conn.commit()
        conn.close()
        bill_html += f"<p>Subtotal: Rs. {subtotal}</p>"
        bill_html += f"<p>Discount ({discount}%): Rs. {discount_amount}</p>"
        bill_html += f"<h3>Total: Rs. {total}</h3>"
        bill_html += "<button onclick='window.print()'>Print Bill</button><br><br>"
        bill_html += "<a href='/dashboard'>Back to Dashboard</a>"
        return bill_html
    products = conn.execute("SELECT * FROM products").fetchall()
    conn.close()
    return render_template('billing.html', products=products)

@app.route('/delete/<int:id>')
def delete_product(id):
    if 'user' not in session:
        return redirect('/')
    conn = get_db()
    conn.execute("DELETE FROM products WHERE product_id=?", (id,))
    conn.commit()
    conn.close()
    return redirect('/dashboard')

@app.route('/edit/<int:id>', methods=['GET', 'POST'])
def edit_product(id):
    if 'user' not in session:
        return redirect('/')
    conn = get_db()
    if request.method == 'POST':
        conn.execute("UPDATE products SET name=?, price=?, stock_qty=? WHERE product_id=?", (request.form['name'], request.form['price'], request.form['stock_qty'], id))
        conn.commit()
        conn.close()
        return redirect('/dashboard')
    product = conn.execute("SELECT * FROM products WHERE product_id=?", (id,)).fetchone()
    conn.close()
    return render_template('edit_product.html', p=product)

@app.route('/reports')
def reports():
    if 'user' not in session:
        return redirect('/')
    conn = get_db()
    total_sales = conn.execute("SELECT SUM(total_amount) as total FROM sales").fetchone()['total'] or 0
    total_orders = conn.execute("SELECT COUNT(*) as count FROM sales").fetchone()['count']
    average_bill = round(total_sales / total_orders, 2) if total_orders else 0
    top_products = conn.execute("""
        SELECT p.name, SUM(si.quantity) as total_qty
        FROM sale_items si
        JOIN products p ON si.product_id = p.product_id
        GROUP BY p.name
        ORDER BY total_qty DESC
        LIMIT 10
    """).fetchall()
    category_sales = conn.execute("""
        SELECT p.category, SUM(si.quantity * si.price) as total
        FROM sale_items si
        JOIN products p ON si.product_id = p.product_id
        GROUP BY p.category
        ORDER BY total DESC
    """).fetchall()
    daily_sales = conn.execute("""
        SELECT sale_date, COUNT(*) as bills, SUM(total_amount) as total
        FROM sales
        GROUP BY sale_date
        ORDER BY sale_date DESC
        LIMIT 7
    """).fetchall()
    monthly_sales = conn.execute("""
        SELECT strftime('%Y-%m', sale_date) as month, COUNT(*) as bills, SUM(total_amount) as total
        FROM sales
        GROUP BY month
        ORDER BY month DESC
    """).fetchall()
    slow_products = conn.execute("""
        SELECT p.name, COALESCE(SUM(si.quantity), 0) as total_qty
        FROM products p
        LEFT JOIN sale_items si ON p.product_id = si.product_id
        LEFT JOIN sales s ON si.sale_id = s.sale_id AND s.sale_date >= date('now', '-30 days')
        GROUP BY p.name
        ORDER BY total_qty ASC
        LIMIT 10
    """).fetchall()
    conn.close()
    return render_template('reports.html', total_sales=total_sales, total_orders=total_orders, average_bill=average_bill, top_products=top_products, category_sales=category_sales, daily_sales=daily_sales, monthly_sales=monthly_sales, slow_products=slow_products)


@app.route('/suppliers', methods=['GET', 'POST'])
def suppliers():
    if 'user' not in session or session.get('role') != 'admin':
        return redirect('/')
    conn = get_db()
    if request.method == 'POST':
        name = request.form['name']
        phone = request.form['phone']
        address = request.form['address']
        conn.execute("INSERT INTO suppliers (name, phone, address) VALUES (?, ?, ?)", (name, phone, address))
        conn.commit()
        conn.close()
        return redirect('/suppliers')
    suppliers_list = conn.execute("SELECT * FROM suppliers").fetchall()
    conn.close()
    return render_template('suppliers.html', suppliers=suppliers_list)

@app.route('/import_suppliers', methods=['POST'])
def import_suppliers():
    if 'user' not in session or session.get('role') != 'admin':
        return redirect('/')
    file = request.files.get('file')
    if not file or file.filename == '':
        return redirect('/suppliers')
    text = file.stream.read().decode('utf-8-sig', errors='ignore')
    reader = csv.DictReader(io.StringIO(text))
    conn = get_db()
    for row in reader:
        name = (row.get('name') or '').strip()
        phone = (row.get('phone') or '').strip()
        address = (row.get('address') or '').strip()
        if name:
            conn.execute("INSERT INTO suppliers (name, phone, address) VALUES (?, ?, ?)", (name, phone, address))
    conn.commit()
    conn.close()
    return redirect('/suppliers')

@app.route('/delete_supplier/<int:id>')
def delete_supplier(id):
    if 'user' not in session or session.get('role') != 'admin':
        return redirect('/')
    conn = get_db()
    conn.execute("DELETE FROM suppliers WHERE supplier_id=?", (id,))
    conn.commit()
    conn.close()
    return redirect('/suppliers')
@app.route('/export_suppliers')
def export_suppliers():
    if 'user' not in session or session.get('role') != 'admin':
        return redirect('/')
    conn = get_db()
    suppliers = conn.execute("SELECT * FROM suppliers").fetchall()
    conn.close()
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(['ID', 'Name', 'Phone', 'Address'])
    for s in suppliers:
        writer.writerow([s['supplier_id'], s['name'], s['phone'], s['address']])
    return Response(output.getvalue(), mimetype='text/csv',
                    headers={'Content-Disposition': 'attachment; filename=suppliers.csv'})

@app.route('/edit_supplier/<int:id>', methods=['GET', 'POST'])
def edit_supplier(id):
    if 'user' not in session or session.get('role') != 'admin':
        return redirect('/')
    conn = get_db()
    if request.method == 'POST':
        conn.execute("UPDATE suppliers SET name=?, phone=?, address=? WHERE supplier_id=?",
                     (request.form['name'], request.form['phone'], request.form['address'], id))
        conn.commit()
        conn.close()
        return redirect('/suppliers')
    supplier = conn.execute("SELECT * FROM suppliers WHERE supplier_id=?", (id,)).fetchone()
    conn.close()
    return render_template('edit_supplier.html', s=supplier)

if __name__ == '__main__':
    app.run(debug=True)