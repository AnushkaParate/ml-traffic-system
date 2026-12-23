"""Wipe ALL stored data (users, admins, vehicles, violations, challans,
signal logs, sessions) and rebuild a fresh, empty SQLite database.

Usage (from the project folder):
    python reset_db.py
"""
import shutil
import subprocess
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parent


def main():
    if input("This permanently deletes ALL users and data. Type YES to continue: ") != "YES":
        print("Cancelled.")
        return

    for name in ("db.sqlite3", "db.sqlite3-journal"):
        f = BASE / name
        if f.exists():
            f.unlink()
            print(f"Deleted {name}")

    media = BASE / "media"
    if media.exists():
        for item in media.iterdir():
            if item.name == ".gitkeep":
                continue
            shutil.rmtree(item) if item.is_dir() else item.unlink()
        print("Cleared media/")

    subprocess.check_call([sys.executable, "manage.py", "migrate"], cwd=BASE)
    print("\nFresh SQLite database created.")


if __name__ == "__main__":
    main()