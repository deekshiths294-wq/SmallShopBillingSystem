from flask import Blueprint, render_template, request, redirect, url_for, session
import sqlite3

auth_bp = Blueprint('auth', __name__)


# ================= DATABASE CONNECTION =================
def get_db_connection():
    conn = sqlite3.connect('database.db')
    conn.row_factory = sqlite3.Row
    return conn


# ================= DEFAULT ROUTE =================
@auth_bp.route('/')
def index():
    if 'user_id' in session:
        return redirect(url_for('home.home'))
    return render_template("index.html")


# ================= REGISTER =================
@auth_bp.route('/register', methods=['GET', 'POST'])
def register():

    if request.method == 'POST':
        name = request.form['name'].strip()
        email = request.form['email'].strip()
        shop_name = request.form['shop_name'].strip()
        password = request.form['password']
        confirm_password = request.form['confirm_password']
        address = request.form['address'].strip()

        if not name or not email or not shop_name or not password or not confirm_password:
            return render_template("register.html", error="All fields are required!")

        if password != confirm_password:
            return render_template("register.html", error="Passwords do not match!")

        conn = get_db_connection()
        cursor = conn.cursor()

        # Create users table if not exists
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                email TEXT UNIQUE NOT NULL,
                shop_name TEXT NOT NULL,
                password TEXT NOT NULL,
                address TEXT
            )
        ''')

        # Check if email already exists
        cursor.execute("SELECT id FROM users WHERE email=?", (email,))
        if cursor.fetchone():
            conn.close()
            return render_template("register.html", error="Email already registered!")

        # Insert new user
        cursor.execute(
            "INSERT INTO users (name, email, shop_name, password, address) VALUES (?, ?, ?, ?, ?)",
            (name, email, shop_name, password, address)
        )

        conn.commit()
        conn.close()

        return render_template("register.html", success="Registration Successful! Please login.")

    return render_template("register.html")


# ================= LOGIN =================
@auth_bp.route('/login', methods=['GET', 'POST'])
def login():

    if 'user_id' in session:
        return redirect(url_for('home.home'))

    if request.method == 'POST':
        name = request.form['name'].strip()
        email = request.form['email'].strip()
        password = request.form['password']

        if not name or not email or not password:
            return render_template("login.html", error="All fields are required!")

        conn = get_db_connection()
        cursor = conn.cursor()

        # 🔥 CHECK NAME + EMAIL + PASSWORD
        cursor.execute(
            "SELECT id, name, shop_name FROM users WHERE name=? AND email=? AND password=?",
            (name, email, password)
        )

        user = cursor.fetchone()
        conn.close()

        if user:
            session['user_id'] = user['id']
            session['name'] = user['name']
            session['shop_name'] = user['shop_name']
            return redirect(url_for('home.home'))

        return render_template("login.html", error="Invalid Name, Email or Password!")

    return render_template("login.html")


# ================= LOGOUT =================
@auth_bp.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('auth.index'))
