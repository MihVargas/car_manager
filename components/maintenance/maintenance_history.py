import streamlit as st


def show_maintenance_history(records, on_edit, on_delete):
    if not records:
        st.info("Nenhum serviço registrado para este veículo.")
        return
    for record in records:
        with st.container(border=True):
            columns = st.columns([1, 1.4, 1, 1, 0.35, 0.35])
            columns[0].write(record[5])
            columns[1].write(f"{record[3]} ({record[4]})")
            columns[2].write(f"{record[6]:,}".replace(",", ".") + " km")
            columns[3].write(f"R$ {record[10]:,.2f}".replace(",", "X").replace(".", ",").replace("X", "."))
            if columns[4].button("✏️", key=f"maintenance_edit_{record[0]}"):
                on_edit(record)
            if columns[5].button("🗑️", key=f"maintenance_delete_{record[0]}"):
                on_delete(record[0])
            st.caption(f"Oficina: {record[11] or '—'} · {record[7] or 'Sem descrição'}")
