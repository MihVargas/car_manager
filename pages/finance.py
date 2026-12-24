from datetime import date, timedelta

import streamlit as st

from components.finance.expense_charts import show_expense_charts
from components.finance.expense_form import expense_form
from components.finance.expense_history import show_expense_history
from components.finance.finance_dashboard import show_finance_dashboard
from database.expense_repository import (
    create_expense,
    delete_expense,
    get_expense,
    list_expense_categories,
    update_expense,
)
from services.finance.finance_service import (
    compare_periods,
    get_category_totals,
    get_financial_movements,
    get_financial_summary,
    get_monthly_totals,
)


def _vehicle_label(vehicle):
    return f"{vehicle[1]} {vehicle[2]} ({vehicle[5]})"


def _date_filter(label, key):
    return st.date_input(label, value=None, key=key)


def show_finance_page(vehicles, selected_vehicle_id=None):
    st.header("Financeiro")
    if not vehicles:
        st.info("Cadastre um veículo para usar o módulo financeiro.")
        return

    ids = [vehicle[0] for vehicle in vehicles]
    current_id = selected_vehicle_id if selected_vehicle_id in ids else ids[0]
    top = st.columns([2, 1, 1])
    selected = top[0].selectbox(
        "Veículo", vehicles, index=ids.index(current_id),
        format_func=_vehicle_label, key="finance_vehicle",
    )
    start_date = top[1].date_input("De", value=None, key="finance_start_date")
    end_date = top[2].date_input("Até", value=None, key="finance_end_date")
    start = start_date.isoformat() if start_date else None
    end = end_date.isoformat() if end_date else None
    vehicle_id = selected[0]

    summary = get_financial_summary(vehicle_id, start, end)
    movements = get_financial_movements(vehicle_id, start, end)
    categories = list_expense_categories()
    tabs = st.tabs(["Visão geral", "Histórico", "Análises"])

    with tabs[0]:
        show_finance_dashboard(summary)
        show_expense_charts(
            summary,
            get_monthly_totals(vehicle_id, start, end),
            get_category_totals(vehicle_id, start, end),
        )
        st.subheader("Últimas movimentações")
        show_expense_history(movements[:5])

    with tabs[1]:
        st.subheader("Cadastrar despesa adicional")
        expense_to_edit = st.session_state.get("finance_expense_to_edit")
        form_expense = get_expense(expense_to_edit) if expense_to_edit else None
        values = expense_form(categories, vehicle_id, form_expense, "finance_expense_form")
        if values:
            try:
                expense_id = values.pop("expense_id")
                if expense_id:
                    update_expense(expense_id, **values)
                    message = "Despesa atualizada com sucesso."
                else:
                    create_expense(**values)
                    message = "Despesa cadastrada com sucesso."
                st.session_state.pop("finance_expense_to_edit", None)
                st.session_state.form_success = message
                st.rerun()
            except ValueError as exc:
                st.error(str(exc))
        if form_expense and st.button("Cancelar edição", key="finance_cancel_edit"):
            st.session_state.pop("finance_expense_to_edit", None)
            st.rerun()

        st.divider()
        filters = st.columns(2)
        origin_options = {"Todos": None, "Abastecimento": "fuel", "Manutenção": "maintenance", "Despesa": "expense"}
        selected_origin = filters[0].selectbox("Origem", list(origin_options), key="finance_origin_filter")
        movement_categories = ["Todas"] + sorted({item["category"] for item in movements})
        selected_category = filters[1].selectbox("Categoria", movement_categories, key="finance_category_filter")
        filtered = get_financial_movements(
            vehicle_id, start, end,
            origin=origin_options[selected_origin],
            category=None if selected_category == "Todas" else selected_category,
        )
        show_expense_history(
            filtered,
            lambda item: (st.session_state.__setitem__("finance_expense_to_edit", item["id"]), st.rerun()),
            lambda expense_id: (st.session_state.__setitem__("finance_expense_to_delete", expense_id), st.rerun()),
        )
        expense_to_delete = st.session_state.get("finance_expense_to_delete")
        if expense_to_delete:
            st.warning("Deseja realmente excluir esta despesa? Essa ação não pode ser desfeita.")
            confirm, cancel = st.columns(2)
            if confirm.button("Confirmar exclusão", type="primary", key="finance_confirm_delete"):
                try:
                    delete_expense(expense_to_delete)
                    st.session_state.pop("finance_expense_to_delete", None)
                    st.session_state.form_success = "Despesa excluída com sucesso."
                    st.rerun()
                except ValueError as exc:
                    st.error(str(exc))
            if cancel.button("Cancelar", key="finance_cancel_delete"):
                st.session_state.pop("finance_expense_to_delete", None)
                st.rerun()

    with tabs[2]:
        show_expense_charts(
            summary,
            get_monthly_totals(vehicle_id, start, end),
            get_category_totals(vehicle_id, start, end),
        )
        st.subheader("Comparação entre períodos")
        default_end = date.today()
        default_start = default_end - timedelta(days=30)
        periods = st.columns(4)
        first_start = periods[0].date_input("Período 1 — de", default_start, key="finance_compare_1_start")
        first_end = periods[1].date_input("Período 1 — até", default_end, key="finance_compare_1_end")
        second_start = periods[2].date_input("Período 2 — de", default_start - timedelta(days=30), key="finance_compare_2_start")
        second_end = periods[3].date_input("Período 2 — até", default_start - timedelta(days=1), key="finance_compare_2_end")
        comparison = compare_periods(
            vehicle_id,
            (first_start.isoformat(), first_end.isoformat()),
            (second_start.isoformat(), second_end.isoformat()),
        )
        st.dataframe(
            [
                {"Período": "Período 1", "Total": comparison["first"]["total"], "Custo operacional/km": comparison["first"]["operational_cost_per_km"]},
                {"Período": "Período 2", "Total": comparison["second"]["total"], "Custo operacional/km": comparison["second"]["operational_cost_per_km"]},
            ],
            hide_index=True,
            use_container_width=True,
        )
