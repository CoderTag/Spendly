# Spec: Registration

## Overview

Step 2 of the Spendly roadmap. It turns the existing `GET /register` page into a working sign-up flow. A visitor submits name, email and password; the app validates the input, hashes the password, and inserts a new row into `users`. On success the user is shown with the success message and then redirected to login page. Duplicate emails are rejected with a friendly error on the same form. This gives the app its first real way to create accounts, which login (Step 3 logout, login work) and the profile and expense features all depend on.

## Depends on

- **Step 1 — Database setup**: `users` table, `get_db()`, `init_db()`, and `werkzeug.security` password hashing are already in place.

## Routes

- `GET /register` — render the registration form (existing route, unchanged) — public
- `POST /register` — validate the form, create the user, redirect to `/login` on success; re-render the form with an error on failure — public

## Database changes

No database changes. The `users` table already has `name`, `email` (UNIQUE, NOT NULL), `password_hash` (NOT NULL) and `created_at`, which covers everything registration needs. Duplicate emails are caught via the existing UNIQUE constraint.

New helper in `database/db.py`:

- `create_user(name, email, password)` — hashes the password with `generate_password_hash`, inserts the row using a parameterised `INSERT`, commits, and returns the new user id. Raises `sqlite3.IntegrityError` if the email already exists.

Optional read helper (only if needed by validation logic):

- `get_user_by_email(email)` — parameterised `SELECT`, returns a `sqlite3.Row` or `None`.

## Templates

- **Create:** none
- **Modify:**
  - `templates/register.html` — no structural change is required. The template already renders `{{ error }}` inside `.auth-error` and keeps `name`, `email` and `password` inputs. Only change if the submitted `name` and `email` need to be re-populated (`value="{{ name }}"` / `value="{{ email }}"`), which is recommended so the user does not retype them after an error. Never put the password back into the form.

## Files to change

- `app.py` — add `POST` to the `/register` route, import `request`, `redirect`, `url_for`, `abort` (from `flask`) and `create_user` (from `database.db`). Route body: read form fields, call validation, call `create_user`, redirect or re-render. Keep validation logic and DB logic out of the route body as far as practical (see rules below).
- `database/db.py` — add `create_user()` (and optionally `get_user_by_email()`).
- `templates/register.html` — re-populate non-password fields on error (see Templates).

## Files to create

- None

## New dependencies

No new dependencies. `flask` and `werkzeug` are already in `requirements.txt`.

## Rules for implementation

- No SQLAlchemy or ORMs
- Parameterised queries only — use `?` placeholders, never f-strings or `.format()` in SQL
- Passwords hashed with `werkzeug.security.generate_password_hash`; never store or log plaintext
- Use CSS variables — never hardcode hex values
- All templates extend `base.html`
- All internal links use `url_for()` (e.g. `url_for('login')`), never hardcoded paths
- DB logic lives in `database/db.py`, not inline in the route
- Route function has one responsibility: read the form, delegate, render or redirect
- Use `abort()` for HTTP errors; validation failures re-render `register.html` with an `error` message (status 200 is acceptable for form errors; use 400 only if a clean pattern is chosen consistently)
- Do not implement `/login` POST, `/logout`, or any other stub route — this step targets registration only
- Do not change the port (5001) or debug setting
- Validation rules:
  - `name`, `email`, `password` are all required (strip whitespace on name and email)
  - `email` must contain `@` and a domain part (basic check; full RFC validation is out of scope)
  - `password` must be at least 8 characters
  - Duplicate email (case-insensitive) → error "An account with that email already exists."
  - Error messages must not reveal anything beyond what is needed for the user to correct the form
- Normalise email to lowercase before storing and before the duplicate check

## Definition of done

- [ ] `GET /register` still renders the form with status 200
- [ ] Submitting the form with all valid fields creates a row in `users` with the name, lowercased email, and a password hash (not the plaintext)
- [ ] After a successful registration the browser is redirected to `/login`
- [ ] Submitting with any field blank re-renders the form with a visible error and does not insert a row
- [ ] Submitting a password shorter than 8 characters re-renders the form with an error and does not insert a row
- [ ] Submitting an email already in the database (any letter case) re-renders the form with the duplicate-email error and does not insert a row
- [ ] Entered name and email are still present in the form after an error; the password field is empty
- [ ] The stored `password_hash` verifies with `check_password_hash` against the submitted password
- [ ] Running `python app.py` starts without errors and the existing `demo@spendly.com` seed user is unaffected
- [ ] No SQL in `app.py`; all queries are in `database/db.py` and use `?` placeholders
- [ ] Placeholder routes (`/logout`, `/profile`, `/expenses/*`) still return their "coming in Step N" text unchanged
