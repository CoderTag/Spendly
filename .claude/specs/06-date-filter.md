# Spec: Date Filter for Profile Page

## Overview

This feature lets a logged-in user narrow the `/profile` page to a date range. Step 5 connected the profile page to real data, but the summary stats, category breakdown and transaction list always cover every expense the user has ever recorded. This step adds a "From" / "To" date filter (plus quick presets such as This month and Last 30 days) so the user can see their spending for a specific period. The filter is applied via query-string parameters on `GET /profile`, so filtered views are bookmarkable and need no JavaScript to work.

## Depends on

- Step 1: Database setup (`expenses` table with an ISO `date` column)
- Step 3: Login + Logout (`session["user_id"]`)
- Step 4: Profile page UI (`templates/profile.html`, `static/css/profile.css`)
- Step 5: Profile backend routes (`get_summary_stats`, `get_category_breakdown`, `get_recent_transactions`)

## Routes

- `GET /profile` — extended to accept optional query parameters `date_from` and `date_to` (both `YYYY-MM-DD`). Stats, category breakdown and transactions are all restricted to that range (inclusive on both ends). Logged-in only (unchanged: redirect to `/login` if not authenticated).

Behaviour of the parameters:

- Both absent or empty: no filtering, identical to current behaviour.
- Only one supplied: open-ended range (only a lower or only an upper bound).
- Invalid date format: ignore that parameter and show a flash/inline error message ("Invalid date — showing all expenses"); never a 500.
- `date_from` later than `date_to`: show an inline error ("Start date must be on or before end date") and fall back to the unfiltered view.

No other new routes.

## Database changes

No database changes. `expenses.date` is stored as ISO `YYYY-MM-DD` text, so string comparison with `>=` / `<=` is correct.

Modify existing helpers in `database/db.py` to accept optional `date_from=None, date_to=None` keyword arguments:

- `get_summary_stats(user_id, date_from=None, date_to=None)`
- `get_category_breakdown(user_id, date_from=None, date_to=None)`
- `get_recent_transactions(user_id, limit=10, date_from=None, date_to=None)`

Implementation notes:

- Build the `WHERE` clause by appending fixed fragments (`AND date >= ?`, `AND date <= ?`) and matching params to a list. Never interpolate user values into SQL.
- Defaults keep existing callers and behaviour unchanged.
- Category percentages are computed against the filtered total.
- Optionally add a small private helper in `db.py` (e.g. `_date_clause(date_from, date_to)`) to avoid repeating the clause-building logic.

## Templates

- **Create:** none
- **Modify:** `templates/profile.html`
  - Add a filter bar above the stat grid: a `GET` form targeting `url_for('profile')` with two `<input type="date">` fields (`date_from`, `date_to`) pre-filled with the current values, an "Apply" button, and a "Clear" link to `url_for('profile')`.
  - Add preset links (This month, Last 30 days, Last 90 days, This year) built with `url_for('profile', date_from=..., date_to=...)`; preset dates are computed in the route, not the template.
  - Show an inline error message when the filter input is invalid.
  - Update the empty-state copy when a filter is active and nothing matches (e.g. "No expenses in this date range.").
  - Show the active range as a short label near the stats (e.g. "1 Dec 2026 – 15 Dec 2026") when a filter is applied.

## Files to change

- `app.py` — in `profile()`: read `date_from` / `date_to` from `request.args`, validate them (helper `_parse_date_range` in the Helpers section), compute preset ranges, pass filter values/error/presets to the template and forward the valid range to the db helpers.
- `database/db.py` — add optional date-range parameters to the three helpers above.
- `templates/profile.html` — filter bar, presets, error and active-range label, filtered empty states.
- `static/css/profile.css` — styles for the filter bar, preset chips and error message.

## Files to create

- `.claude/specs/06-date-filter.md` (this file)

## New dependencies

No new dependencies.

## Rules for implementation

- No SQLAlchemy or ORMs — raw `sqlite3` via `get_db()` only
- Parameterised queries only — never f-strings with user values in SQL
- Passwords hashed with werkzeug (no changes to auth in this step)
- Use CSS variables — never hardcode hex values
- All templates extend `base.html`
- All DB logic lives in `database/db.py` — the route only parses/validates input, calls helpers and renders
- Validate dates in Python with `datetime.strptime(value, "%Y-%m-%d")`; never pass unvalidated strings to the DB layer
- Every query remains scoped by `user_id` from `session["user_id"]`
- Use `url_for()` for every link, including presets and Clear
- Vanilla JS only, and the filter must work with JS disabled (plain GET form)
- Page-specific styles go in `profile.css`, not inline `<style>` tags
- Do not implement the add/edit/delete expense stubs in this step
- Do not change the port (5001) or `PRAGMA foreign_keys = ON` in `get_db()`
- Existing behaviour with no filter must be unchanged (seeded demo user still shows 8 transactions, ₹1,498.24 total, top category "Bills")

## Definition of done

- [ ] `/profile` with no query parameters behaves exactly as before (demo user: 8 transactions, ₹1,498.24, top category "Bills")
- [ ] Visiting `/profile?date_from=2026-12-01&date_to=2026-12-15` while logged out still redirects to `/login`
- [ ] Choosing From and To dates and clicking Apply updates the URL query string and restricts the stats, category breakdown and transaction list to that range
- [ ] Both boundary dates are inclusive (an expense dated exactly `date_from` or `date_to` is included)
- [ ] Supplying only `date_from` or only `date_to` works as an open-ended range
- [ ] Category percentages and bars are recalculated against the filtered total
- [ ] The date inputs stay pre-filled with the applied values after the page reloads
- [ ] Each preset link applies the correct range and "Clear" returns to the unfiltered view
- [ ] A range containing no expenses shows ₹0.00, 0 transactions, "—" top category and the filtered empty states, with no errors
- [ ] `date_from=garbage` or `date_to=2026-13-45` shows an error message and does not return a 500
- [ ] `date_from` later than `date_to` shows an error message and falls back to the unfiltered view
- [ ] A user only ever sees their own expenses within a filter (verify with two accounts)
- [ ] No SQL appears in `app.py`, and every query in `db.py` uses `?` placeholders for dates
- [ ] The filter works with JavaScript disabled
