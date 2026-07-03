from flask import Flask, render_template, session, request, flash, redirect
from flask_session import Session
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import check_password_hash, generate_password_hash
from helpers import login_required, Base
import os

app = Flask(__name__)

# SOURCE: https://cs50.harvard.edu/x/psets/9/finance/
app.config["SESSION_PERMANENT"] = False
app.config["SESSION_TYPE"] = "filesystem"
Session(app)

@app.after_request
def after_request(response):
    response.headers["Cache-Control"] = "no-cache, no-store, must-revalidate"
    response.headers["Expires"] = 0
    response.headers["Pragma"] = "no-cache"
    return response
# END


app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///soft_17.sqlite3"
db = SQLAlchemy(app, model_class=Base)


@app.route("/", methods=["GET", "POST"])
@login_required
def index():
    return render_template("index.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    session.clear()

    if request.method == "POST":
        if not request.form.get("username"):
            flash("Missing username", "danger")
            return render_template("login.html")
        elif not request.form.get("password"):
            flash("Missing password", "danger")
            return render_template("login.html")
        flash("Success", "success")
    return render_template("login.html")


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        if not request.form.get("username"):
            flash("Missing username", "danger")
            return render_template("register.html")
        elif not request.form.get("password"):
            flash("Missing password", "danger")
            return render_template("register.html")
        elif not request.form.get("confirm-password") == request.form.get("password"):
            flash("Missing confirmation", "danger")
            return render_template("register.html")
        flash("Success", "success")
    return render_template("register.html")
