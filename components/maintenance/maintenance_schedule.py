import streamlit as st


def show_maintenance_schedule(items, on_toggle, on_delete):
    for item in items:
        schedule = item["schedule"]
        with st.container(border=True):
            title, status, delete = st.columns([2, 1, 0.35])
            title.write(f"**{schedule[3]}** · {schedule[4]}")
            status.write(item["status"])
            if status.button("Ativar" if not schedule[7] else "Desativar", key=f"schedule_toggle_{schedule[0]}"):
                on_toggle(schedule)
            if delete.button("🗑️", key=f"schedule_delete_{schedule[0]}"):
                on_delete(schedule[0])
            st.caption(
                f"Intervalos: {schedule[5] or '—'} km / {schedule[6] or '—'} meses · "
                f"Próximo: {item['due_odometer'] or '—'} km / "
                f"{item['due_date'].strftime('%d/%m/%Y') if item['due_date'] else '—'}"
            )
