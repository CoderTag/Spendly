import os
import sqlite3
from datetime import date, datetime, timedelta

from flask import Flask, flash, redirect, render_template, request, session, url_for

from database.db import (
    authenticate_user,
    create_user,
    get_category_breakdown,
    get_db,
    get_recent_transactions,
    get_summary_stats,
    get_user_by_id,
    init_db,
    seed_db,
)

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "dev-only-change-me")

with app.app_context():
    init_db()
    seed_db()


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


def _parse_date_range(raw_from, raw_to):
    """Validate the date filter. Returns (date_from, date_to, error)."""
    values = []
    for raw in (raw_from, raw_to):
        raw = (raw or "").strip()
        if not raw:
            values.append(None)
            continue
        try:
            parsed = datetime.strptime(raw, "%Y-%m-%d").date()
        except ValueError:
            return None, None, "Invalid date \u2014 showing all expenses."
        values.append(parsed.isoformat())
    date_from, date_to = values
    if date_from and date_to and date_from > date_to:
        return None, None, "Start date must be on or before end date."
    return date_from, date_to, None


def _build_presets():
    today = date.today()
    ranges = [
        ("This month", today.replace(day=1)),
        ("Last 30 days", today - timedelta(days=29)),
        ("Last 90 days", today - timedelta(days=89)),
        ("This year", today.replace(month=1, day=1)),
    ]
    return [
        {"label": label, "date_from": start.isoformat(), "date_to": today.isoformat()}
        for label, start in ranges
    ]


def _format_range_label(date_from, date_to):
    def fmt(value):
        return datetime.strptime(value, "%Y-%m-%d").strftime("%d %b %Y").lstrip("0")

    if date_from and date_to:
        return f"{fmt(date_from)} \u2013 {fmt(date_to)}"
    if date_from:
        return f"From {fmt(date_from)}"
    if date_to:
        return f"Until {fmt(date_to)}"
    return ""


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
    user_id = session.get("user_id")
    if not user_id:
        return redirect(url_for("login"))

    user = get_user_by_id(user_id)
    if user is None:
        session.clear()
        return redirect(url_for("login"))

    date_from, date_to, filter_error = _parse_date_range(
        request.args.get("date_from"), request.args.get("date_to")
    )

    transactions = get_recent_transactions(
        user_id, date_from=date_from, date_to=date_to
    )
    stats = get_summary_stats(user_id, date_from=date_from, date_to=date_to)
    categories = get_category_breakdown(user_id, date_from=date_from, date_to=date_to)

    return render_template(
        "profile.html",
        user=user,
        stats=stats,
        transactions=transactions,
        categories=categories,
        date_from=date_from or "",
        date_to=date_to or "",
        filter_active=bool(date_from or date_to),
        filter_error=filter_error,
        range_label=_format_range_label(date_from, date_to),
        presets=_build_presets(),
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
