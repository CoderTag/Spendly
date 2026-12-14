"""Tests for the Date Filter on the profile page (spec 06-date-filter).

All tests run against an isolated temporary SQLite file. The real
expense_tracker.db is never touched: DB_PATH is redirected *before* the app
module is imported (app.py runs init_db()/seed_db() at import time) and again
per test via monkeypatch.
"""
import datetime
import re
import sqlite3
import tempfile
import os

import pytest

import database.db as db_module

# Redirect before importing app so import-time init/seed hits a throwaway file.
_IMPORT_DB_DIR = tempfile.mkdtemp(prefix="spendly-import-")
db_module.DB_PATH = os.path.join(_IMPORT_DB_DIR, "import.db")

from app import app as flask_app  # noqa: E402


ALICE = {"name": "Alice", "email": "alice@example.com", "password": "alicepass1"}
BOB = {"name": "Bob", "email": "bob@example.com", "password": "bobpass123"}

# Fixed, deterministic dataset for Alice (total 1000.00, 5 transactions).
ALICE_EXPENSES = [
    ("2026-01-01", "Food", 100.00, "Jan first item"),
    ("2026-01-15", "Bills", 300.00, "Jan mid item"),
    ("2026-01-31", "Food", 50.00, "Jan last item"),
    ("2026-02-01", "Transport", 50.00, "Feb first item"),
    ("2026-03-10", "Health", 500.00, "Mar tenth item"),
]


# ------------------------------------------------------------------ #
# Fixtures / helpers                                                  #
# ------------------------------------------------------------------ #

@pytest.fixture
def tmp_db(tmp_path, monkeypatch):
    path = str(tmp_path / "test_spendly.db")
    monkeypatch.setattr(db_module, "DB_PATH", path)
    db_module.init_db()
    return path


@pytest.fixture
def client(tmp_db):
    flask_app.config.update({"TESTING": True})
    return flask_app.test_client()


def _add_user(user):
    return db_module.create_user(user["name"], user["email"], user["password"])


def _add_expenses(db_path, user_id, rows):
    conn = sqlite3.connect(db_path)
    try:
        conn.executemany(
            "INSERT INTO expenses (user_id, amount, category, date, description) "
            "VALUES (?, ?, ?, ?, ?)",
            [(user_id, amt, cat, d, desc) for d, cat, amt, desc in rows],
        )
        conn.commit()
    finally:
        conn.close()


def _login(client, user):
    resp = client.post(
        "/login", data={"email": user["email"], "password": user["password"]}
    )
    assert resp.status_code == 302, "Login should redirect on success"


@pytest.fixture
def alice_client(client, tmp_db):
    uid = _add_user(ALICE)
    _add_expenses(tmp_db, uid, ALICE_EXPENSES)
    _login(client, ALICE)
    return client


def _get(client, **params):
    return client.get("/profile", query_string=params)


def _html(resp):
    return resp.get_data(as_text=True)


def _stat_value(html, label):
    match = re.search(
        r'%s</p>\s*<p[^>]*>\s*(.*?)\s*</p>' % re.escape(label), html, re.S
    )
    assert match, f"Stat card '{label}' not found"
    return match.group(1)


def _has_all(html, descriptions):
    return all(d in html for d in descriptions)


JAN_ALL = ["Jan first item", "Jan mid item", "Jan last item"]
EXCLUDED_FROM_JAN = ["Feb first item", "Mar tenth item"]


# ------------------------------------------------------------------ #
# Auth guard                                                          #
# ------------------------------------------------------------------ #

class TestAuthGuard:
    def test_profile_with_query_string_logged_out_redirects_to_login(self, client):
        resp = client.get(
            "/profile", query_string={"date_from": "2026-12-01", "date_to": "2026-12-15"}
        )
        assert resp.status_code == 302, "Logged-out filtered request must redirect"
        assert "/login" in resp.headers["Location"]

    def test_profile_without_query_string_logged_out_redirects_to_login(self, client):
        resp = client.get("/profile")
        assert resp.status_code == 302
        assert "/login" in resp.headers["Location"]


# ------------------------------------------------------------------ #
# Unfiltered behaviour unchanged                                      #
# ------------------------------------------------------------------ #

class TestUnfiltered:
    def test_demo_user_unfiltered_shows_seeded_totals(self, client, tmp_db):
        db_module.seed_db()
        _login(client, {"email": "demo@spendly.com", "password": "demo123"})
        resp = _get(client)
        html = _html(resp)
        assert resp.status_code == 200
        assert "₹1,498.24" in html, "Demo total should be 1,498.24"
        assert _stat_value(html, "Transactions") == "8"
        assert _stat_value(html, "Top category") == "Bills"
        assert html.count("history-table__date") == 8, "Expected 8 transaction rows"

    def test_alice_unfiltered_shows_everything(self, alice_client):
        html = _html(_get(alice_client))
        assert "₹1,000.00" in html
        assert _stat_value(html, "Transactions") == "5"
        assert _has_all(html, JAN_ALL + EXCLUDED_FROM_JAN)
        assert "Showing:" not in html, "No active-range label when unfiltered"

    @pytest.mark.parametrize("params", [{"date_from": "", "date_to": ""}, {"date_from": ""}, {"date_to": ""}])
    def test_empty_params_behave_as_unfiltered(self, alice_client, params):
        resp = _get(alice_client, **params)
        html = _html(resp)
        assert resp.status_code == 200
        assert "₹1,000.00" in html
        assert _stat_value(html, "Transactions") == "5"
        assert "Invalid date" not in html
        assert "Start date must be" not in html
        assert "Showing:" not in html


# ------------------------------------------------------------------ #
# Happy path / boundaries / open-ended                                #
# ------------------------------------------------------------------ #

class TestFiltering:
    def test_full_range_restricts_stats_and_transactions(self, alice_client):
        resp = _get(alice_client, date_from="2026-01-01", date_to="2026-01-31")
        html = _html(resp)
        assert resp.status_code == 200
        assert "₹450.00" in html
        assert _stat_value(html, "Transactions") == "3"
        assert _stat_value(html, "Top category") == "Bills"
        assert _has_all(html, JAN_ALL)
        assert not any(d in html for d in EXCLUDED_FROM_JAN)
        assert "₹1,000.00" not in html

    def test_boundaries_are_inclusive_on_both_ends(self, alice_client):
        # 2026-01-15 (from) and 2026-02-01 (to) are exact expense dates.
        html = _html(_get(alice_client, date_from="2026-01-15", date_to="2026-02-01"))
        assert "Jan mid item" in html, "date_from boundary must be included"
        assert "Feb first item" in html, "date_to boundary must be included"
        assert "Jan last item" in html
        assert "Jan first item" not in html
        assert "Mar tenth item" not in html
        assert "₹400.00" in html
        assert _stat_value(html, "Transactions") == "3"

    def test_single_day_range_includes_only_that_day(self, alice_client):
        html = _html(_get(alice_client, date_from="2026-01-15", date_to="2026-01-15"))
        assert "Jan mid item" in html
        assert _stat_value(html, "Transactions") == "1"
        assert "₹300.00" in html

    def test_only_date_from_is_open_ended_upwards(self, alice_client):
        html = _html(_get(alice_client, date_from="2026-02-01"))
        assert "Feb first item" in html and "Mar tenth item" in html
        assert not any(d in html for d in JAN_ALL)
        assert "₹550.00" in html
        assert _stat_value(html, "Transactions") == "2"
        assert _stat_value(html, "Top category") == "Health"

    def test_only_date_to_is_open_ended_downwards(self, alice_client):
        html = _html(_get(alice_client, date_to="2026-01-01"))
        assert "Jan first item" in html
        assert "Jan mid item" not in html
        assert "Mar tenth item" not in html
        assert "₹100.00" in html
        assert _stat_value(html, "Transactions") == "1"
        assert _stat_value(html, "Top category") == "Food"

    def test_active_range_label_shown(self, alice_client):
        html = _html(_get(alice_client, date_from="2026-01-01", date_to="2026-01-31"))
        assert "1 Jan 2026" in html
        assert "31 Jan 2026" in html
        assert "Showing:" in html

    def test_date_inputs_prefilled_with_applied_values(self, alice_client):
        html = _html(_get(alice_client, date_from="2026-01-01", date_to="2026-01-31"))
        assert re.search(r'name="date_from"[^>]*value="2026-01-01"', html)
        assert re.search(r'name="date_to"[^>]*value="2026-01-31"', html)

    def test_filter_form_is_plain_get_with_date_inputs(self, alice_client):
        html = _html(_get(alice_client))
        assert re.search(r'<form[^>]*method="get"', html, re.I)
        assert 'type="date"' in html
        assert "Apply" in html
        assert "Clear" in html


# ------------------------------------------------------------------ #
# Empty range                                                         #
# ------------------------------------------------------------------ #

class TestEmptyRange:
    def test_range_with_no_expenses_shows_zero_state(self, alice_client):
        resp = _get(alice_client, date_from="2025-01-01", date_to="2025-12-31")
        html = _html(resp)
        assert resp.status_code == 200
        assert "₹0.00" in html
        assert _stat_value(html, "Transactions") == "0"
        assert _stat_value(html, "Top category") == "—"
        assert html.count("No expenses in this date range.") == 2, (
            "Both category and transaction panels need the filtered empty state"
        )
        assert "Invalid date" not in html


# ------------------------------------------------------------------ #
# Category percentages                                                #
# ------------------------------------------------------------------ #

class TestCategoryPercentages:
    def test_percentages_recalculated_on_filtered_total(self, alice_client):
        # Filtered: Bills 300, Food 50 => total 350 => 86% / 14%.
        html = _html(_get(alice_client, date_from="2026-01-15", date_to="2026-01-31"))
        assert "86%" in html
        assert "14%" in html
        # Unfiltered Bills share would be 30%; it must not leak through.
        assert "30%" not in html

    def test_single_category_in_range_is_100_percent(self, alice_client):
        html = _html(_get(alice_client, date_to="2026-01-01"))
        assert "100%" in html

    def test_filtered_category_amounts_exclude_outside_rows(self, alice_client):
        html = _html(_get(alice_client, date_from="2026-02-01"))
        # Health 500 / 550 => 91%, Transport 50 / 550 => 9%.
        assert "91%" in html
        assert "9%" in html
        assert "₹500.00" in html


# ------------------------------------------------------------------ #
# Validation errors                                                   #
# ------------------------------------------------------------------ #

class TestValidation:
    @pytest.mark.parametrize(
        "params",
        [
            {"date_from": "garbage"},
            {"date_to": "garbage"},
            {"date_to": "2026-13-45"},
            {"date_from": "2026-02-30"},
            {"date_from": "01/01/2026"},
            {"date_from": "2026-01-01' OR '1'='1"},
            {"date_from": "2026-01-01; DROP TABLE expenses;--"},
        ],
    )
    def test_invalid_date_returns_200_with_error_and_unfiltered_view(
        self, alice_client, params
    ):
        resp = _get(alice_client, **params)
        html = _html(resp)
        assert resp.status_code == 200, "Invalid input must never cause an error page"
        assert "Invalid date" in html
        assert "₹1,000.00" in html, "Should fall back to unfiltered totals"
        assert _stat_value(html, "Transactions") == "5"
        assert _has_all(html, JAN_ALL + EXCLUDED_FROM_JAN)

    def test_sql_injection_attempt_does_not_damage_data(self, alice_client, tmp_db):
        _get(alice_client, date_from="2026-01-01'; DROP TABLE expenses;--")
        conn = sqlite3.connect(tmp_db)
        try:
            count = conn.execute("SELECT COUNT(*) FROM expenses").fetchone()[0]
        finally:
            conn.close()
        assert count == len(ALICE_EXPENSES)

    def test_from_after_to_shows_error_and_unfiltered_view(self, alice_client):
        resp = _get(alice_client, date_from="2026-02-01", date_to="2026-01-01")
        html = _html(resp)
        assert resp.status_code == 200
        assert "Start date must be on or before end date" in html
        assert "₹1,000.00" in html
        assert _stat_value(html, "Transactions") == "5"
        assert _has_all(html, JAN_ALL + EXCLUDED_FROM_JAN)

    def test_non_zero_padded_dates_are_normalised(self, alice_client):
        resp = _get(alice_client, date_from="2026-1-1", date_to="2026-1-31")
        html = _html(resp)
        assert resp.status_code == 200
        assert "Invalid date" not in html
        assert "\u20b9450.00" in html
        assert _stat_value(html, "Transactions") == "3"
        assert _has_all(html, JAN_ALL)
        assert not any(d in html for d in EXCLUDED_FROM_JAN)
        assert re.search(r'name="date_from"[^>]*value="2026-01-01"', html)
        assert re.search(r'name="date_to"[^>]*value="2026-01-31"', html)

    def test_valid_filter_shows_no_error_message(self, alice_client):
        html = _html(_get(alice_client, date_from="2026-01-01", date_to="2026-01-31"))
        assert "Invalid date" not in html
        assert "Start date must be" not in html


# ------------------------------------------------------------------ #
# Presets and Clear                                                   #
# ------------------------------------------------------------------ #

class TestPresets:
    @pytest.mark.parametrize(
        "label", ["This month", "Last 30 days", "Last 90 days", "This year"]
    )
    def test_preset_links_rendered(self, alice_client, label):
        assert label in _html(_get(alice_client))

    def test_preset_links_carry_date_params_ending_today(self, alice_client):
        html = _html(_get(alice_client))
        today = datetime.date.today()
        assert f"date_to={today.isoformat()}" in html
        assert f"date_from={today.replace(day=1).isoformat()}" in html
        assert f"date_from={today.replace(month=1, day=1).isoformat()}" in html
        assert f"date_from={(today - datetime.timedelta(days=29)).isoformat()}" in html
        assert f"date_from={(today - datetime.timedelta(days=89)).isoformat()}" in html

    def test_clear_link_points_to_unfiltered_profile(self, alice_client):
        html = _html(_get(alice_client, date_from="2026-01-01", date_to="2026-01-31"))
        match = re.search(r'<a[^>]*href="([^"]*)"[^>]*>\s*Clear\s*</a>', html)
        assert match, "Clear link not found"
        assert match.group(1) == "/profile"
        resp = alice_client.get(match.group(1))
        assert "₹1,000.00" in _html(resp)


# ------------------------------------------------------------------ #
# Per-user isolation                                                  #
# ------------------------------------------------------------------ #

class TestIsolation:
    def test_user_sees_only_own_expenses_within_filter(self, client, tmp_db):
        alice_id = _add_user(ALICE)
        bob_id = _add_user(BOB)
        _add_expenses(tmp_db, alice_id, ALICE_EXPENSES)
        _add_expenses(
            tmp_db,
            bob_id,
            [
                ("2026-01-10", "Shopping", 777.00, "Bob private purchase"),
                ("2026-01-20", "Shopping", 223.00, "Bob other purchase"),
            ],
        )

        _login(client, ALICE)
        html = _html(_get(client, date_from="2026-01-01", date_to="2026-01-31"))
        assert "Bob private purchase" not in html
        assert "Bob other purchase" not in html
        assert "₹450.00" in html
        assert _stat_value(html, "Transactions") == "3"
        assert "Shopping" not in html

        client.get("/logout")
        _login(client, BOB)
        html = _html(_get(client, date_from="2026-01-01", date_to="2026-01-31"))
        assert "Bob private purchase" in html
        assert "₹1,000.00" in html
        assert _stat_value(html, "Transactions") == "2"
        assert not any(d in html for d in JAN_ALL)

    def test_user_with_no_expenses_in_range_sees_empty_state_not_others_data(
        self, client, tmp_db
    ):
        alice_id = _add_user(ALICE)
        _add_user(BOB)
        _add_expenses(tmp_db, alice_id, ALICE_EXPENSES)
        _login(client, BOB)
        html = _html(_get(client, date_from="2026-01-01", date_to="2026-12-31"))
        assert "₹0.00" in html
        assert _stat_value(html, "Transactions") == "0"
        assert "Jan mid item" not in html
