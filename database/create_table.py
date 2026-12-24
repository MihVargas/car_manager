import sqlite3

from database.connection import get_connection


def _create_vehicles_table(connection):
    connection.execute(
        """
        CREATE TABLE IF NOT EXISTS vehicles (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            brand TEXT NOT NULL,
            model TEXT NOT NULL,
            year INTEGER NOT NULL,
            engine TEXT,
            fuel_type TEXT NOT NULL,
            initial_odometer INTEGER NOT NULL
        )
        """
    )

def _create_fuel_refills_table(connection):
    connection.execute(
        """
        CREATE TABLE IF NOT EXISTS fuel_refills (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            vehicle_id INTEGER NOT NULL,
            date TEXT NOT NULL,
            fuel_type TEXT NOT NULL,
            liters REAL NOT NULL CHECK (liters > 0),
            price_per_liter REAL NOT NULL CHECK (price_per_liter > 0),
            total_amount REAL NOT NULL CHECK (total_amount > 0),
            odometer INTEGER NOT NULL CHECK (odometer >= 0),
            full_tank INTEGER NOT NULL CHECK (full_tank IN (0, 1)),
            FOREIGN KEY (vehicle_id) REFERENCES vehicles(id) ON DELETE CASCADE
        )
        """
    )


def _ensure_fuel_refills_cascade(connection):
    foreign_keys = connection.execute(
        "PRAGMA foreign_key_list(fuel_refills)"
    ).fetchall()
    has_cascade = any(
        foreign_key[2] == "vehicles"
        and foreign_key[3] == "vehicle_id"
        and foreign_key[4] == "id"
        and foreign_key[6].upper() == "CASCADE"
        for foreign_key in foreign_keys
    )
    if has_cascade:
        return

    connection.execute(
        """
        CREATE TABLE fuel_refills_new (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            vehicle_id INTEGER NOT NULL,
            date TEXT NOT NULL,
            fuel_type TEXT NOT NULL,
            liters REAL NOT NULL CHECK (liters > 0),
            price_per_liter REAL NOT NULL CHECK (price_per_liter > 0),
            total_amount REAL NOT NULL CHECK (total_amount > 0),
            odometer INTEGER NOT NULL CHECK (odometer >= 0),
            full_tank INTEGER NOT NULL CHECK (full_tank IN (0, 1)),
            FOREIGN KEY (vehicle_id) REFERENCES vehicles(id) ON DELETE CASCADE
        )
        """
    )
    connection.execute(
        """
        INSERT INTO fuel_refills_new (
            id, vehicle_id, date, fuel_type, liters, price_per_liter,
            total_amount, odometer, full_tank
        )
        SELECT
            id, vehicle_id, date, fuel_type, liters, price_per_liter,
            total_amount, odometer, full_tank
        FROM fuel_refills
        """
    )
    connection.execute("DROP TABLE fuel_refills")
    connection.execute("ALTER TABLE fuel_refills_new RENAME TO fuel_refills")

def create_tables():
    connection = get_connection()
    try:
        _create_vehicles_table(connection)
        _create_fuel_refills_table(connection)
        _ensure_fuel_refills_cascade(connection)
        connection.commit()
    except sqlite3.Error:
        connection.rollback()
        raise
    finally:
        connection.close()


def reset_tables():
    connection = get_connection()
    try:
        connection.execute("DROP TABLE IF EXISTS fuel_refills")
        connection.execute("DROP TABLE IF EXISTS vehicles")
        _create_vehicles_table(connection)
        _create_fuel_refills_table(connection)
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


if __name__ == "__main__":
    create_tables()
