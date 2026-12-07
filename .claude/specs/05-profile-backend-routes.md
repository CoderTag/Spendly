# Spec: Profile Backend Routes

## Overview

This feature connects the `/profile` page to the database. Step 4 built the full profile UI but fed it hardcoded Python dicts (`PROFILE_USER`, `PROFILE_STATS`, `PROFILE_TRANSACTIONS`, `PROFILE_CATEGORIES` in `app.py`), so every user sees "Demo User". This step replaces those placeholders with real, per-user queries in `database/db.py` so the logged-in user sees their own name, email, member-since date, summary stats, recent transactions and category breakdown. The template contract from Step 4 is preserved so `profile.html` needs little or no change.

## Depends on

- Step 1: Database setup (`users` and `expenses` tables, `get_db()`)
- Step 2: Registration (real user accounts exist)
- Step 3: Login + Logout (`session["user_id"]` is set)
- Step 4: Profile page UI (`templates/profile.html`, `static/css/profile.css`)

## Routes

- `GET /profile` — fetch the current user's data from the database and render `profile.html` — logged-in only (redirect to `/login` if not authenticated; if the session user no longer exists in the DB, clear the session and redirect to `/login`)

No other new routes.

## Database changes

No database changes. The existing `users` and `expenses` tables are sufficient.

New helper functions in `database/db.py` (all use `get_db()`, parameterised queries, and close the connection in `finally`):

- `get_user_by_id(user_id)` — returns `{name, email, member_since}` or `None`. `member_since` is formatted from `users.created_at` as `"Month YYYY"` (e.g. `"January 2026"`).
- `get_recent_transactions(user_id, limit=10)` — returns a list of dicts `{date, description, category, amount}` ordered by `date DESC, id DESC`. `date` is formatted `"DD Mon YYYY"` (e.g. `"25 Nov 2026"`). A `NULL` description becomes `""`.
- `get_summary_stats(user_id)` — returns `{total_spent, transaction_count, top_category}`. `total_spent` is `0.0` and `top_category` is `None` when the user has no expenses. `top_category` is the category with the highest total (ties broken alphabetically).
- `get_category_breakdown(user_id)` — returns a list of `{name, total, percent}` ordered by `total DESC`. `percent` is an integer; percentages are computed from the user's overall total and the list is empty when there are no expenses.

## Templates

- **Create:** none
- **Modify:** `templates/profile.html` — only if needed to match the real data shape (field names are intended to stay identical to the Step 4 dicts). Remove nothing that the empty states already handle.

## Files to change

- `app.py` — delete the `PROFILE_*` placeholder constants and their comment banner; update the `profile()` view to call the new `db.py` helpers and pass `user`, `stats`, `transactions`, `categories` to the template; import the new helpers.
- `database/db.py` — add the four helper functions above.
- `CLAUDE.md` — update the stale route/status table and "not yet implemented" notes so they reflect Steps 1–5 (optional housekeeping, flag it in the PR).

## Files to create

- `.claude/specs/05-profile-backend-routes.md` (this file)

## New dependencies

No new dependencies.

## Rules for implementation

- No SQLAlchemy or ORMs — raw `sqlite3` via `get_db()` only
- Parameterised queries only — never f-strings in SQL
- Passwords hashed with werkzeug (no changes to auth in this step)
- Use CSS variables — never hardcode hex values
- All templates extend `base.html`
- All DB logic lives in `database/db.py` — the route function only fetches data, renders the template and returns
- Every query is scoped by `user_id` taken from `session["user_id"]` — never from the URL or form input
- Authentication guard: check `session.get("user_id")`; if absent, `redirect(url_for("login"))`
- Do not implement the add/edit/delete expense stubs in this step
- Do not change the port (5001) or the `PRAGMA foreign_keys = ON` behaviour in `get_db()`
- Keep currency/format output compatible with the existing template (`"{:,.2f}".format(...)` on floats)
- Category names must stay compatible with the existing `badge--<name|lower>` and `bar--<name|lower>` CSS classes

## Definition of done

- [ ] Visiting `/profile` while logged out redirects to `/login`
- [ ] Logging in as `demo@spendly.com` / `demo123` and visiting `/profile` returns HTTP 200 and shows "Demo User" and `demo@spendly.com`
- [ ] The seeded demo user's page shows 8 transactions, total spent ₹1,498.24 and top category "Bills"
- [ ] Registering a brand-new user and logging in shows that user's own name and email, not the demo user's
- [ ] A brand-new user with no expenses sees zero stats (₹0.00, 0 transactions, "—" for top category) and the empty states for both categories and transactions, with no errors
- [ ] A user cannot see another user's expenses (verify by comparing two accounts)
- [ ] Transactions are listed newest first, with dates shown as `DD Mon YYYY`
- [ ] Category percentages are derived from real totals and the bars render proportionally
- [ ] "Member since" reflects the user's actual `created_at` month and year
- [ ] No `PROFILE_*` hardcoded constants remain in `app.py`
- [ ] No SQL appears in `app.py`, and every query in `db.py` uses `?` placeholders
- [ ] Deleting the logged-in user's row while their session is active leads to a redirect to `/login`, not a 500
