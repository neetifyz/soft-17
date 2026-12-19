from flask import Flask, render_template, session, request, flash, redirect, jsonify
from flask_session import Session
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy.orm import DeclarativeBase
from werkzeug.security import check_password_hash, generate_password_hash
from helpers import login_required
import json
import random
import re
import os;

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY");

database_url = os.environ.get("DATABASE_URL");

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

app.config["SQLALCHEMY_DATABASE_URI"] = database_url
app.config["SQLALCHEMY_ENGINE_OPTIONS"] = {"pool_pre_ping": True};
db = SQLAlchemy(app, model_class=Base)


with app.app_context():
    db.reflect()


class User(db.Model):
    __table__ = db.metadata.tables["users"]


class Game(db.Model):
    __table__ = db.metadata.tables["games"]


def generate_deck():
    cards = ["A", "2", "3", "4", "5", "6", "7", "8", "9", "10", "J", "Q", "K"] * 4
    random.shuffle(cards)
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
    
    action = request.get_json().get("action") # Artifical Intelligence or AI

    deck = json.loads(save.deck)
    player_hand = json.loads(save.player_hand)
    dealer_hand = json.loads(save.dealer_hand)

    result = save.outcome
    status = "Hit or Stand?"
    
    if action == "init":
        if compute_score(player_hand) == 21:
            result = "Win"
            status = "You win!"
    elif action == "hit":
        player_hand.append(deck.pop())
        if compute_score(player_hand) > 21:
            result = "Loss"
            status = "You busted! Dealer wins."
        elif compute_score(player_hand) == 21:
            result = "Win"
            status = "You win!"
    elif action == "stand":
        while compute_score(dealer_hand) < 17:
            dealer_hand.append(deck.pop())

        player_score = compute_score(player_hand)
        dealer_score = compute_score(dealer_hand)

        if dealer_score > 21 or player_score > dealer_score or player_score == 21:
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
    if result != "N":
        dealer_view = dealer_hand
        dealer_score = compute_score(dealer_hand)
        user = db.session.scalar(db.select(User).where(User.id == session["user_id"]))
        user.games_played += 1

        if result == "Win":
            if user.peak_balance < (user.balance + save.bet*2):
                user.peak_balance = (user.balance + save.bet*2)
            user.balance += save.bet*2
            user.winstreak += 1
            if user.winstreak > user.max_winstreak:
                user.max_winstreak = user.winstreak
            user.wins += 1
        elif result == "Push":
            user.balance += save.bet
        elif result == "Loss":
            user.winstreak = 0
            user.losses += 1
        save.outcome = result
        session["balance"] = user.balance
    else:
        dealer_view = [dealer_hand[0], "?"]
        dealer_score = "?"
        save.player_score = compute_score(player_hand)
        save.dealer_score = compute_score(dealer_hand)

    db.session.commit()
    return jsonify(player_hand=player_hand, player_score=compute_score(player_hand), dealer_hand=dealer_view, dealer_score=dealer_score, status=status, result=result)


@app.route("/bet", methods=["GET", "POST"])
@login_required
def bet():
    save = db.session.scalar(db.select(Game).where(Game.user_id==session["user_id"], Game.outcome == "N"))
    if not save is None:
        return redirect("/play")
    
    if request.method == "POST":
        amount = request.form.get("amount")
        if not amount:
            flash("Missing amount", "danger")
            return render_template("bet.html")
        try:
            amount = int(request.form.get("amount"))
            if amount < 10:
                flash("Amount must be atleast $10", "danger")
                return render_template("bet.html")
        except Exception as e:
            flash("Amount must be a valid number")
            return render_template("bet.html")
        deck = generate_deck()
        player_hand = [deck.pop(), deck.pop()]
        dealer_hand = [deck.pop(), deck.pop()]

        game = Game(user_id=session["user_id"], player_hand=json.dumps(player_hand), dealer_hand=json.dumps(dealer_hand), deck=json.dumps(deck), bet=int(request.form.get("amount")))
        user = db.session.scalar(db.select(User).where(User.id == session["user_id"]))
        user.balance -= amount
        session["balance"] = user.balance

        db.session.add(game)
        db.session.commit()
        return redirect("/")
    
    return render_template("bet.html")


@app.route("/")
@login_required
def index():
    save = db.session.scalar(db.select(Game).where(Game.user_id==session["user_id"], Game.outcome == "N"))
    if save is None:
        return redirect("/bet")
    else:
        return redirect("/play")


@app.route("/leaderboard", methods=["GET", "POST"])
@login_required
def leaderboard():
    users = db.session.scalars(db.select(User).order_by(db.desc(User.balance)).limit(100)).all()
    return render_template("leaderboard.html", players=users)


@app.route("/profile/<username>", methods=["GET", "POST"])
def profile(username):
    db_user = db.session.scalar(db.select(User).where(User.username == username))
    if db_user is None:
        flash("User not found", "danger")
        return redirect("/leaderboard")
    return render_template("profile.html", username=username, data=db_user)


@app.route("/account", methods=["GET", "POST"])
@login_required
def account():
    return render_template("account.html")


@app.route("/reset", methods=["GET", "POST"])
@login_required
def reset():
    db_user = db.session.scalar(db.select(User).where(User.id == session["user_id"]))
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
            session["balance"] = db_user.balance
            session["username"] = db_user.username
            return redirect("/")
        else:
            flash("Invalid username/and or password", "danger")
            return render_template("login.html")
    return render_template("login.html")


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form.get("username")
        if not username:
            flash("Missing username", "danger")
            return render_template("register.html")
        elif len(username) < 3 or len(username) > 20:
            flash("Username must be between 3 and 20 characters long", "danger")
            return render_template("register.html")
        elif not re.match("^[a-zA-Z0-9_-]+$", username): # Artifical Intelligence or AI
            flash("Username can only contain letters, numbers, and underscores")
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