from flask import Blueprint, render_template, request, redirect, url_for, session, flash
import sqlite3
import re

customers_bp = Blueprint('customers', __name__, url_prefix='/customers')


# ===================== DATABASE CONNECTION =====================
def get_db_connection():
    conn = sqlite3.connect('database.db')
    conn.row_factory = sqlite3.Row
    return conn


# ===================== CREATE TABLE (RUN ONCE) =====================
def create_table():
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS customers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            phone TEXT NOT NULL,
            address TEXT NOT NULL,
            user_id INTEGER NOT NULL,
            UNIQUE(phone, user_id)
        )
    ''')

    conn.commit()
    conn.close()


# ===================== VIEW CUSTOMERS =====================
@customers_bp.route('/')
def customers():

    if 'user_id' not in session:
        return redirect(url_for('auth.login'))

    create_table()

    conn = get_db_connection()
    cursor = conn.cursor()

    search = request.args.get('search')
    match_count = None

    if search:
        cursor.execute("""
            SELECT * FROM customers
            WHERE user_id=? AND (name LIKE ? OR phone LIKE ?)
        """, (
            session['user_id'],
            f"%{search}%",
            f"%{search}%"
        ))

        data = cursor.fetchall()
        match_count = len(data)

    else:
        cursor.execute(
            "SELECT * FROM customers WHERE user_id=? ORDER BY id DESC",
            (session['user_id'],)
        )
        data = cursor.fetchall()

    conn.close()

    return render_template(
        "customers.html",
        customers=data,
        match_count=match_count,
        search=search
    )


# ===================== VALIDATION =====================
def validate_customer(name, phone, address):

    if not name or not re.fullmatch(r"[A-Za-z ]+", name):
        return "Name should contain only alphabets."

    if not address:
        return "Address cannot be empty."

    if not re.fullmatch(r"\d{10}", phone):
        return "Phone number must be exactly 10 digits."

    return None


# ===================== ADD CUSTOMER =====================
@customers_bp.route('/add', methods=['GET', 'POST'])
def add_customer():

    if 'user_id' not in session:
        return redirect(url_for('auth.login'))

    if request.method == 'POST':

        name = request.form.get('name', '').strip()
        phone = request.form.get('phone', '').strip()
        address = request.form.get('address', '').strip()

        error = validate_customer(name, phone, address)

        if error:
            flash(error, "error")
            return render_template("add_customer.html")

        conn = get_db_connection()
        cursor = conn.cursor()

        try:
            cursor.execute(
                "INSERT INTO customers (name, phone, address, user_id) VALUES (?, ?, ?, ?)",
                (name, phone, address, session['user_id'])
            )
            conn.commit()

        except sqlite3.IntegrityError:
            conn.rollback()
            flash("Mobile number already exists for your shop!", "error")
            conn.close()
            return render_template("add_customer.html")

        conn.close()
        flash("Customer added successfully!", "success")
        return redirect(url_for('customers.customers'))

    return render_template("add_customer.html")


# ===================== EDIT CUSTOMER =====================
@customers_bp.route('/edit/<int:id>', methods=['GET', 'POST'])
def edit_customer(id):

    if 'user_id' not in session:
        return redirect(url_for('auth.login'))

    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute(
        "SELECT * FROM customers WHERE id=? AND user_id=?",
        (id, session['user_id'])
    )
    customer = cursor.fetchone()

    if not customer:
        conn.close()
        flash("Customer not found!", "error")
        return redirect(url_for('customers.customers'))

    if request.method == 'POST':

        name = request.form.get('name', '').strip()
        phone = request.form.get('phone', '').strip()
        address = request.form.get('address', '').strip()

        error = validate_customer(name, phone, address)

        if error:
            flash(error, "error")
            conn.close()
            return render_template("edit_customer.html", customer=customer)

        try:
            cursor.execute("""
                UPDATE customers
                SET name=?, phone=?, address=?
                WHERE id=? AND user_id=?
            """, (name, phone, address, id, session['user_id']))

            conn.commit()

        except sqlite3.IntegrityError:
            conn.rollback()
            flash("Mobile number already exists for your shop!", "error")
            conn.close()
            return render_template("edit_customer.html", customer=customer)

        conn.close()
        flash("Customer updated successfully!", "success")
        return redirect(url_for('customers.customers'))

    conn.close()
    return render_template("edit_customer.html", customer=customer)


# ===================== DELETE CUSTOMER =====================
@customers_bp.route('/delete/<int:id>')
def delete_customer(id):

    if 'user_id' not in session:
        return redirect(url_for('auth.login'))

    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute(
        "DELETE FROM customers WHERE id=? AND user_id=?",
        (id, session['user_id'])
    )

    conn.commit()
    conn.close()

    flash("Customer deleted successfully!", "success")
    return redirect(url_for('customers.customers'))
