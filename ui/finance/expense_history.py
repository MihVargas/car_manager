import streamlit as st


def _money(value):
    return f"R$ {value:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def show_expense_history(movements, on_edit=None, on_delete=None):
    if not movements:
        st.info("Nenhuma movimentação encontrada para os filtros selecionados.")
        return
    st.dataframe(
        [
            {
                "Data": item["date"],
                "Tipo": {"fuel": "Abastecimento", "maintenance": "Manutenção", "expense": "Despesa"}.get(item["origin"], item["origin"]),
                "Descrição": item["description"] or "—",
                "Categoria": item["category"],
                "Valor": _money(item["amount"]),
            }
            for item in movements
        ],
        hide_index=True,
        use_container_width=True,
    )
    editable = [item for item in movements if item.get("editable")]
    for item in editable:
        columns = st.columns([5, 1, 1])
        columns[0].caption(f"{item['date']} · {item['description']} · {_money(item['amount'])}")
        if on_edit and columns[1].button("✏️", key=f"finance_edit_{item['id']}"):
            on_edit(item)
        if on_delete and columns[2].button("🗑️", key=f"finance_delete_{item['id']}"):
            on_delete(item["id"])
