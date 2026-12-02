import os
import random
import sys
from datetime import datetime

PROJECT_ROOT = "/Users/kaushiksarkar/Practice/ClaudeCodeProjects/expense-tracker"
sys.path.insert(0, PROJECT_ROOT)

from werkzeug.security import generate_password_hash  # noqa: E402

from database.db import get_db, init_db  # noqa: E402

FIRST_NAMES = [
    # North
    "Aarav", "Vivek", "Rohit", "Amit", "Manish", "Gaurav", "Priya", "Neha", "Anjali", "Pooja",
    # South
    "Arjun", "Karthik", "Suresh", "Venkat", "Ravi", "Lakshmi", "Meera", "Divya", "Anitha", "Shreya",
    # East
    "Subhajit", "Debashish", "Rahul", "Soumya", "Arnab", "Ritika", "Moumita", "Sneha", "Tanmoy", "Ishita",
    # West
    "Nikhil", "Kunal", "Harsh", "Yash", "Jay", "Dhruv", "Mitesh", "Sonal", "Ketan", "Kavya",
]

LAST_NAMES = [
    # North
    "Sharma", "Verma", "Gupta", "Mishra", "Tiwari", "Chauhan", "Yadav", "Singh", "Kapoor", "Malhotra",
    # South
    "Iyer", "Reddy", "Nair", "Menon", "Pillai", "Rao", "Naidu", "Krishnan", "Murthy", "Hegde",
    # East
    "Banerjee", "Chatterjee", "Mukherjee", "Ghosh", "Das", "Roy", "Sen", "Bose", "Dutta", "Saha",
    # West
    "Patel", "Shah", "Desai", "Joshi", "Mehta", "Pandya", "Kulkarni", "Deshpande", "Modi", "Thakkar",
]

PASSWORD = "password123"


def generate_candidate():
    first = random.choice(FIRST_NAMES)
    last = random.choice(LAST_NAMES)
    suffix = random.randint(10, 999)
    name = f"{first} {last}"
    email = f"{first.lower()}.{last.lower()}{suffix}@gmail.com"
    return name, email


def main():
    init_db()
    conn = get_db()
    try:
        while True:
            name, email = generate_candidate()
            exists = conn.execute(
                "SELECT 1 FROM users WHERE email = ?", (email,)
            ).fetchone()
            if not exists:
                break

        created_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        cursor = conn.execute(
            "INSERT INTO users (name, email, password_hash, created_at) "
            "VALUES (?, ?, ?, ?)",
            (name, email, generate_password_hash(PASSWORD), created_at),
        )
        conn.commit()
        user_id = cursor.lastrowid
    finally:
        conn.close()

    print(f"id: {user_id}")
    print(f"name: {name}")
    print(f"email: {email}")


if __name__ == "__main__":
    main()