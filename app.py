from flask import Flask
from routes.home import home_bp
from routes.auth import auth_bp
from routes.customers import customers_bp
from routes.products import products_bp
from routes.invoices import invoice_bp

app = Flask(__name__)
app.secret_key = "super_secret_key"


# ================= REGISTER BLUEPRINTS =================
app.register_blueprint(home_bp)
app.register_blueprint(auth_bp)
app.register_blueprint(customers_bp)
app.register_blueprint(products_bp)
app.register_blueprint(invoice_bp)


# ================= PREVENT BACK BUTTON CACHE =================
@app.after_request
def add_header(response):
    response.headers["Cache-Control"] = "no-cache, no-store, must-revalidate"
    response.headers["Pragma"] = "no-cache"
    response.headers["Expires"] = "0"
    return response


# ================= RUN APP =================
if __name__ == '__main__':
    app.run(debug=True)
