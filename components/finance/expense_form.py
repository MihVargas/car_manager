from datetime import date

import streamlit as st

from database.number_format import format_decimal, parse_decimal


def expense_form(categories, vehicle_id, expense=None, key="expense_form"):
    editing = expense is not None
    with st.form(key):
        first = st.columns(2)
        category = first[0].selectbox(
            "Categoria", categories,
            index=categories.index(expense["category"]) if expense and expense["category"] in categories else 0,
            key=f"{key}_category",
        )
        expense_date = first[1].date_input(
            "Data da despesa",
            date.fromisoformat(expense["date"]) if expense else date.today(),
            key=f"{key}_date",
        )
        description = st.text_input(
            "Descrição", expense["description"] if expense else "", key=f"{key}_description"
        )
        amount = st.text_input(
            "Valor (R$)", format_decimal(expense["amount"]) if expense else "",
            key=f"{key}_amount",
        )
        notes = st.text_area("Observações (opcional)", expense.get("notes") or "" if expense else "", key=f"{key}_notes")
        submitted = st.form_submit_button("Salvar alterações" if editing else "Cadastrar despesa", type="primary")
    if not submitted:
        return None
    try:
        parsed_amount = parse_decimal(amount)
    except ValueError:
        st.error("O valor deve conter um número válido e maior que zero.")
        return None
    if not description.strip() or parsed_amount <= 0:
        st.error("Preencha a descrição e informe um valor maior que zero.")
        return None
    return {
        "expense_id": expense["id"] if expense else None,
        "vehicle_id": vehicle_id,
        "category": category,
        "description": description.strip(),
        "date": expense_date.isoformat(),
        "amount": parsed_amount,
        "notes": notes.strip() or None,
    }
