import streamlit as st

from components.maintenance.maintenance_dashboard import show_maintenance_dashboard
from components.maintenance.maintenance_form import maintenance_form
from components.maintenance.maintenance_history import show_maintenance_history
from components.maintenance.maintenance_schedule import show_maintenance_schedule
from database.maintenance_repository import (
    create_maintenance_type, delete_maintenance_record, delete_maintenance_schedule,
    list_maintenance_records, list_maintenance_schedules, list_maintenance_types,
    set_maintenance_schedule_active, upsert_maintenance_schedule,
)
from services.maintenance.maintenance_service import get_schedule_overview, save_maintenance


def _vehicle_label(vehicle):
    return f"{vehicle[1]} {vehicle[2]} ({vehicle[5]})"


def show_maintenance_page(vehicles, selected_vehicle_id=None):
    st.header("Manutenção")
    if not vehicles:
        st.info("Cadastre um veículo para usar o módulo de manutenção.")
        return
    ids = [vehicle[0] for vehicle in vehicles]
    current_id = selected_vehicle_id if selected_vehicle_id in ids else ids[0]
    selected = st.selectbox("Veículo", vehicles, index=ids.index(current_id), format_func=_vehicle_label)
    vehicle_id = selected[0]
    types = list_maintenance_types()
    items = get_schedule_overview(vehicle_id)
    records = list_maintenance_records(vehicle_id)
    tabs = st.tabs(["Visão geral", "Histórico", "Planejamento"])
    with tabs[0]:
        show_maintenance_dashboard(items, records)
    with tabs[1]:
        st.subheader("Registrar serviço")
        record_to_edit = st.session_state.get("maintenance_to_edit")
        if record_to_edit:
            st.info("Editando o registro selecionado")
            form_record = next((record for record in records if record[0] == record_to_edit), None)
        else:
            form_record = None
        form_type_id = form_record[2] if form_record else None
        form_schedule = next((item for item in list_maintenance_schedules(vehicle_id) if item[2] == form_type_id), None)
        form_version = st.session_state.get("maintenance_form_version", 0)
        form_key = f"maintenance_record_form_{form_version}"
        values = maintenance_form(
            types, vehicle_id, form_record, form_schedule, form_key
        )
        if values:
            try:
                alert_enabled = values.pop("alert_enabled")
                alert_interval_km = values.pop("alert_interval_km")
                alert_interval_months = values.pop("alert_interval_months")
                saved_record_id = save_maintenance(**values)
                if alert_enabled:
                    upsert_maintenance_schedule(
                        vehicle_id,
                        values["maintenance_type_id"],
                        alert_interval_km,
                        alert_interval_months,
                    )
                st.session_state.pop("maintenance_to_edit", None)
                st.session_state.maintenance_form_version = form_version + 1
                st.session_state.form_success = "Manutenção cadastrada com sucesso."
                st.rerun()
            except ValueError as exc:
                st.error(str(exc))
        if form_record and st.button("Cancelar edição"):
            st.session_state.pop("maintenance_to_edit", None)
            st.rerun()
        st.divider()
        st.subheader("Histórico")
        categories = ["Todas"] + sorted({record[4] for record in records})
        filters = st.columns(3)
        category = filters[0].selectbox("Categoria", categories, key="maintenance_category_filter")
        start_date = filters[1].date_input("De", value=None, key="maintenance_start_date")
        end_date = filters[2].date_input("Até", value=None, key="maintenance_end_date")
        filtered = records
        if category != "Todas":
            filtered = [record for record in filtered if record[4] == category]
        if start_date:
            filtered = [record for record in filtered if record[5] >= start_date.isoformat()]
        if end_date:
            filtered = [record for record in filtered if record[5] <= end_date.isoformat()]
        show_maintenance_history(
            filtered,
            lambda record: (st.session_state.__setitem__("maintenance_to_edit", record[0]), st.rerun()),
            lambda record_id: (st.session_state.__setitem__("maintenance_to_delete", record_id), st.rerun()),
        )
        delete_id = st.session_state.get("maintenance_to_delete")
        if delete_id:
            st.warning("Deseja realmente excluir este serviço? Essa ação não pode ser desfeita.")
            confirm, cancel = st.columns(2)
            if confirm.button("Confirmar exclusão", type="primary"):
                delete_maintenance_record(delete_id)
                st.session_state.pop("maintenance_to_delete", None)
                st.rerun()
            if cancel.button("Cancelar exclusão"):
                st.session_state.pop("maintenance_to_delete", None)
                st.rerun()
    with tabs[2]:
        st.subheader("Planejamento preventivo")
        with st.expander("Cadastrar tipo personalizado"):
            with st.form("custom_maintenance_type_form"):
                custom_name = st.text_input("Nome do serviço")
                custom_category = st.text_input("Categoria", value="Outros")
                custom_description = st.text_input("Descrição (opcional)")
                custom_submitted = st.form_submit_button("Cadastrar tipo")
            if custom_submitted:
                try:
                    create_maintenance_type(custom_name, custom_category, custom_description)
                    st.success("Tipo de manutenção cadastrado.")
                    st.rerun()
                except ValueError as exc:
                    st.error(str(exc))
        show_maintenance_schedule(
            items,
            lambda schedule: (set_maintenance_schedule_active(schedule[0], not schedule[7]), st.rerun()),
            lambda schedule_id: (delete_maintenance_schedule(schedule_id), st.rerun()),
        )
