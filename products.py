from flask import Blueprint, render_template, request, redirect, url_for, session, flash
import sqlite3
import re

products_bp = Blueprint('products', __name__, url_prefix='/products')


# ================= DATABASE CONNECTION =================
def get_db_connection():
    conn = sqlite3.connect('database.db')
    conn.row_factory = sqlite3.Row
    return conn


# ================= VALIDATION =================
def validate_product(name, price, quantity):

    if not re.fullmatch(r"[A-Za-z0-9 ]+", name):
        return "Product name should contain only letters and numbers."

    if not re.fullmatch(r"\d+(\.\d{1,2})?", price):
        return "Price must be valid (example: 10 or 10.50)."

    if not quantity.isdigit():
        return "Quantity must be a number."

    return None


# ================= VIEW + SEARCH PRODUCTS =================
@products_bp.route('/')
def products():

    if 'user_id' not in session:
        return redirect(url_for('auth.login'))

    conn = get_db_connection()
    cursor = conn.cursor()

    # Create table with user_id
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS products (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            price REAL NOT NULL,
            quantity INTEGER NOT NULL,
            user_id INTEGER NOT NULL,
            UNIQUE(name, user_id)
        )
    ''')

    search = request.args.get('search', '').strip()
    match_count = 0

    if search:
        cursor.execute(
            """
            SELECT * FROM products
            WHERE user_id=? AND LOWER(name) LIKE LOWER(?)
            """,
            (session['user_id'], '%' + search + '%')
        )
        data = cursor.fetchall()
        match_count = len(data)

    else:
        cursor.execute(
            "SELECT * FROM products WHERE user_id=?",
            (session['user_id'],)
        )
        data = cursor.fetchall()

    conn.close()

    return render_template(
        "products.html",
        products=data,
        search=search,
        match_count=match_count
    )


# ================= ADD PRODUCT =================
@products_bp.route('/add', methods=['GET', 'POST'])
def add_product():

    if 'user_id' not in session:
        return redirect(url_for('auth.login'))

    if request.method == 'POST':
        name = request.form['name'].strip()
        price = request.form['price'].strip()
        quantity = request.form['quantity'].strip()

        error = validate_product(name, price, quantity)

        if error:
            flash(error, "error")
            return render_template("add_product.html")

        try:
            price = float(price)
            quantity = int(quantity)
        except ValueError:
            flash("Invalid price or quantity!", "error")
            return render_template("add_product.html")

        conn = get_db_connection()
        cursor = conn.cursor()

        try:
            cursor.execute(
                "INSERT INTO products (name, price, quantity, user_id) VALUES (?, ?, ?, ?)",
                (name, price, quantity, session['user_id'])
            )
            conn.commit()

        except sqlite3.IntegrityError:
            conn.close()
            flash("Product name already exists in your shop!", "error")
            return render_template("add_product.html")

        conn.close()
        flash("Product added successfully!", "success")
        return redirect(url_for('products.products'))

    return render_template("add_product.html")


# ================= EDIT PRODUCT =================
@products_bp.route('/edit/<int:id>', methods=['GET', 'POST'])
def edit_product(id):

    if 'user_id' not in session:
        return redirect(url_for('auth.login'))

    conn = get_db_connection()
    cursor = conn.cursor()

    if request.method == 'POST':
        name = request.form['name'].strip()
        price = request.form['price'].strip()
        quantity = request.form['quantity'].strip()

        error = validate_product(name, price, quantity)

        if error:
            flash(error, "error")
            cursor.execute(
                "SELECT * FROM products WHERE id=? AND user_id=?",
                (id, session['user_id'])
            )
            product = cursor.fetchone()
            conn.close()
            return render_template("edit_product.html", product=product)

        try:
            price = float(price)
            quantity = int(quantity)
        except ValueError:
            flash("Invalid price or quantity!", "error")
            return redirect(url_for('products.edit_product', id=id))

        try:
            cursor.execute("""
                UPDATE products
                SET name=?, price=?, quantity=?
                WHERE id=? AND user_id=?
            """, (name, price, quantity, id, session['user_id']))
            conn.commit()

        except sqlite3.IntegrityError:
            conn.close()
            flash("Product name already exists in your shop!", "error")
            return redirect(url_for('products.edit_product', id=id))

        conn.close()
        flash("Product updated successfully!", "success")
        return redirect(url_for('products.products'))

    cursor.execute(
        "SELECT * FROM products WHERE id=? AND user_id=?",
        (id, session['user_id'])
    )
    product = cursor.fetchone()
    conn.close()

    return render_template("edit_product.html", product=product)


# ================= DELETE PRODUCT =================
@products_bp.route('/delete/<int:id>')
def delete_product(id):

    if 'user_id' not in session:
        return redirect(url_for('auth.login'))

    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute(
        "DELETE FROM products WHERE id=? AND user_id=?",
        (id, session['user_id'])
    )

    conn.commit()
    conn.close()

    flash("Product deleted successfully!", "success")
    return redirect(url_for('products.products'))
