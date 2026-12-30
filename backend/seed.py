"""Create local demo accounts. No password is built into the code.

    python -m backend.seed --username admin --role admin
    python -m backend.seed --username demo --role user --history

The password is read from PAYPAUSE_SEED_PASSWORD or typed at a prompt.
"""
import argparse
import getpass
import os
import re
from datetime import datetime, timedelta, timezone

from backend.core.auth import create_user
from backend.core.config import Settings
from backend.core.db import connect, migrate
from backend.core.schemas import USERNAME_PATTERN
from backend.core.security import new_id

DEMO_HISTORY = [("asha.verma@okdemo", 350), ("milkman.raju@paybank", 420),
                ("freshmart.store@okdemo", 610), ("asha.verma@okdemo", 250),
                ("electricity.board@paybank", 900), ("milkman.raju@paybank", 420)]


def main() -> None:
    parser = argparse.ArgumentParser(description="Create a demo account")
    parser.add_argument("--username", required=True)
    parser.add_argument("--role", choices=["user", "analyst", "admin"], default="user")
    parser.add_argument("--history", action="store_true", help="add fictitious past payments")
    args = parser.parse_args()
    if not re.match(USERNAME_PATTERN, args.username):
        parser.error("username: 3-32 letters, digits, . _ -")
    password = os.environ.get("PAYPAUSE_SEED_PASSWORD") or getpass.getpass("Password: ")
    if not 8 <= len(password) <= 128:
        parser.error("password must be 8-128 characters")

    settings = Settings.from_env()
    migrate(settings.db_path)
    db = connect(settings.db_path)
    try:
        user_id = create_user(db, args.username, password, args.role)
        if args.history:
            with db:
                for day, (vpa, amount) in enumerate(DEMO_HISTORY, start=1):
                    paid = datetime.now(timezone.utc) - timedelta(days=day)
                    paid = paid.replace(hour=8, minute=0)  # early afternoon in India
                    db.execute("INSERT INTO payment_history VALUES (?, ?, ?, ?, ?, NULL)",
                               (new_id(), user_id, vpa, amount, paid.isoformat()))
    finally:
        db.close()
    print(f"Created {args.role} '{args.username.lower()}'")


if __name__ == "__main__":
    main()
