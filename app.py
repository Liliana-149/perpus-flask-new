
from flask import Flask, render_template

from config import Config
from db import init_app

from routes.buku import buku_bp
from routes.peminjaman import peminjaman_bp


app = Flask(__name__)

app.config.from_object(Config)

# Menghubungkan database
init_app(app)

# Mendaftarkan Blueprint
app.register_blueprint(buku_bp)
app.register_blueprint(peminjaman_bp)


@app.route("/")
def index():
    return render_template("index.html")


if __name__ == "__main__":
    app.run(debug=True)