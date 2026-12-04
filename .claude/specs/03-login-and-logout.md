# Spec: Login and Logout

## Overview

Step 3 of the Spendly roadmap. It turns the existing `GET /login` page into a working sign-in flow and replaces the `/logout` placeholder with a real sign-out. A registered user submits email and password; the app looks up the account by normalised email, verifies the password against the stored hash, and stores the user's id and name in the Flask session. Failed attempts show one generic error on the same form, so the page never reveals whether an email exists. Signing out clears the session and returns the visitor to the login page. This gives the app its first notion of "the current user", which the profile (Step 4) and expense features (Steps 7–9) depend on.

## Depends on

- **Step 1 — Database setup**: `users` table, `get_db()`, and `werkzeug.security` password hashing are in place.
- **Step 2 — Registration**: `create_user()` exists and accounts can be created. The seeded `demo@spendly.com` account (password `demo123`) is available for testing.

## Routes

- `GET /login` — render the sign-in form (existing route, unchanged apart from passing an optional `error`) — public
- `POST /login` — validate the form, look up and verify the user, set the session, redirect to `/` on success; re-render the form with an error on failure — public
- `GET /logout` — clear the session, flash a confirmation, redirect to `/login` (replaces the Step 3 placeholder) — public (harmless when nobody is signed in)

Placeholder routes `/profile`, `/expenses/add`, `/expenses/<id>/edit` and `/expenses/<id>/delete` are **not** touched by this step.

## Database changes

No schema changes. The `users` table already has `id`, `name`, `email` and `password_hash`, which is everything login needs.

New helpers in `database/db.py` (all SQL lives here):

- `get_user_by_email(email)` — parameterised `SELECT id, name, email, password_hash FROM users WHERE email = ?`; returns a `sqlite3.Row` or `None`. The caller passes an already lowercased email.
- `authenticate_user(email, password)` — calls `get_user_by_email`, then `check_password_hash(row["password_hash"], password)`; returns the row on success or `None` on any failure (unknown email or wrong password). Keeping the password check here keeps the route thin and gives one code path for both failure cases.

Both use `get_db()`, which already enables `PRAGMA foreign_keys = ON`, and both close the connection in a `finally` block, following the pattern used by `create_user()`.

## Templates

- **Create:** none
- **Modify:**
  - `templates/login.html`
    - Change `action="/login"` to `action="{{ url_for('login') }}"` (CLAUDE.md forbids hardcoded internal URLs).
    - Re-populate the email input with `value="{{ email }}"` after an error. Never re-populate the password.
    - The existing `{% if error %}` block and the `success` flash block are kept as they are. The success flash is how the logout confirmation reaches this page.
  - `templates/base.html`
    - Make the navbar session-aware. When `session.get("user_id")` is set, show a "Sign out" link to `url_for('logout')` in place of "Sign in" and hide the "Get started" CTA. When not signed in, the navbar is unchanged. This is the only way a user can reach `/logout` from the UI.

## Files to change

- `app.py`
  - Import `session` from `flask` and `authenticate_user` from `database.db`. Import `abort` only if it is actually used.
  - `/login`: add `methods=["GET", "POST"]`. On GET, render `login.html`. On POST, read and normalise `email` (strip and lowercase) and `password` from `request.form`, reject blank fields with an error, call `authenticate_user`, and on success call `session.clear()`, set `session["user_id"]` and `session["user_name"]`, and redirect to `url_for("landing")`. On failure, re-render `login.html` with `error` and `email`.
  - `/logout`: replace the placeholder body with `session.clear()`, `flash("You have been signed out.", "success")`, and `redirect(url_for("login"))`.
- `database/db.py` — add `get_user_by_email()` and `authenticate_user()`; import `check_password_hash` alongside the existing `generate_password_hash`.
- `templates/login.html` — URL and email re-population changes described above.
- `templates/base.html` — session-aware navbar links described above.

## Files to create

- None

## New dependencies

No new dependencies. `flask` (for `session`) and `werkzeug` (for `check_password_hash`) are already in `requirements.txt`.

## Rules for implementation

- No SQLAlchemy or ORMs
- Parameterised queries only — `?` placeholders, never f-strings or `.format()` in SQL
- Passwords verified with `werkzeug.security.check_password_hash`; never store, compare, log or flash plaintext passwords
- Use CSS variables — never hardcode hex values (reuse existing `.auth-*`, `.form-*` and `.btn-submit` classes; do not add inline `<style>` tags)
- All templates extend `base.html`
- All internal links and form actions use `url_for()` (e.g. `url_for('login')`, `url_for('logout')`), never hardcoded paths. The existing `href="/terms"` and `href="/privacy"` in `base.html` are out of scope and may be left alone.
- DB logic lives in `database/db.py`, not inline in route functions
- Route functions do one job each: read the form, delegate to a db helper, then set session and redirect or re-render
- Use `session.clear()` on both successful login and logout so no stale keys survive
- Login failure uses one generic message for both unknown email and wrong password: `"Invalid email or password."` Do not reveal which field was wrong.
- Validation message for blank fields: `"Email and password are required."`
- Email is stripped and lowercased in the route before lookup, matching how registration stores it
- The session uses the existing `app.secret_key` in `app.py`; do not add a new secret or change the `SECRET_KEY` handling
- Do not implement `/profile`, expense routes, or any other placeholder route — this step targets login and logout only
- Do not add rate limiting, "remember me", password reset, or CSRF tokens; these are out of scope for Step 3
- Do not change the port (5001) or the debug setting

## Definition of done

- [ ] `python app.py` starts without errors on port 5001
- [ ] `GET /login` renders the sign-in form with status 200
- [ ] Submitting `POST /login` with a blank email or password re-renders the form with "Email and password are required." and sets no session
- [ ] Logging in as `demo@spendly.com` / `demo123` redirects to `/` and the navbar now shows "Sign out" instead of "Sign in" and "Get started"
- [ ] Logging in with the email in a different letter case (e.g. `DEMO@spendly.com`) succeeds
- [ ] Logging in with the correct email and a wrong password re-renders the form with "Invalid email or password.", keeps the email filled in, leaves the password field empty, and sets no session
- [ ] Logging in with an email that does not exist shows the same "Invalid email or password." message as a wrong password
- [ ] `GET /logout` while signed in clears the session, redirects to `/login`, and shows "You have been signed out." in the success banner
- [ ] After logout the navbar shows "Sign in" and "Get started" again, and visiting `/` or `/login` does not error
- [ ] `GET /logout` while not signed in redirects to `/login` without an error
- [ ] While signed in, `GET /login`, `POST /login`, `GET /register` and `POST /register` all redirect to `/` and do not show the form or create a user; after logout they work again
- [ ] The login form's `action` attribute is generated by `url_for()` (confirm in page source: it points to `/login`)
- [ ] `database/db.py` contains no f-string SQL and `app.py` contains no SQL; both new helpers use `?` placeholders
- [ ] The stored `password_hash` for `demo@spendly.com` is still a werkzeug hash, not plaintext, and login succeeds against it
- [ ] `GET /profile`, `GET /expenses/add`, `GET /expenses/1/edit` and `GET /expenses/1/delete` still return their "coming in Step N" text unchanged
- [ ] `GET /register` and `POST /register` (Step 2) still behave as before
