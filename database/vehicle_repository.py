import sqlite3

from database.connection import get_connection


def create_vehicle(brand, model, year, engine, fuel_type, initial_odometer):
    connection = get_connection()

    try:
        connection.execute(
            """
            INSERT INTO vehicles (
                brand,
                model,
                year,
                engine,
                fuel_type,
                initial_odometer
            )
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (brand, model, year, engine, fuel_type, initial_odometer),
        )
        connection.commit()
    except sqlite3.Error:
        connection.rollback()
        raise
    finally:
        connection.close()


def consulta_vehicle(connection, vehicle_id):
    cursor = connection.execute(
        "SELECT * FROM vehicles WHERE id = ?", (vehicle_id,)
    )
    return cursor.fetchone()


def list_vehicles():
    connection = get_connection()
    try:
        cursor = connection.execute(
            """
            SELECT id, brand, model, year, engine, fuel_type, initial_odometer
            FROM vehicles
            ORDER BY id
            """
        )
        return cursor.fetchall()
    finally:
        connection.close()


def update_vehicle(
    vehicle_id,
    brand=None,
    model=None,
    year=None,
    engine=None,
    fuel_type=None,
    initial_odometer=None,
):
    connection = get_connection()

    try:
        if consulta_vehicle(connection, vehicle_id) is None:
            raise ValueError(f"Veículo com ID {vehicle_id} não encontrado")

        fields = {
            "brand": brand,
            "model": model,
            "year": year,
            "engine": engine,
            "fuel_type": fuel_type,
            "initial_odometer": initial_odometer,
        }
        updates = [f"{field} = ?" for field, value in fields.items() if value is not None]
        values = [value for value in fields.values() if value is not None]

        if not updates:
            raise ValueError("Informe pelo menos um campo para atualizar")

        values.append(vehicle_id)
        connection.execute(
            f"UPDATE vehicles SET {', '.join(updates)} WHERE id = ?", values
        )
        connection.commit()
        return consulta_vehicle(connection, vehicle_id)
    except sqlite3.Error:
        connection.rollback()
        raise
    finally:
        connection.close()


def delete_vehicle(vehicle_id):
    connection = get_connection()

    try:
        if vehicle_id is None:
            raise ValueError("O ID do veículo é obrigatório")

        if consulta_vehicle(connection, vehicle_id) is None:
            raise ValueError(f"Veículo com ID {vehicle_id} não encontrado")

        connection.execute(
            "DELETE FROM fuel_refills WHERE vehicle_id = ?", (vehicle_id,)
        )
        result = connection.execute(
            "DELETE FROM vehicles WHERE id = ?", (vehicle_id,)
        )
        connection.commit()
        return result.rowcount
    except sqlite3.Error:
        connection.rollback()
        raise
    finally:
        connection.close()
