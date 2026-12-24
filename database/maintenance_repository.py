import sqlite3

from database.connection import get_connection


def _one(connection, table, record_id):
    return connection.execute(f"SELECT * FROM {table} WHERE id = ?", (record_id,)).fetchone()


def list_maintenance_types(active_only=True):
    connection = get_connection()
    try:
        where = "WHERE is_active = 1" if active_only else ""
        return connection.execute(
            f"SELECT id, name, category, description, is_active FROM maintenance_types {where} ORDER BY category, name"
        ).fetchall()
    finally:
        connection.close()


def get_maintenance_type(type_id):
    connection = get_connection()
    try:
        return _one(connection, "maintenance_types", type_id)
    finally:
        connection.close()


def create_maintenance_type(name, category, description=None):
    if not str(name).strip() or not str(category).strip():
        raise ValueError("Nome e categoria são obrigatórios")
    connection = get_connection()
    try:
        cursor = connection.execute(
            "INSERT INTO maintenance_types (name, category, description) VALUES (?, ?, ?)",
            (name.strip(), category.strip(), (description or "").strip() or None),
        )
        connection.commit()
        return cursor.lastrowid
    except sqlite3.IntegrityError as exc:
        connection.rollback()
        raise ValueError("Já existe um tipo com esse nome e categoria") from exc
    finally:
        connection.close()


def list_maintenance_records(vehicle_id, category=None, start_date=None, end_date=None):
    connection = get_connection()
    try:
        clauses = ["r.vehicle_id = ?"]
        params = [vehicle_id]
        if category:
            clauses.append("t.category = ?")
            params.append(category)
        if start_date:
            clauses.append("r.date >= ?")
            params.append(start_date)
        if end_date:
            clauses.append("r.date <= ?")
            params.append(end_date)
        return connection.execute(
            f"""
            SELECT r.id, r.vehicle_id, r.maintenance_type_id, t.name, t.category,
                   r.date, r.odometer, r.description, r.parts_cost, r.labor_cost,
                   r.total_cost, r.service_provider, r.notes
            FROM maintenance_records r
            JOIN maintenance_types t ON t.id = r.maintenance_type_id
            WHERE {' AND '.join(clauses)}
            ORDER BY r.date DESC, r.id DESC
            """, params,
        ).fetchall()
    finally:
        connection.close()


def get_maintenance_record(record_id):
    connection = get_connection()
    try:
        return connection.execute(
            """
            SELECT r.id, r.vehicle_id, r.maintenance_type_id, t.name, t.category,
                   r.date, r.odometer, r.description, r.parts_cost, r.labor_cost,
                   r.total_cost, r.service_provider, r.notes
            FROM maintenance_records r JOIN maintenance_types t ON t.id = r.maintenance_type_id
            WHERE r.id = ?
            """, (record_id,),
        ).fetchone()
    finally:
        connection.close()


def create_maintenance_record(vehicle_id, maintenance_type_id, date, odometer,
                              description, parts_cost, labor_cost, total_cost,
                              service_provider=None, notes=None):
    connection = get_connection()
    try:
        cursor = connection.execute(
            """INSERT INTO maintenance_records
            (vehicle_id, maintenance_type_id, date, odometer, description,
             parts_cost, labor_cost, total_cost, service_provider, notes)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (vehicle_id, maintenance_type_id, date, odometer, description,
             parts_cost, labor_cost, total_cost, service_provider, notes),
        )
        connection.commit()
        return cursor.lastrowid
    except sqlite3.Error:
        connection.rollback()
        raise
    finally:
        connection.close()


def update_maintenance_record(record_id, **values):
    allowed = {"vehicle_id", "maintenance_type_id", "date", "odometer", "description",
               "parts_cost", "labor_cost", "total_cost", "service_provider", "notes"}
    updates = [(key, value) for key, value in values.items() if key in allowed and value is not None]
    if not updates:
        raise ValueError("Informe pelo menos um campo para atualizar")
    connection = get_connection()
    try:
        if _one(connection, "maintenance_records", record_id) is None:
            raise ValueError(f"Manutenção com ID {record_id} não encontrada")
        connection.execute(
            f"UPDATE maintenance_records SET {', '.join(f'{key} = ?' for key, _ in updates)} WHERE id = ?",
            [value for _, value in updates] + [record_id],
        )
        connection.commit()
        return get_maintenance_record(record_id)
    except sqlite3.Error:
        connection.rollback()
        raise
    finally:
        connection.close()


def delete_maintenance_record(record_id):
    connection = get_connection()
    try:
        result = connection.execute("DELETE FROM maintenance_records WHERE id = ?", (record_id,))
        if not result.rowcount:
            raise ValueError(f"Manutenção com ID {record_id} não encontrada")
        connection.commit()
        return result.rowcount
    except sqlite3.Error:
        connection.rollback()
        raise
    finally:
        connection.close()


def list_maintenance_schedules(vehicle_id, active_only=False):
    connection = get_connection()
    try:
        where = "AND s.is_active = 1" if active_only else ""
        return connection.execute(
            f"""SELECT s.id, s.vehicle_id, s.maintenance_type_id, t.name, t.category,
                       s.interval_km, s.interval_months, s.is_active
                FROM maintenance_schedules s JOIN maintenance_types t ON t.id = s.maintenance_type_id
                WHERE s.vehicle_id = ? {where} ORDER BY t.category, t.name""", (vehicle_id,),
        ).fetchall()
    finally:
        connection.close()


def upsert_maintenance_schedule(vehicle_id, maintenance_type_id, interval_km=None,
                                interval_months=None, is_active=True):
    if interval_km is None and interval_months is None:
        raise ValueError("Informe intervalo em quilômetros, meses ou ambos")
    connection = get_connection()
    try:
        connection.execute(
            """INSERT INTO maintenance_schedules
            (vehicle_id, maintenance_type_id, interval_km, interval_months, is_active)
            VALUES (?, ?, ?, ?, ?)
            ON CONFLICT(vehicle_id, maintenance_type_id) DO UPDATE SET
              interval_km = excluded.interval_km,
              interval_months = excluded.interval_months,
              is_active = excluded.is_active""",
            (vehicle_id, maintenance_type_id, interval_km, interval_months, int(is_active)),
        )
        connection.commit()
        return connection.execute(
            "SELECT * FROM maintenance_schedules WHERE vehicle_id = ? AND maintenance_type_id = ?",
            (vehicle_id, maintenance_type_id),
        ).fetchone()
    except sqlite3.Error:
        connection.rollback()
        raise
    finally:
        connection.close()


def delete_maintenance_schedule(schedule_id):
    connection = get_connection()
    try:
        result = connection.execute("DELETE FROM maintenance_schedules WHERE id = ?", (schedule_id,))
        connection.commit()
        return result.rowcount
    finally:
        connection.close()


def set_maintenance_schedule_active(schedule_id, is_active):
    connection = get_connection()
    try:
        result = connection.execute(
            "UPDATE maintenance_schedules SET is_active = ? WHERE id = ?",
            (int(bool(is_active)), schedule_id),
        )
        connection.commit()
        return result.rowcount
    finally:
        connection.close()


def get_vehicle_odometer(vehicle_id, exclude_maintenance_id=None):
    connection = get_connection()
    try:
        initial = connection.execute("SELECT initial_odometer FROM vehicles WHERE id = ?", (vehicle_id,)).fetchone()
        if initial is None:
            raise ValueError(f"Veículo com ID {vehicle_id} não encontrado")
        values = [initial[0]]
        refill = connection.execute("SELECT MAX(odometer) FROM fuel_refills WHERE vehicle_id = ?", (vehicle_id,)).fetchone()[0]
        if refill is not None:
            values.append(refill)
        query = "SELECT MAX(odometer) FROM maintenance_records WHERE vehicle_id = ?"
        params = [vehicle_id]
        if exclude_maintenance_id is not None:
            query += " AND id != ?"
            params.append(exclude_maintenance_id)
        maintenance = connection.execute(query, params).fetchone()[0]
        if maintenance is not None:
            values.append(maintenance)
        return max(values)
    finally:
        connection.close()


def get_vehicle_initial_odometer(vehicle_id):
    connection = get_connection()
    try:
        result = connection.execute(
            "SELECT initial_odometer FROM vehicles WHERE id = ?", (vehicle_id,)
        ).fetchone()
        if result is None:
            raise ValueError(f"Veículo com ID {vehicle_id} não encontrado")
        return result[0]
    finally:
        connection.close()


# Compatibility aliases for callers that prefer shorter names.
list_types = list_maintenance_types
list_records = list_maintenance_records
list_schedules = list_maintenance_schedules
