# GreenLeaf - Grocery Inventory & Billing System

A Flask web application for managing grocery products, suppliers, billing and sales reports.

## Features
- Admin and Cashier login with role-based access
- Product management: Add, Edit, Delete, Search
- Supplier management: Add, Edit, Delete
- CSV Import and Export for suppliers
- Billing with discount and automatic stock update
- Low-stock and near-expiry alerts
- Reports: Daily sales, Monthly sales, Top 10 products, Sales chart
- KPIs: Total Sales, Total Bills, Average Bill Value

## Tech Stack
- Python, Flask
- SQLite
- HTML, CSS, Chart.js

## How to Run
1. Install Flask: `pip install flask`
2. Create database: `python database.py`
3. Add sample data: `python seed_data.py`
4. Run the app: `python app.py`
5. Open in browser: `http://127.0.0.1:5000`