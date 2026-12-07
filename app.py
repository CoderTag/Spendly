import os
import sqlite3

from flask import Flask, flash, redirect, render_template, request, session, url_for

from database.db import authenticate_user, create_user, get_db, init_db, seed_db

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "dev-only-change-me")

with app.app_context():
    init_db()
    seed_db()


# ------------------------------------------------------------------ #
# Placeholder profile data — hardcoded until the profile is wired to  #
# the database in Step 5                                              #
# ------------------------------------------------------------------ #

PROFILE_USER = {
    "name": "Demo User",
    "email": "demo@spendly.com",
    "member_since": "January 2026",
}

PROFILE_TRANSACTIONS = [
    {"date": "25 Nov 2026", "description": "Dinner out", "category": "Food", "amount": 32.75},
    {"date": "20 Nov 2026", "description": "Miscellaneous", "category": "Other", "amount": 15.00},
    {"date": "15 Nov 2026", "description": "New headphones", "category": "Shopping", "amount": 89.99},
    {"date": "12 Nov 2026", "description": "Movie night", "category": "Entertainment", "amount": 25.00},
    {"date": "08 Nov 2026", "description": "Pharmacy", "category": "Health", "amount": 60.00},
    {"date": "05 Nov 2026", "description": "Metro card top-up", "category": "Transport", "amount": 30.00},
    {"date": "03 Nov 2026", "description": "Groceries", "category": "Food", "amount": 45.50},
    {"date": "01 Nov 2026", "description": "Monthly rent share", "category": "Bills", "amount": 1200.00},
]

PROFILE_CATEGORIES = [
    {"name": "Bills", "total": 1200.00, "percent": 80},
    {"name": "Shopping", "total": 89.99, "percent": 6},
    {"name": "Food", "total": 78.25, "percent": 5},
    {"name": "Health", "total": 60.00, "percent": 4},
    {"name": "Transport", "total": 30.00, "percent": 2},
    {"name": "Entertainment", "total": 25.00, "percent": 2},
    {"name": "Other", "total": 15.00, "percent": 1},
]

PROFILE_STATS = {
    "total_spent": 1498.24,
    "transaction_count": len(PROFILE_TRANSACTIONS),
    "top_category": "Bills",
}


# ------------------------------------------------------------------ #
# Helpers                                                             #
# ------------------------------------------------------------------ #

def _validate_registration(name, email, password):
    if not name or not email or not password:
        return "All fields are required."
    local, _, domain = email.partition("@")
    if not local or not domain or "." not in domain:
        return "Please enter a valid email address."
    if len(password) < 8:
        return "Password must be at least 8 characters."
    return None


# ------------------------------------------------------------------ #
# Routes                                                              #
# ------------------------------------------------------------------ #

@app.route("/")
def landing():
    return render_template("landing.html")


@app.route("/register", methods=["GET", "POST"])
def register():
    if session.get("user_id"):
        return redirect(url_for("profile"))

    if request.method == "GET":
        return render_template("register.html")

    name = request.form.get("name", "").strip()
    email = request.form.get("email", "").strip().lower()
    password = request.form.get("password", "")

    error = _validate_registration(name, email, password)
    if error:
        return render_template("register.html", error=error, name=name, email=email)

    try:
        create_user(name, email, password)
    except sqlite3.IntegrityError:
        return render_template(
            "register.html",
            error="An account with that email already exists.",
            name=name,
            email=email,
        )

    flash("Account created successfully. Please sign in.", "success")
    return redirect(url_for("login"))


@app.route("/login", methods=["GET", "POST"])
def login():
    if session.get("user_id"):
        return redirect(url_for("profile"))

    if request.method == "GET":
        return render_template("login.html")

    email = request.form.get("email", "").strip().lower()
    password = request.form.get("password", "")

    if not email or not password:
        return render_template(
            "login.html", error="Email and password are required.", email=email
        )

    user = authenticate_user(email, password)
    if user is None:
        return render_template(
            "login.html", error="Invalid email or password.", email=email
        )

    session.clear()
    session["user_id"] = user["id"]
    session["user_name"] = user["name"]
    return redirect(url_for("profile"))


@app.route("/terms")
def terms():
    return render_template("terms.html")


@app.route("/privacy")
def privacy():
    return render_template("privacy.html")


# ------------------------------------------------------------------ #
# Placeholder routes — students will implement these                  #
# ------------------------------------------------------------------ #

@app.route("/logout")
def logout():
    session.clear()
    flash("You have been signed out.", "success")
    return redirect(url_for("login"))


@app.route("/profile")
def profile():
    if not session.get("user_id"):
        return redirect(url_for("login"))
    return render_template(
        "profile.html",
        user=PROFILE_USER,
        stats=PROFILE_STATS,
        transactions=PROFILE_TRANSACTIONS,
        categories=PROFILE_CATEGORIES,
    )


@app.route("/expenses/add")
def add_expense():
    return "Add expense — coming in Step 7"


@app.route("/expenses/<int:id>/edit")
def edit_expense(id):
    return "Edit expense — coming in Step 8"


@app.route("/expenses/<int:id>/delete")
def delete_expense(id):
    return "Delete expense — coming in Step 9"


if __name__ == "__main__":
    app.run(debug=True, port=5001)
