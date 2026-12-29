import streamlit as st


def _chart(data, label_column, value_column, title):
    st.subheader(title)
    if not data:
        st.info("Sem dados para exibir neste período.")
        return
    st.bar_chart({item[label_column]: item[value_column] for item in data})


def show_expense_charts(summary, monthly_totals, category_totals):
    distribution = [
        {"category": "Combustível", "total": summary.get("fuel_total", 0)},
        {"category": "Manutenção", "total": summary.get("maintenance_total", 0)},
        {"category": "Despesas adicionais", "total": summary.get("additional_total", 0)},
    ]
    _chart(distribution, "category", "total", "Distribuição de gastos")
    _chart(monthly_totals, "month", "total", "Evolução mensal")
    _chart(category_totals, "category", "total", "Gastos por categoria")
