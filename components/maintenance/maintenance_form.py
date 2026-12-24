from datetime import date

import streamlit as st

from database.number_format import format_decimal, format_integer, parse_decimal, parse_integer


def maintenance_form(types, vehicle_id, record=None, schedule=None, key="maintenance_form"):
    editing = record is not None
    type_ids = [item[0] for item in types]
    current_type = record[2] if record else (type_ids[0] if type_ids else None)
    default_date = date.fromisoformat(record[5]) if record else date.today()
    with st.form(key):
        if not types:
            st.warning("Cadastre um tipo de manutenção antes de registrar um serviço.")
            return None
        first = st.columns(2)
        selected_type = first[0].selectbox(
            "Tipo de manutenção", types, index=type_ids.index(current_type),
            format_func=lambda item: f"{item[3]} — {item[4]}", key=f"{key}_type",
        )
        service_date = first[1].date_input("Data do serviço", default_date, key=f"{key}_date")
        second = st.columns(2)
        odometer = second[0].text_input("Quilometragem", format_integer(record[6] if record else 0), key=f"{key}_odo")
        provider = second[1].text_input("Oficina ou prestador (opcional)", record[11] or "" if record else "", key=f"{key}_provider")
        description = st.text_input("Descrição", record[7] or "" if record else "", key=f"{key}_description")
        costs = st.columns(3)
        parts = costs[0].text_input("Peças (R$)", format_decimal(record[8] if record else 0), key=f"{key}_parts")
        labor = costs[1].text_input("Mão de obra (R$)", format_decimal(record[9] if record else 0), key=f"{key}_labor")
        total = costs[2].text_input("Total (R$) — opcional", format_decimal(record[10]) if record else "", key=f"{key}_total")
        st.caption("Se deixar em branco, o total será calculado como peças + mão de obra.")
        notes = st.text_area("Observações (opcional)", record[12] or "" if record else "", key=f"{key}_notes")
        st.markdown("**Alerta de manutenção preventiva**")
        alert_enabled = st.checkbox(
            "Criar ou atualizar alerta para este serviço",
            value=bool(schedule[7]) if schedule else False,
            key=f"{key}_alert_enabled",
        )
        st.caption("Preencha um ou ambos os intervalos. Eles só serão salvos se o alerta estiver selecionado.")
        alert_columns = st.columns(2)
        alert_km = alert_columns[0].text_input(
            "Próximo alerta em km (intervalo)",
            format_integer(schedule[5]) if schedule and schedule[5] else "",
            key=f"{key}_alert_km",
        )
        alert_months = alert_columns[1].text_input(
            "Próximo alerta em meses (intervalo)",
            format_integer(schedule[6]) if schedule and schedule[6] else "",
            key=f"{key}_alert_months",
        )
        submitted = st.form_submit_button("Salvar alterações" if editing else "Registrar manutenção", type="primary")
    if not submitted:
        return None
    try:
        try:
            parsed_alert_km = parse_integer(alert_km) if alert_enabled and alert_km.strip() else None
            parsed_alert_months = parse_integer(alert_months) if alert_enabled and alert_months.strip() else None
        except ValueError:
            st.error("Os intervalos do alerta devem conter números inteiros válidos.")
            return None
        if alert_enabled and parsed_alert_km is None and parsed_alert_months is None:
            st.error("Informe o intervalo do alerta em quilômetros, meses ou ambos.")
            return None
        return dict(record_id=record[0] if record else None, vehicle_id=vehicle_id,
                    maintenance_type_id=selected_type[0], service_date=service_date,
                    odometer=parse_integer(odometer), description=description,
                    parts_cost=parse_decimal(parts), labor_cost=parse_decimal(labor),
                    total_cost=parse_decimal(total) if total.strip() else None,
                    service_provider=provider, notes=notes,
                    alert_enabled=alert_enabled, alert_interval_km=parsed_alert_km,
                    alert_interval_months=parsed_alert_months)
    except ValueError:
        st.error("Quilometragem e valores devem conter números válidos.")
        return None
