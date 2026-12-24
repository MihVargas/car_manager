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


def _create_maintenance_tables(connection):
    connection.execute(
        """
        CREATE TABLE IF NOT EXISTS maintenance_types (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            category TEXT NOT NULL,
            description TEXT,
            is_active INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0, 1)),
            UNIQUE(name, category)
        )
        """
    )
    connection.execute(
        """
        CREATE TABLE IF NOT EXISTS maintenance_records (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            vehicle_id INTEGER NOT NULL,
            maintenance_type_id INTEGER NOT NULL,
            date TEXT NOT NULL,
            odometer INTEGER NOT NULL CHECK (odometer >= 0),
            description TEXT,
            parts_cost REAL NOT NULL DEFAULT 0 CHECK (parts_cost >= 0),
            labor_cost REAL NOT NULL DEFAULT 0 CHECK (labor_cost >= 0),
            total_cost REAL NOT NULL DEFAULT 0 CHECK (total_cost >= 0),
            service_provider TEXT,
            notes TEXT,
            FOREIGN KEY (vehicle_id) REFERENCES vehicles(id) ON DELETE CASCADE,
            FOREIGN KEY (maintenance_type_id) REFERENCES maintenance_types(id)
        )
        """
    )
    connection.execute(
        """
        CREATE TABLE IF NOT EXISTS maintenance_schedules (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            vehicle_id INTEGER NOT NULL,
            maintenance_type_id INTEGER NOT NULL,
            interval_km INTEGER CHECK (interval_km IS NULL OR interval_km > 0),
            interval_months INTEGER CHECK (
                interval_months IS NULL OR interval_months > 0
            ),
            is_active INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0, 1)),
            UNIQUE(vehicle_id, maintenance_type_id),
            CHECK (interval_km IS NOT NULL OR interval_months IS NOT NULL),
            FOREIGN KEY (vehicle_id) REFERENCES vehicles(id) ON DELETE CASCADE,
            FOREIGN KEY (maintenance_type_id) REFERENCES maintenance_types(id)
        )
        """
    )
    _seed_maintenance_types(connection)


def _create_expenses_table(connection):
    connection.execute(
        """
        CREATE TABLE IF NOT EXISTS expenses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            vehicle_id INTEGER NOT NULL,
            category TEXT NOT NULL,
            description TEXT NOT NULL,
            date TEXT NOT NULL,
            amount REAL NOT NULL CHECK (amount > 0),
            notes TEXT,
            FOREIGN KEY (vehicle_id) REFERENCES vehicles(id) ON DELETE CASCADE
        )
        """
    )


def _seed_maintenance_types(connection):
    types = [
        ("Troca de óleo", "Motor", "Troca de óleo do motor"),
        ("Filtro de óleo", "Motor", "Substituição do filtro de óleo"),
        ("Correia dentada", "Motor", "Inspeção ou troca da correia dentada"),
        ("Filtro de ar", "Filtros", "Substituição do filtro de ar"),
        ("Filtro de combustível", "Filtros", "Substituição do filtro de combustível"),
        ("Filtro de cabine", "Filtros", "Substituição do filtro de cabine"),
        ("Pastilhas de freio", "Freios", "Troca de pastilhas"),
        ("Discos de freio", "Freios", "Troca de discos"),
        ("Fluido de freio", "Freios", "Troca do fluido de freio"),
        ("Amortecedores", "Suspensão", "Troca de amortecedores"),
        ("Buchas e pivôs", "Suspensão", "Revisão de buchas e pivôs"),
        ("Alinhamento", "Pneus", "Alinhamento de direção"),
        ("Balanceamento", "Pneus", "Balanceamento de rodas"),
        ("Rodízio de pneus", "Pneus", "Rodízio de pneus"),
        ("Troca de pneus", "Pneus", "Substituição de pneus"),
        ("Arrefecimento", "Arrefecimento", "Aditivo, radiador ou mangueiras"),
        ("Óleo do câmbio", "Transmissão", "Troca do óleo do câmbio"),
        ("Embreagem", "Transmissão", "Revisão ou troca da embreagem"),
        ("Bateria", "Elétrica", "Troca ou revisão da bateria"),
        ("Alternador", "Elétrica", "Revisão do alternador"),
        ("Velas", "Elétrica", "Troca de velas"),
        ("Outro", "Outros", "Serviço personalizado"),
    ]
    connection.executemany(
        """
        INSERT OR IGNORE INTO maintenance_types (name, category, description)
        VALUES (?, ?, ?)
        """, types,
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
        _create_maintenance_tables(connection)
        _create_expenses_table(connection)
        connection.commit()
    except sqlite3.Error:
        connection.rollback()
        raise
    finally:
        connection.close()


def reset_tables():
    connection = get_connection()
    try:
        connection.execute("DROP TABLE IF EXISTS maintenance_records")
        connection.execute("DROP TABLE IF EXISTS maintenance_schedules")
        connection.execute("DROP TABLE IF EXISTS maintenance_types")
        connection.execute("DROP TABLE IF EXISTS expenses")
        connection.execute("DROP TABLE IF EXISTS fuel_refills")
        connection.execute("DROP TABLE IF EXISTS vehicles")
        _create_vehicles_table(connection)
        _create_fuel_refills_table(connection)
        _create_maintenance_tables(connection)
        _create_expenses_table(connection)
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


if __name__ == "__main__":
    create_tables()
