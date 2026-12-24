import streamlit as st

from services.maintenance.maintenance_calculator import format_due


def show_maintenance_dashboard(items, records):
    overdue = sum(item["status"] == "Atrasada" for item in items)
    upcoming = sum(item["status"] == "Próxima" for item in items)
    total = sum(record[10] for record in records)
    cards = st.columns(4)
    cards[0].metric("Total gasto", f"R$ {total:,.2f}".replace(",", "X").replace(".", ",").replace("X", "."))
    cards[1].metric("Serviços realizados", len(records))
    cards[2].metric("Manutenções próximas", upcoming)
    cards[3].metric("Manutenções atrasadas", overdue)
    st.subheader("Acompanhamento")
    if not items:
        st.info("Nenhum planejamento configurado para este veículo.")
        return
    rows = []
    for item in items:
        schedule = item["schedule"]
        rows.append({"Manutenção": schedule[3],
                     "Último serviço": item["last_record"][5] if item["last_record"] else "—",
                     "Próximo vencimento": format_due(item["due_odometer"], item["due_date"]),
                     "Status": item["status"]})
    st.dataframe(rows, hide_index=True, use_container_width=True)
