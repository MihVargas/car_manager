from calendar import monthrange
from datetime import date


NEAR_KM = 1000
NEAR_DAYS = 30


def add_months(value, months):
    month_index = value.month - 1 + months
    year = value.year + month_index // 12
    month = month_index % 12 + 1
    return value.replace(year=year, month=month, day=min(value.day, monthrange(year, month)[1]))


def calculate_due(last_date, last_odometer, interval_km=None, interval_months=None):
    due_odometer = last_odometer + interval_km if interval_km is not None else None
    due_date = add_months(last_date, interval_months) if interval_months is not None else None
    return {"due_odometer": due_odometer, "due_date": due_date}


def calculate_status(current_odometer, today, due_odometer=None, due_date=None):
    if due_odometer is None and due_date is None:
        return "Sem histórico"
    overdue_km = due_odometer is not None and current_odometer >= due_odometer
    overdue_date = due_date is not None and today >= due_date
    if overdue_km or overdue_date:
        return "Atrasada"
    near_km = due_odometer is not None and due_odometer - current_odometer <= NEAR_KM
    near_date = due_date is not None and (due_date - today).days <= NEAR_DAYS
    return "Próxima" if near_km or near_date else "Em dia"


def calculate_schedule_status(schedule, last_record, current_odometer, today=None):
    today = today or date.today()
    if not last_record:
        return {
            "due_odometer": None, "due_date": None, "remaining_km": None,
            "remaining_days": None, "status": "Sem histórico",
        }
    last_date = date.fromisoformat(last_record[5])
    due = calculate_due(last_date, last_record[6], schedule[5], schedule[6])
    return {
        "due_odometer": due["due_odometer"],
        "due_date": due["due_date"],
        "remaining_km": (due["due_odometer"] - current_odometer) if due["due_odometer"] is not None else None,
        "remaining_days": (due["due_date"] - today).days if due["due_date"] is not None else None,
        "status": calculate_status(current_odometer, today, due["due_odometer"], due["due_date"]),
    }


def format_due(due_odometer=None, due_date=None):
    values = []
    if due_odometer is not None:
        values.append(f"{due_odometer:,}".replace(",", ".") + " km")
    if due_date is not None:
        values.append(due_date.strftime("%d/%m/%Y"))
    return " ou ".join(values) or "—"
