from flask import Flask, render_template, session, request, flash, redirect
from flask_session import Session
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy.orm import DeclarativeBase
from werkzeug.security import check_password_hash, generate_password_hash
from helpers import login_required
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


class Base(DeclarativeBase):
    pass


app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///soft_17.sqlite3"
db = SQLAlchemy(app, model_class=Base)


with app.app_context():
    db.reflect()


class User(db.Model):
    __table__ = db.metadata.tables["users"]


class Game(db.Model):
    __table__ = db.metadata.tables["games"]


class Save(db.Model):
    __table__ = db.metadata.tables["save"]


@app.route("/")
@login_required
def index():
    return redirect("/play")


@app.route("/play", methods=["GET", "POST"])
@login_required
def play():
    return render_template("play.html")


@app.route("/leaderboard", methods=["GET", "POST"])
@login_required
def leaderboard():
    return render_template("leaderboard.html")


@app.route("/profile", methods=["GET", "POST"])
def profile():
    return render_template("profile.html")


@app.route("/account", methods=["GET", "POST"])
@login_required
def account():
    return render_template("account.html")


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

        username = request.form.get("username")

        db_user = db.session.scalar(db.select(User).where(User.username == username))

        if db_user and check_password_hash(db_user.password_hash, request.form.get("password")):
            session["user_id"] = db_user.id
            return redirect("/play")
        else:
            flash("Invalid username/and or password", "danger")
            return render_template("login.html")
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
            flash("Passwords don't match", "danger")
            return render_template("register.html")
        
        username = request.form.get("username")
        hash = generate_password_hash(request.form.get("password"))
        user = User(username=username, password_hash=hash)

        try:
            db.session.add(user)
            db.session.commit()
        except Exception as e:
            db.session.rollback()
            flash("Already existing username!", "danger")
            return render_template("register.html")

        flash("Successfully registered!", "success")
        return render_template("login.html")
    return render_template("register.html")

@app.route("/logout", methods=["GET", "POST"])
def logout():
    session.clear()
    return redirect("/")