from flask import Flask, render_template, session, request, flash, redirect, jsonify
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy.orm import DeclarativeBase
from sqlalchemy import func
from sqlalchemy.exc import IntegrityError
from werkzeug.security import check_password_hash, generate_password_hash
from helpers import login_required
from flask_sitemap import Sitemap
from datetime import timedelta
import json
import secrets
import re
import os

app = Flask(__name__)

app.config["SITEMAP_URL_SCHEME"] = "https"
ext = Sitemap(app=app)

secret_key = os.environ.get("SECRET_KEY")
if not secret_key: raise RuntimeError("SECRET_KEY environment variable must be set")
app.config["SECRET_KEY"] = secret_key

database_url = os.environ.get("DATABASE_URL")
if not database_url: raise RuntimeError("DATABASE_URL environment variable must be set")

app.config["SESSION_PERMANENT"] = False
app.config["PERMANENT_SESSION_LIFETIME"] = timedelta(days=365)
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
app.config["SESSION_COOKIE_SECURE"] = True
app.config["MAX_CONTENT_LENGTH"] = 1024 * 1024

def get_csrf_token():
    if "_csrf_token" not in session:
        session["_csrf_token"] = secrets.token_hex(32)
    return session["_csrf_token"]

app.jinja_env.globals["csrf_token"] = get_csrf_token

@app.before_request
def force_https():
    if app.debug:
        return None
    proto = request.headers.get("X-Forwarded-Proto", request.scheme)
    if proto != "https":
        return redirect(request.url.replace("http://", "https://", 1), code=301)

@app.before_request
def csrf_protect():
    if request.method in ("POST", "PUT", "PATCH", "DELETE"):
        session_token = session.get("_csrf_token")
        sent_token = request.headers.get("X-CSRF-Token") or request.form.get("csrf_token")
        if not session_token or not sent_token or not secrets.compare_digest(session_token, sent_token):
            if request.is_json:
                return jsonify(error="Invalid or missing CSRF token"), 403
            flash("Invalid or expired form token. Please try again.", "danger")
            return redirect("/")

@app.after_request
def after_request(response):
    response.headers["Cache-Control"] = "no-cache, no-store, must-revalidate"
    response.headers["Expires"] = 0
    response.headers["Pragma"] = "no-cache"
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Content-Security-Policy"] = "default-src 'self'; object-src 'none'; connect-src 'self' https://cdn.jsdelivr.net; script-src 'self' https://cdn.jsdelivr.net; style-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net; img-src 'self' data:; base-uri 'self'; form-action 'self'; frame-ancestors 'none';"
    response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
    return response


class Base(DeclarativeBase):
    pass

app.config["SQLALCHEMY_DATABASE_URI"] = database_url
app.config["SQLALCHEMY_ENGINE_OPTIONS"] = {"pool_pre_ping": True}
db = SQLAlchemy(app, model_class=Base)

with app.app_context():
    db.reflect()

class User(db.Model):
    __table__ = db.metadata.tables["users"]

class Game(db.Model):
    __table__ = db.metadata.tables["games"]

def generate_deck():
    cards = ["A", "2", "3", "4", "5", "6", "7", "8", "9", "10", "J", "Q", "K"] * 4
    secrets.SystemRandom().shuffle(cards)
    return cards

def compute_score(hand):
    score = 0
    aces = 0

    for card in hand:
        if card in ["J", "Q", "K"]:
            score += 10
        elif card == 'A':
            score += 11
            aces += 1
        else:
            score += int(card)
    
    while score > 21 and aces > 0:
        score -= 10
        aces -= 1
    return score

@app.route("/play", methods=["GET", "POST"])
@login_required
def play():
    save = db.session.scalar(db.select(Game).where(Game.user_id==session["user_id"], Game.outcome == "N"))
    if save is None:
        return redirect("/bet")
    
    if request.method == "GET":
        return render_template("play.html")

    payload = request.get_json(silent=True)
    if not isinstance(payload, dict): return jsonify(error="Invalid request payload"), 400
    action = payload.get("action")
    if action not in ("init", "hit", "stand"): return jsonify(error="Invalid action"), 400

    save = db.session.scalar(db.select(Game).where(Game.user_id == session["user_id"], Game.outcome == "N").with_for_update())
    if save is None: return jsonify(error="No active game"), 409

    deck = json.loads(save.deck)
    player_hand = json.loads(save.player_hand)
    dealer_hand = json.loads(save.dealer_hand)

    result = save.outcome
    status = "Hit or Stand?"
    
    if action == "hit":
        if not deck:
            return jsonify(error="No cards remaining in deck"), 400
        player_hand.append(deck.pop())
        if compute_score(player_hand) > 21:
            result = "Loss"
            status = "You busted! Dealer wins."
    elif action == "stand":
        while compute_score(dealer_hand) < 17:
            if not deck:
                break
            dealer_hand.append(deck.pop())

        player_score = compute_score(player_hand)
        dealer_score = compute_score(dealer_hand)

        if dealer_score > 21 or player_score > dealer_score:
            result = "Win"
            status = "You win!"
        elif player_score < dealer_score:
            result = "Loss"
            status = "Dealer wins."
        else:
            result = "Push"
            status = "Push (tie)."

    save.player_hand = json.dumps(player_hand)
    save.dealer_hand = json.dumps(dealer_hand)
    save.deck = json.dumps(deck)
    save.player_score = compute_score(player_hand)
    save.dealer_score = compute_score(dealer_hand)
    if result != "N":
        dealer_view = dealer_hand
        dealer_score = compute_score(dealer_hand)
        user = db.session.scalar(db.select(User).where(User.id == session["user_id"]).with_for_update())
        if user is None:
            return jsonify(error="User account not found"), 404
        bet_amount = save.bet if isinstance(save.bet, int) and save.bet > 0 else 0
        user.games_played += 1

        if result == "Win":
            if user.peak_balance < (user.balance + bet_amount * 2):
                user.peak_balance = (user.balance + bet_amount * 2)
            user.balance += bet_amount * 2
            user.winstreak += 1
            if user.winstreak > user.max_winstreak:
                user.max_winstreak = user.winstreak
            user.wins += 1
        elif result == "Push":
            user.balance += bet_amount
        elif result == "Loss":
            user.winstreak = 0
            user.losses += 1
        save.outcome = result
        session["balance"] = user.balance
    else:
        dealer_view = [dealer_hand[0], "?"]
        dealer_score = "?"

    db.session.commit()
    return jsonify(player_hand=player_hand, player_score=compute_score(player_hand), dealer_hand=dealer_view, dealer_score=dealer_score, status=status, result=result, balance=session.get("balance"))

@app.route("/bet", methods=["GET", "POST"])
@login_required
def bet():
    if request.method == "POST":
        amount_raw = request.form.get("amount")
        if not amount_raw:
            flash("Missing amount", "danger")
            return render_template("bet.html")
        if not (amount_raw.isascii() and amount_raw.isdigit()):
            flash("Amount must be a valid number", "danger")
            return render_template("bet.html")
        try:
            amount = int(amount_raw)
            if amount < 10:
                flash("Amount must be atleast $10", "danger")
                return render_template("bet.html")
            if amount > 1_000_000_000:
                flash("Amount exceeds maximum allowed bet", "danger")
                return render_template("bet.html")
        except ValueError:
            flash("Amount must be a valid number", "danger")
            return render_template("bet.html")

        user = db.session.scalar(db.select(User).where(User.id  == session["user_id"]).with_for_update())
        if user is None: return redirect("/login")

        existing_game = db.session.scalar(db.select(Game).where(Game.user_id == session["user_id"], Game.outcome == "N").with_for_update())
        if existing_game is not None: return redirect("/play")

        if user.balance < amount:
            flash("Insufficient balance", "danger")
            return render_template("bet.html")
        
        deck = generate_deck()
        player_hand = [deck.pop(), deck.pop()]
        dealer_hand = [deck.pop(), deck.pop()]

        game = Game(user_id=session["user_id"], player_hand=json.dumps(player_hand), dealer_hand=json.dumps(dealer_hand), deck=json.dumps(deck), bet=amount)
        user.balance -= amount
        session["balance"] = user.balance

        db.session.add(game)
        db.session.commit()
        return redirect("/")

    existing_game = db.session.scalar(db.select(Game).where(Game.user_id == session["user_id"], Game.outcome == "N"))
    if existing_game is not None:
        return redirect("/play")
    return render_template("bet.html")

@app.route("/")
def index():
    if "user_id" not in session:
        return leaderboard()
    save = db.session.scalar(db.select(Game).where(Game.user_id==session["user_id"], Game.outcome == "N"))
    if save is None:
        return redirect("/bet")
    else:
        return redirect("/play")

@app.route("/leaderboard", methods=["GET"])
def leaderboard():
    users = db.session.scalars(db.select(User).order_by(db.desc(User.balance)).limit(100)).all()
    return render_template("leaderboard.html", players=users)

@ext.register_generator
def public_pages():
    yield "index", {}
    yield "leaderboard", {}
    yield "login", {}
    yield "register", {}

@app.route("/profile/<username>", methods=["GET"])
def profile(username):
    normalized_username = username.lower()
    db_user = db.session.scalar(db.select(User).where(func.lower(User.username) == normalized_username))
    if db_user is None:
        flash("User not found", "danger")
        return redirect("/leaderboard")
    return render_template("profile.html", username=db_user.username, data=db_user)

@app.route("/account", methods=["GET", "POST"])
@login_required
def account():
    db_user = db.session.scalar(db.select(User).where(User.id == session["user_id"]))
    if db_user is None: return redirect("/login")
    session["balance"] = db_user.balance
    return render_template("account.html", balance=db_user.balance)

@app.route("/reset", methods=["POST"])
@login_required
def reset():
    db_user = db.session.scalar(db.select(User).where(User.id == session["user_id"]).with_for_update())
    if db_user is None: return redirect("/login")
    if db_user.balance <= 10:
        db_user.balance = 1000
        db.session.commit()
        session.pop("balance", None)
        session["balance"] = db_user.balance
        return redirect("/")
    else:
        return redirect("/account")

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        if not request.form.get("username"):
            flash("Missing username", "danger")
            return render_template("login.html")
        elif not request.form.get("password"):
            flash("Missing password", "danger")
            return render_template("login.html")
        elif len(request.form.get("password")) > 128:
            flash("Password must be 128 characters or fewer", "danger")
            return render_template("login.html")
        
        username = request.form.get("username").lower()

        db_user = db.session.scalar(db.select(User).where(func.lower(User.username) == username))

        if db_user and check_password_hash(db_user.password_hash, request.form.get("password")):
            session.clear()
            session.permanent = True
            session["user_id"] = db_user.id
            session["balance"] = db_user.balance
            session["username"] = db_user.username.lower()
            get_csrf_token()
            return redirect("/")
        else:
            flash("Invalid username/and or password", "danger")
            return render_template("login.html")
    return render_template("login.html")

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        raw_username = request.form.get("username")
        if not raw_username:
            flash("Missing username", "danger")
            return render_template("register.html")
        username = raw_username.lower()
        if len(username) < 3 or len(username) > 20:
            flash("Username must be between 3 and 20 characters long", "danger")
            return render_template("register.html")
        elif not re.match(r"^[a-zA-Z0-9_-]+\Z", username):
            flash("Username can only contain letters, numbers, hyphens, and underscores", "danger")
            return render_template("register.html")
        elif not request.form.get("password"):
            flash("Missing password", "danger")
            return render_template("register.html")
        elif not request.form.get("confirm-password") == request.form.get("password"):
            flash("Passwords don't match", "danger")
            return render_template("register.html")
        elif len(request.form.get("password")) < 8:
            flash("Password must be at least 8 characters long", "danger")
            return render_template("register.html")
        elif len(request.form.get("password")) > 128:
            flash("Password must be 128 characters or fewer", "danger")
            return render_template("register.html")

        duplicate_user = db.session.scalar(db.select(User).where(func.lower(User.username) == username.lower()))
        if duplicate_user is not None:
            flash("Already existing username!", "danger")
            return render_template("register.html")

        hash = generate_password_hash(request.form.get("password"))
        user = User(username=username, password_hash=hash)

        try:
            db.session.add(user)
            db.session.commit()
        except IntegrityError:
            db.session.rollback()
            flash("Already existing username!", "danger")
            return render_template("register.html")

        flash("Successfully registered!", "success")
        return redirect("/login")
    return render_template("register.html")

@app.route("/logout", methods=["POST"])
def logout():
    session.clear()
    return redirect("/")