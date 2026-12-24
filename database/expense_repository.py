import sqlite3

from database.connection import get_connection


DEFAULT_CATEGORIES = (
    "Documentação",
    "Seguro",
    "Multas",
    "Estacionamento",
    "Pedágios",
    "Lavagem",
    "Outros",
)


def _validate_expense(category, description, date, amount):
    if not str(category or "").strip():
        raise ValueError("A categoria é obrigatória")
    if not str(description or "").strip():
        raise ValueError("A descrição é obrigatória")
    if not str(date or "").strip():
        raise ValueError("A data é obrigatória")
    try:
        numeric_amount = float(amount)
    except (TypeError, ValueError) as exc:
        raise ValueError("O valor deve ser maior que zero") from exc
    if numeric_amount <= 0:
        raise ValueError("O valor deve ser maior que zero")
    return numeric_amount


def _row_to_dict(row):
    if row is None:
        return None
    return {
        "id": row[0],
        "vehicle_id": row[1],
        "category": row[2],
        "description": row[3],
        "date": row[4],
        "amount": float(row[5]),
        "notes": row[6],
    }


def _vehicle_exists(connection, vehicle_id):
    return connection.execute(
        "SELECT 1 FROM vehicles WHERE id = ?", (vehicle_id,)
    ).fetchone() is not None


def create_expense(vehicle_id, category, description, date, amount, notes=None):
    numeric_amount = _validate_expense(category, description, date, amount)
    connection = get_connection()
    try:
        if not _vehicle_exists(connection, vehicle_id):
            raise ValueError(f"Veículo com ID {vehicle_id} não encontrado")
        cursor = connection.execute(
            """
            INSERT INTO expenses (vehicle_id, category, description, date, amount, notes)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                vehicle_id,
                str(category).strip(),
                str(description).strip(),
                str(date).strip(),
                numeric_amount,
                str(notes).strip() if notes else None,
            ),
        )
        connection.commit()
        return cursor.lastrowid
    except sqlite3.Error:
        connection.rollback()
        raise
    finally:
        connection.close()


def get_expense(expense_id):
    connection = get_connection()
    try:
        row = connection.execute(
            "SELECT id, vehicle_id, category, description, date, amount, notes "
            "FROM expenses WHERE id = ?", (expense_id,)
        ).fetchone()
        return _row_to_dict(row)
    finally:
        connection.close()


def list_expenses(vehicle_id, category=None, start_date=None, end_date=None):
    clauses = ["vehicle_id = ?"]
    params = [vehicle_id]
    if category:
        clauses.append("category = ?")
        params.append(category)
    if start_date:
        clauses.append("date >= ?")
        params.append(start_date)
    if end_date:
        clauses.append("date <= ?")
        params.append(end_date)
    connection = get_connection()
    try:
        rows = connection.execute(
            "SELECT id, vehicle_id, category, description, date, amount, notes "
            f"FROM expenses WHERE {' AND '.join(clauses)} ORDER BY date DESC, id DESC",
            params,
        ).fetchall()
        return [_row_to_dict(row) for row in rows]
    finally:
        connection.close()


def update_expense(expense_id, **values):
    allowed = {"vehicle_id", "category", "description", "date", "amount", "notes"}
    updates = {key: value for key, value in values.items() if key in allowed}
    if not updates:
        raise ValueError("Informe pelo menos um campo para atualizar")

    current = get_expense(expense_id)
    if current is None:
        raise ValueError(f"Despesa com ID {expense_id} não encontrada")
    category = updates.get("category", current["category"])
    description = updates.get("description", current["description"])
    date = updates.get("date", current["date"])
    amount = updates.get("amount", current["amount"])
    numeric_amount = _validate_expense(category, description, date, amount)
    updates.update({
        "category": str(category).strip(),
        "description": str(description).strip(),
        "date": str(date).strip(),
        "amount": numeric_amount,
    })
    if "notes" in updates:
        updates["notes"] = str(updates["notes"]).strip() if updates["notes"] else None

    connection = get_connection()
    try:
        if "vehicle_id" in updates and not _vehicle_exists(connection, updates["vehicle_id"]):
            raise ValueError(f"Veículo com ID {updates['vehicle_id']} não encontrado")
        fields = list(updates)
        connection.execute(
            f"UPDATE expenses SET {', '.join(f'{field} = ?' for field in fields)} WHERE id = ?",
            [updates[field] for field in fields] + [expense_id],
        )
        connection.commit()
    except sqlite3.Error:
        connection.rollback()
        raise
    finally:
        connection.close()
    return get_expense(expense_id)


def delete_expense(expense_id):
    connection = get_connection()
    try:
        result = connection.execute("DELETE FROM expenses WHERE id = ?", (expense_id,))
        if not result.rowcount:
            raise ValueError(f"Despesa com ID {expense_id} não encontrada")
        connection.commit()
        return result.rowcount
    except sqlite3.Error:
        connection.rollback()
        raise
    finally:
        connection.close()


def list_expense_categories():
    connection = get_connection()
    try:
        rows = connection.execute("SELECT DISTINCT category FROM expenses").fetchall()
        return sorted({*DEFAULT_CATEGORIES, *(row[0] for row in rows)})
    finally:
        connection.close()
