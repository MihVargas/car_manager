
from database.connection import get_connection
import sqlite3


def create_refill(
    vehicle_id,
    date,
    fuel_type,
    liters,
    price_per_liter,
    total_amount,
    odometer,
    full_tank
):
    connection = get_connection()

    try:
        connection.execute(
            """
            INSERT INTO fuel_refills (
                vehicle_id,
                date,
                fuel_type,
                liters,
                price_per_liter,
                total_amount,
                odometer,
                full_tank
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                vehicle_id,
                date,
                fuel_type,
                liters,
                price_per_liter,
                total_amount,
                odometer,
                full_tank
            ),
        )
        connection.commit()

    except sqlite3.Error:
        connection.rollback()
        raise

    finally:
        connection.close()


def list_refills(vehicle_id):
    connection = get_connection()

    try:
        cursor = connection.execute(
            """
            SELECT *
            FROM fuel_refills
            WHERE vehicle_id = ?
            ORDER BY date DESC
            """,
            (vehicle_id,)
        )

        return cursor.fetchall()

    finally:
        connection.close()


def _get_refill(connection, refill_id):
    cursor = connection.execute(
        """
        SELECT *
        FROM fuel_refills
        WHERE id = ?
        """,
        (refill_id,)
    )

    return cursor.fetchone()


def get_refill(refill_id):
    connection = get_connection()

    try:
        return _get_refill(connection, refill_id)

    finally:
        connection.close()


def update_refill(
    refill_id,
    vehicle_id=None,
    date=None,
    fuel_type=None,
    liters=None,
    price_per_liter=None,
    total_amount=None,
    odometer=None,
    full_tank=None,
):
    connection = get_connection()

    try:
        if _get_refill(connection, refill_id) is None:
            raise ValueError(
                f"Abastecimento com ID {refill_id} não encontrado"
            )

        fields = {
            "vehicle_id": vehicle_id,
            "date": date,
            "fuel_type": fuel_type,
            "liters": liters,
            "price_per_liter": price_per_liter,
            "total_amount": total_amount,
            "odometer": odometer,
            "full_tank": full_tank,
        }

        updates = [
            f"{field} = ?"
            for field, value in fields.items()
            if value is not None
        ]

        values = [
            value
            for value in fields.values()
            if value is not None
        ]

        if not updates:
            raise ValueError(
                "Informe pelo menos um campo para atualizar"
            )

        values.append(refill_id)

        connection.execute(
            f"""
            UPDATE fuel_refills
            SET {', '.join(updates)}
            WHERE id = ?
            """,
            values
        )

        connection.commit()

        return _get_refill(connection, refill_id)

    except sqlite3.Error:
        connection.rollback()
        raise

    finally:
        connection.close()


def delete_refill(refill_id):
    connection = get_connection()

    try:
        if refill_id is None:
            raise ValueError(
                "O ID do abastecimento é obrigatório"
            )

        if _get_refill(connection, refill_id) is None:
            raise ValueError(
                f"Abastecimento com ID {refill_id} não encontrado"
            )

        result = connection.execute(
            """
            DELETE FROM fuel_refills
            WHERE id = ?
            """,
            (refill_id,)
        )

        connection.commit()

        return result.rowcount

    except sqlite3.Error:
        connection.rollback()
        raise

    finally:
        connection.close()


def calculate_consumption(vehicle_id):
    connection = get_connection()

    try:
        cursor = connection.execute(
            """
            WITH range_abastecimento AS (
                SELECT
                    vehicle_id,
                    fuel_type,
                    id AS id_inicio,
                    LEAD(id) OVER (
                        PARTITION BY vehicle_id
                        ORDER BY odometer, id
                    ) AS id_fim,
                    odometer AS odometer_inicio,
                    LEAD(odometer) OVER (
                        PARTITION BY vehicle_id
                        ORDER BY odometer, id
                    ) AS odometer_fim
                FROM fuel_refills
                WHERE full_tank = 1
                AND vehicle_id = ?
            ),
            periodos_validos AS (
                SELECT r.*
                FROM range_abastecimento r
                WHERE r.id_fim IS NOT NULL
                -- Verifica se não houve troca de combustível
                AND NOT EXISTS (
                    SELECT 1
                    FROM fuel_refills fr
                    WHERE fr.vehicle_id = r.vehicle_id
                        AND fr.fuel_type != r.fuel_type
                        AND (
                            fr.odometer > r.odometer_inicio
                            OR (fr.odometer = r.odometer_inicio
                                AND fr.id > r.id_inicio)
                        )
                        AND (
                            fr.odometer < r.odometer_fim
                            OR (fr.odometer = r.odometer_fim
                                AND fr.id <= r.id_fim)
                        )
                )
            )
            SELECT
                r.vehicle_id,
                r.fuel_type,
                r.id_inicio,
                r.id_fim,
                SUM(fr.liters) AS total_liters,
                SUM(fr.total_amount) AS total_cost,
                r.odometer_fim - r.odometer_inicio AS distancia_percorrida,
                1.0 * (r.odometer_fim - r.odometer_inicio)
                    / NULLIF(SUM(fr.liters), 0) AS consumo_medio,
                1.0 * SUM(fr.total_amount)
                    / NULLIF(r.odometer_fim - r.odometer_inicio, 0) AS custo_por_km
            FROM periodos_validos r
            JOIN fuel_refills fr
                ON fr.vehicle_id = r.vehicle_id
            WHERE (
                    fr.odometer > r.odometer_inicio
                    OR (fr.odometer = r.odometer_inicio
                        AND fr.id > r.id_inicio)
                )
            AND (
                    fr.odometer < r.odometer_fim
                    OR (fr.odometer = r.odometer_fim
                        AND fr.id <= r.id_fim)
                )
            GROUP BY
                r.vehicle_id,
                r.fuel_type,
                r.id_inicio,
                r.id_fim,
                r.odometer_inicio,
                r.odometer_fim
            ORDER BY r.vehicle_id, r.id_inicio;
            """,
            (vehicle_id,)
        )

        return cursor.fetchall()

    finally:
        connection.close()


def calculate_historical_consumption(intervals) -> float | None:
    if not intervals:
        return None

    total_liters = sum(interval[4] for interval in intervals)
    if total_liters == 0:
        return None

    total_distance = sum(interval[6] for interval in intervals)
    return total_distance / total_liters


def calculate_historical_consumption_by_fuel(intervals):
    grouped = {}

    for interval in intervals:
        fuel_type = interval[1]
        liters = interval[4] or 0
        total_cost = interval[5] or 0
        distance = interval[6] or 0

        if liters <= 0 or distance <= 0:
            continue

        bucket = grouped.setdefault(
            fuel_type,
            {"total_liters": 0, "total_distance": 0, "total_cost": 0},
        )
        bucket["total_liters"] += liters
        bucket["total_distance"] += distance
        bucket["total_cost"] += total_cost

    for bucket in grouped.values():
        bucket["consumption_km_l"] = (
            bucket["total_distance"] / bucket["total_liters"]
        )
        bucket["cost_per_km"] = (
            bucket["total_cost"] / bucket["total_distance"]
        )

    return grouped


def compare_fuel_prices(historical_by_fuel, current_prices):
    comparisons = {}

    for fuel_type, history in historical_by_fuel.items():
        current_price = current_prices.get(fuel_type)
        consumption = history["consumption_km_l"]
        if current_price is None or current_price <= 0 or consumption <= 0:
            continue

        comparisons[fuel_type] = {
            "current_price": current_price,
            "historical_consumption_km_l": consumption,
            "projected_cost_per_km": current_price / consumption,
        }

    if len(comparisons) < 2:
        return None

    recommended_fuel = min(
        comparisons,
        key=lambda fuel: comparisons[fuel]["projected_cost_per_km"],
    )
    recommended = comparisons[recommended_fuel]
    break_even = {}

    for fuel_type, comparison in comparisons.items():
        if fuel_type == recommended_fuel:
            continue

        minimum_price = (
            recommended["current_price"]
            * comparison["historical_consumption_km_l"]
            / recommended["historical_consumption_km_l"]
        )
        break_even[fuel_type] = {
            "minimum_price": minimum_price,
            "minimum_difference": (
                minimum_price - recommended["current_price"]
            ),
        }

    return {
        "recommended_fuel": recommended_fuel,
        "comparisons": comparisons,
        "break_even": break_even,
    }


if __name__ == "__main__":
    consumos = calculate_consumption(2)

    for consumo in consumos:
        print(consumo)
