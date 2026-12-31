from flask import Blueprint, render_template, session, redirect, url_for, request, flash
import sqlite3
from datetime import datetime

invoice_bp = Blueprint('invoice', __name__, url_prefix='/invoices')


# ================= DATABASE CONNECTION =================
def get_db_connection():
    conn = sqlite3.connect('database.db')
    conn.row_factory = sqlite3.Row
    return conn


# ================= CREATE TABLES =================
def create_tables():
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS invoices (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            customer_name TEXT,
            total REAL DEFAULT 0,
            discount REAL DEFAULT 0,
            gst REAL DEFAULT 0,
            grand_total REAL DEFAULT 0,
            date TEXT,
            user_id INTEGER
        )
    ''')

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS invoice_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            invoice_id INTEGER,
            product_id INTEGER,
            product_name TEXT,
            quantity INTEGER,
            price REAL
        )
    ''')

    conn.commit()
    conn.close()


# ================= VIEW INVOICES =================
@invoice_bp.route('/')
def invoices():
    if 'user_id' not in session:
        return redirect(url_for('auth.login'))

    create_tables()

    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute(
        "SELECT * FROM invoices WHERE user_id=? ORDER BY id DESC",
        (session['user_id'],)
    )

    data = cursor.fetchall()
    conn.close()

    return render_template("invoices.html", invoices=data)


# ================= CREATE INVOICE =================
@invoice_bp.route('/create', methods=['GET', 'POST'])
def create_invoice():

    if 'user_id' not in session:
        return redirect(url_for('auth.login'))

    create_tables()

    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM customers WHERE user_id=?", (session['user_id'],))
    customers = cursor.fetchall()

    cursor.execute("SELECT * FROM products WHERE user_id=?", (session['user_id'],))
    products = cursor.fetchall()

    if request.method == 'POST':

        customer_id = request.form.get('customer_id')
        selected_products = request.form.getlist('product_ids')

        # Validate customer
        cursor.execute(
            "SELECT * FROM customers WHERE id=? AND user_id=?",
            (customer_id, session['user_id'])
        )
        customer = cursor.fetchone()

        if not customer:
            flash("Invalid customer selected!", "error")
            return render_template("create_invoice.html", customers=customers, products=products)

        if not selected_products:
            flash("Please select at least one product!", "error")
            return render_template("create_invoice.html", customers=customers, products=products)

        total = 0
        valid_items = []

        # Validate products
        for product_id in selected_products:

            quantity = int(request.form.get(f'quantity_{product_id}', 0))

            if quantity <= 0:
                continue

            cursor.execute(
                "SELECT * FROM products WHERE id=? AND user_id=?",
                (product_id, session['user_id'])
            )
            product = cursor.fetchone()

            if not product:
                continue

            if quantity > product['quantity']:
                conn.close()
                flash(f"Not enough stock for {product['name']}! Available: {product['quantity']}", "error")
                return render_template("create_invoice.html", customers=customers, products=products)

            valid_items.append({
                "product_id": product_id,
                "name": product['name'],
                "price": float(product['price']),
                "quantity": quantity
            })

            total += float(product['price']) * quantity

        if not valid_items:
            flash("Please select valid products!", "error")
            return render_template("create_invoice.html", customers=customers, products=products)

        # Create invoice
        date = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        cursor.execute(
            "INSERT INTO invoices (customer_name, date, user_id) VALUES (?, ?, ?)",
            (customer['name'], date, session['user_id'])
        )
        invoice_id = cursor.lastrowid

        # Safe stock update
        for item in valid_items:

            cursor.execute(
                "INSERT INTO invoice_items (invoice_id, product_id, product_name, quantity, price) VALUES (?, ?, ?, ?, ?)",
                (invoice_id, item['product_id'], item['name'], item['quantity'], item['price'])
            )

            cursor.execute(
                """UPDATE products 
                   SET quantity = quantity - ? 
                   WHERE id=? AND user_id=? AND quantity >= ?""",
                (item['quantity'], item['product_id'], session['user_id'], item['quantity'])
            )

            if cursor.rowcount == 0:
                conn.rollback()
                conn.close()
                flash("Stock changed. Please try again!", "error")
                return redirect(url_for('invoice.create_invoice'))

        # Calculate totals
        discount = total * 0.05 if total < 500 else total * 0.10
        taxable_amount = total - discount
        gst = round(taxable_amount * 0.18, 2)
        grand_total = round(taxable_amount + gst, 2)

        cursor.execute(
            "UPDATE invoices SET total=?, discount=?, gst=?, grand_total=? WHERE id=?",
            (round(total, 2), round(discount, 2), gst, grand_total, invoice_id)
        )

        conn.commit()
        conn.close()

        flash("Invoice created successfully!", "success")
        return redirect(url_for('invoice.invoice_details', id=invoice_id))

    conn.close()
    return render_template("create_invoice.html", customers=customers, products=products)


# ================= INVOICE DETAILS =================
@invoice_bp.route('/details/<int:id>')
def invoice_details(id):

    if 'user_id' not in session:
        return redirect(url_for('auth.login'))

    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute(
        "SELECT * FROM invoices WHERE id=? AND user_id=?",
        (id, session['user_id'])
    )
    invoice = cursor.fetchone()

    if not invoice:
        conn.close()
        flash("Invoice not found!", "error")
        return redirect(url_for('invoice.invoices'))

    cursor.execute("SELECT * FROM invoice_items WHERE invoice_id=?", (id,))
    items = cursor.fetchall()

    cursor.execute(
        "SELECT name, email, shop_name, address FROM users WHERE id=?",
        (session['user_id'],)
    )
    admin = cursor.fetchone()

    cursor.execute(
        "SELECT * FROM customers WHERE name=? AND user_id=?",
        (invoice['customer_name'], session['user_id'])
    )
    customer = cursor.fetchone()

    conn.close()

    return render_template(
        "invoice_details.html",
        invoice=invoice,
        items=items,
        admin=admin,
        customer=customer
    )


# ================= PRINT / DOWNLOAD HTML =================
@invoice_bp.route('/print/<int:id>')
def print_invoice(id):

    if 'user_id' not in session:
        return redirect(url_for('auth.login'))

    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute(
        "SELECT * FROM invoices WHERE id=? AND user_id=?",
        (id, session['user_id'])
    )
    invoice = cursor.fetchone()

    if not invoice:
        conn.close()
        flash("Invoice not found!", "error")
        return redirect(url_for('invoice.invoices'))

    cursor.execute("SELECT * FROM invoice_items WHERE invoice_id=?", (id,))
    items = cursor.fetchall()

    cursor.execute(
        "SELECT name, email, shop_name, address FROM users WHERE id=?",
        (session['user_id'],)
    )
    admin = cursor.fetchone()

    cursor.execute(
        "SELECT * FROM customers WHERE name=? AND user_id=?",
        (invoice['customer_name'], session['user_id'])
    )
    customer = cursor.fetchone()

    conn.close()

    return render_template(
        "invoice_pdf.html",
        invoice=invoice,
        items=items,
        admin=admin,
        customer=customer
    )


# ================= DELETE INVOICE =================
@invoice_bp.route('/delete/<int:id>')
def delete_invoice(id):

    if 'user_id' not in session:
        return redirect(url_for('auth.login'))

    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM invoice_items WHERE invoice_id=?", (id,))
    items = cursor.fetchall()

    for item in items:
        cursor.execute(
            "UPDATE products SET quantity = quantity + ? WHERE id=? AND user_id=?",
            (item['quantity'], item['product_id'], session['user_id'])
        )

    cursor.execute("DELETE FROM invoice_items WHERE invoice_id=?", (id,))
    cursor.execute(
        "DELETE FROM invoices WHERE id=? AND user_id=?",
        (id, session['user_id'])
    )

    conn.commit()
    conn.close()

    flash("Invoice deleted and stock restored!", "success")
    return redirect(url_for('invoice.invoices'))