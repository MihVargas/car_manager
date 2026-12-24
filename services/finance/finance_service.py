from collections import defaultdict

from database.connection import get_connection


def _conditions(date_column, start_date=None, end_date=None):
    clauses = []
    params = []
    if start_date:
        clauses.append(f"{date_column} >= ?")
        params.append(start_date)
    if end_date:
        clauses.append(f"{date_column} <= ?")
        params.append(end_date)
    return clauses, params


def _load_movements(vehicle_id, start_date=None, end_date=None):
    fuel_clauses, fuel_params = _conditions("date", start_date, end_date)
    maintenance_clauses, maintenance_params = _conditions("r.date", start_date, end_date)
    expense_clauses, expense_params = _conditions("date", start_date, end_date)
    fuel_where = " AND ".join(["vehicle_id = ?", *fuel_clauses])
    maintenance_where = " AND ".join(["r.vehicle_id = ?", *maintenance_clauses])
    expense_where = " AND ".join(["vehicle_id = ?", *expense_clauses])

    connection = get_connection()
    try:
        fuel_rows = connection.execute(
            f"SELECT id, date, fuel_type, total_amount FROM fuel_refills "
            f"WHERE {fuel_where} ORDER BY date DESC, id DESC",
            [vehicle_id, *fuel_params],
        ).fetchall()
        maintenance_rows = connection.execute(
            f"""SELECT r.id, r.date, r.description, t.name, t.category, r.total_cost
            FROM maintenance_records r
            JOIN maintenance_types t ON t.id = r.maintenance_type_id
            WHERE {maintenance_where}
            ORDER BY r.date DESC, r.id DESC""",
            [vehicle_id, *maintenance_params],
        ).fetchall()
        expense_rows = connection.execute(
            f"SELECT id, date, description, category, amount, notes FROM expenses "
            f"WHERE {expense_where} ORDER BY date DESC, id DESC",
            [vehicle_id, *expense_params],
        ).fetchall()
    finally:
        connection.close()

    movements = [
        {
            "id": row[0], "origin": "fuel", "date": row[1],
            "description": row[2], "category": "Combustível",
            "amount": float(row[3]), "editable": False,
        }
        for row in fuel_rows
    ]
    movements.extend(
        {
            "id": row[0], "origin": "maintenance", "date": row[1],
            "description": row[2] or row[3], "category": row[4],
            "amount": float(row[5]), "editable": False,
        }
        for row in maintenance_rows
    )
    movements.extend(
        {
            "id": row[0], "origin": "expense", "date": row[1],
            "description": row[2], "category": row[3],
            "amount": float(row[4]), "notes": row[5], "editable": True,
        }
        for row in expense_rows
    )
    return sorted(movements, key=lambda item: (item["date"], item["id"]), reverse=True)


def get_financial_movements(vehicle_id, start_date=None, end_date=None, origin=None, category=None):
    movements = _load_movements(vehicle_id, start_date, end_date)
    if origin:
        movements = [item for item in movements if item["origin"] == origin]
    if category:
        movements = [item for item in movements if item["category"] == category]
    return movements


def _distance_for_period(vehicle_id, start_date=None, end_date=None):
    clauses, params = _conditions("record_date", start_date, end_date)
    connection = get_connection()
    try:
        rows = connection.execute(
            """
            SELECT date AS record_date, odometer, id, 'fuel' AS source
            FROM fuel_refills WHERE vehicle_id = ?
            UNION ALL
            SELECT date AS record_date, odometer, id, 'maintenance' AS source
            FROM maintenance_records WHERE vehicle_id = ?
            ORDER BY record_date, id, source
            """,
            (vehicle_id, vehicle_id),
        ).fetchall()
    finally:
        connection.close()
    if not rows:
        return None
    if start_date:
        previous_rows = [row for row in rows if row[0] < start_date]
        period_rows = [row for row in rows if row[0] >= start_date and (not end_date or row[0] <= end_date)]
        highest_odometer = max((row[1] for row in previous_rows), default=None)
    else:
        period_rows = [row for row in rows if not end_date or row[0] <= end_date]
        highest_odometer = None
    if highest_odometer is None and period_rows:
        highest_odometer = period_rows[0][1]

    distance = 0
    valid_segments = 0
    for row in period_rows:
        current_date, current_odometer = row[0], row[1]
        if current_odometer > highest_odometer:
            distance += current_odometer - highest_odometer
            valid_segments += 1
            highest_odometer = current_odometer
    return distance if valid_segments else None


def get_financial_summary(vehicle_id, start_date=None, end_date=None):
    movements = _load_movements(vehicle_id, start_date, end_date)
    totals = defaultdict(float)
    for movement in movements:
        if movement["origin"] == "fuel":
            totals["fuel"] += movement["amount"]
        elif movement["origin"] == "maintenance":
            totals["maintenance"] += movement["amount"]
        else:
            totals["additional"] += movement["amount"]
    total = sum(totals.values())
    months = {movement["date"][:7] for movement in movements}
    distance = _distance_for_period(vehicle_id, start_date, end_date)
    operational = totals["fuel"] + totals["maintenance"]
    return {
        "total": total,
        "fuel_total": totals["fuel"],
        "maintenance_total": totals["maintenance"],
        "additional_total": totals["additional"],
        "monthly_average": total / len(months) if months else None,
        "distance_km": distance,
        "total_cost_per_km": total / distance if distance else None,
        "operational_cost_per_km": operational / distance if distance else None,
    }


def get_monthly_totals(vehicle_id, start_date=None, end_date=None):
    totals = defaultdict(float)
    for movement in _load_movements(vehicle_id, start_date, end_date):
        totals[movement["date"][:7]] += movement["amount"]
    return [{"month": month, "total": totals[month]} for month in sorted(totals)]


def get_category_totals(vehicle_id, start_date=None, end_date=None):
    totals = defaultdict(float)
    for movement in _load_movements(vehicle_id, start_date, end_date):
        totals[movement["category"]] += movement["amount"]
    return [
        {"category": category, "total": totals[category]}
        for category in sorted(totals)
    ]


def compare_periods(vehicle_id, first_period, second_period):
    return {
        "first": get_financial_summary(vehicle_id, *first_period),
        "second": get_financial_summary(vehicle_id, *second_period),
    }
