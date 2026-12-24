import sqlite3
from pathlib import Path

DB_PATH = Path("data/car_manager.db")
DB_PATH.parent.mkdir(parents=True, exist_ok=True)

def get_connection():
    connection = sqlite3.connect(DB_PATH)
    connection.execute("PRAGMA foreign_keys = ON")
    return connection