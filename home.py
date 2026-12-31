from flask import Blueprint, render_template, session, redirect, url_for

# Blueprint with URL prefix
home_bp = Blueprint('home', __name__, url_prefix='/dashboard')


@home_bp.route('/')
def home():
    # 🔒 Check if user is logged in
    if 'user_id' not in session:
        return redirect(url_for('auth.login'))

    # Get name from session
    name = session.get('name')

    # Load dashboard
    return render_template("dashboard.html", name=name)
