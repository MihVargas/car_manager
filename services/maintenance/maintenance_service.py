from datetime import date

from database.maintenance_repository import (
    create_maintenance_record, get_vehicle_initial_odometer, get_vehicle_odometer,
    list_maintenance_records, list_maintenance_schedules,
    update_maintenance_record,
)


def _money(value, field):
    try:
        value = float(value or 0)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{field} deve ser um número válido") from exc
    if value < 0:
        raise ValueError(f"{field} não pode ser negativo")
    return value


def validate_record(vehicle_id, maintenance_type_id, service_date, odometer,
                    parts_cost=0, labor_cost=0, total_cost=None,
                    exclude_record_id=None):
    if not vehicle_id or not maintenance_type_id:
        raise ValueError("Veículo e tipo de manutenção são obrigatórios")
    if not isinstance(service_date, date):
        try:
            service_date = date.fromisoformat(str(service_date))
        except ValueError as exc:
            raise ValueError("Informe uma data válida") from exc
    try:
        odometer = int(odometer)
    except (TypeError, ValueError) as exc:
        raise ValueError("A quilometragem deve ser um número inteiro") from exc
    if odometer < 0:
        raise ValueError("A quilometragem não pode ser negativa")
    parts_cost = _money(parts_cost, "O valor das peças")
    labor_cost = _money(labor_cost, "O valor da mão de obra")
    calculated = parts_cost + labor_cost
    if total_cost is None:
        total_cost = calculated
    else:
        total_cost = _money(total_cost, "O valor total")
    # Serviços podem ser lançados retroativamente para que o último serviço
    # conhecido seja usado no cálculo do próximo vencimento. O limite mínimo
    # continua sendo a quilometragem inicial cadastrada para o veículo.
    initial_odometer = get_vehicle_initial_odometer(vehicle_id)
    if odometer < initial_odometer:
        raise ValueError(
            f"A quilometragem deve ser igual ou maior que {initial_odometer:,} km".replace(",", ".")
        )
    return service_date.isoformat(), odometer, parts_cost, labor_cost, total_cost


def save_maintenance(vehicle_id, maintenance_type_id, service_date, odometer,
                     description="", parts_cost=0, labor_cost=0, total_cost=None,
                     service_provider="", notes="", record_id=None):
    date_value, odometer, parts, labor, total = validate_record(
        vehicle_id, maintenance_type_id, service_date, odometer, parts_cost,
        labor_cost, total_cost, record_id,
    )
    values = dict(vehicle_id=vehicle_id, maintenance_type_id=maintenance_type_id,
                  date=date_value, odometer=odometer, description=description.strip() or None,
                  parts_cost=parts, labor_cost=labor, total_cost=total,
                  service_provider=service_provider.strip() or None, notes=notes.strip() or None)
    return update_maintenance_record(record_id, **values) if record_id else create_maintenance_record(**values)


def get_schedule_overview(vehicle_id, today=None):
    from database.maintenance_repository import get_maintenance_record
    from services.maintenance.maintenance_calculator import calculate_schedule_status
    records = list_maintenance_records(vehicle_id)
    schedules = list_maintenance_schedules(vehicle_id, active_only=False)
    current = get_vehicle_odometer(vehicle_id)
    result = []
    for schedule in schedules:
        last = next((record for record in records if record[2] == schedule[2]), None)
        status = calculate_schedule_status(schedule, last, current, today)
        if not schedule[7]:
            status["status"] = "Desativada"
        result.append({"schedule": schedule, "last_record": last, **status})
    return result
