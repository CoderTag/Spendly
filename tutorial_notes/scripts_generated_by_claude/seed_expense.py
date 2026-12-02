import random
import sys
from datetime import date, timedelta

PROJECT_ROOT = "/Users/kaushiksarkar/Practice/ClaudeCodeProjects/expense-tracker"
sys.path.insert(0, PROJECT_ROOT)

from database.db import get_db, init_db  # noqa: E402

USAGE = (
    "Usage: /seed-expense <user_id> <count> <months>\n"
    "Example: /seed-expense 1 50 6"
)

# category -> (weight, (min_amount, max_amount), descriptions)
CATEGORIES = {
    "Food": (28, (50, 800), [
        "Groceries from D-Mart", "Lunch at office canteen", "Swiggy order - biryani",
        "Zomato dinner", "Vegetables and fruits", "Chai and samosa", "Milk and bread",
        "Dosa breakfast", "Pizza night", "Sweets from Haldiram's",
    ]),
    "Transport": (18, (20, 500), [
        "Metro card recharge", "Ola cab to airport", "Uber ride home", "Auto fare",
        "Petrol for bike", "Bus pass", "Rapido bike taxi", "Toll charges",
        "Parking fee", "Train ticket",
    ]),
    "Bills": (14, (200, 3000), [
        "Electricity bill", "Mobile recharge - Jio", "Broadband bill - Airtel",
        "Water bill", "Society maintenance", "Gas cylinder refill", "DTH recharge",
        "House rent share", "Credit card bill payment",
    ]),
    "Shopping": (12, (200, 5000), [
        "Clothes from Myntra", "Amazon order", "Shoes from Bata", "Flipkart sale purchase",
        "Kitchen utensils", "Diwali shopping", "Lifestyle store purchase", "Books",
    ]),
    "Other": (10, (50, 1000), [
        "Gift for friend", "Donation", "Stationery", "Laundry", "Salon visit",
        "Repair charges", "Miscellaneous", "Courier charges",
    ]),
    "Health": (9, (100, 2000), [
        "Pharmacy - medicines", "Doctor consultation", "Apollo lab tests",
        "Dental checkup", "Eye checkup and glasses", "Vitamin supplements",
    ]),
    "Entertainment": (9, (100, 1500), [
        "Movie tickets - PVR", "Netflix subscription", "Spotify premium",
        "Concert tickets", "Bowling with friends", "Gaming top-up", "IPL match tickets",
    ]),
}


def parse_args(argv):
    if len(argv) != 3:
        raise ValueError(USAGE)
    try:
        user_id, count, months = (int(a) for a in argv)
    except ValueError:
        raise ValueError(USAGE)
    if count <= 0 or months <= 0:
        raise ValueError(USAGE)
    return user_id, count, months


def random_category():
    names = list(CATEGORIES)
    weights = [CATEGORIES[n][0] for n in names]
    return random.choices(names, weights=weights, k=1)[0]


def build_row(user_id, today, days_back):
    category = random_category()
    _, (low, high), descriptions = CATEGORIES[category]
    amount = round(random.uniform(low, high), 2)
    expense_date = today - timedelta(days=random.randint(0, days_back))
    return (
        user_id,
        amount,
        category,
        expense_date.isoformat(),
        random.choice(descriptions),
    )


def main():
    try:
        user_id, count, months = parse_args(sys.argv[1:])
    except ValueError as e:
        print(e)
        sys.exit(1)

    init_db()
    conn = get_db()
    try:
        # Step 2: verify user exists
        user = conn.execute(
            "SELECT id FROM users WHERE id = ?", (user_id,)
        ).fetchone()
        if user is None:
            print(f"No user found with id {user_id}.")
            sys.exit(1)

        # Step 3: generate and insert in a single transaction
        today = date.today()
        days_back = months * 30
        rows = [build_row(user_id, today, days_back) for _ in range(count)]
        try:
            conn.executemany(
                "INSERT INTO expenses (user_id, amount, category, date, description) "
                "VALUES (?, ?, ?, ?, ?)",
                rows,
            )
            conn.commit()
        except Exception:
            conn.rollback()
            raise
    finally:
        conn.close()

    # Step 4: confirm
    dates = sorted(r[3] for r in rows)
    print(f"Inserted {len(rows)} expenses for user {user_id}.")
    print(f"Date range: {dates[0]} to {dates[-1]}")
    print("Sample of 5 records:")
    for r in rows[:5]:
        print(f"  date={r[3]}  category={r[2]:<13} amount=₹{r[1]:<9.2f} description={r[4]}")


if __name__ == "__main__":
    main()
