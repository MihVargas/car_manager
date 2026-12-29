import streamlit as st


def _money(value):
    return "Não disponível" if value is None else f"R$ {value:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def show_finance_dashboard(summary):
    columns = st.columns(6)
    columns[0].metric("Total gasto", _money(summary.get("total")))
    columns[1].metric("Combustível", _money(summary.get("fuel_total")))
    columns[2].metric("Manutenção", _money(summary.get("maintenance_total")))
    columns[3].metric("Despesas adicionais", _money(summary.get("additional_total")))
    columns[4].metric("Média mensal", _money(summary.get("monthly_average")))
    columns[5].metric("Custo total/km", _money(summary.get("total_cost_per_km")))
    st.caption(f"Custo operacional/km: {_money(summary.get('operational_cost_per_km'))}")
