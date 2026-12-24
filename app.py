import streamlit as st

from database.create_table import create_tables, reset_tables
from database.vehicle_repository import (
    consulta_vehicle,
    create_vehicle,
    delete_vehicle,
    list_vehicles,
    update_vehicle,
)
from database.fuel_refill_repository import (
    calculate_consumption,
    calculate_historical_consumption,
)
from database.connection import get_connection


st.set_page_config(
    page_title="Gerenciador de Veículos",
    page_icon="🚗",
    layout="wide",
)
create_tables()

if "vehicle_to_edit" not in st.session_state:
    st.session_state.vehicle_to_edit = None
if "confirm_database_reset" not in st.session_state:
    st.session_state.confirm_database_reset = False
if "selected_vehicle_for_consumption" not in st.session_state:
    st.session_state.selected_vehicle_for_consumption = None


def reset_database():
    reset_tables()
    st.session_state.confirm_database_reset = False
    st.session_state.vehicle_to_edit = None
    st.session_state.selected_vehicle_for_consumption = None
    st.session_state.page_selector = "Veículos"
    st.session_state.form_success = "Banco de dados resetado. A tabela foi recriada."
    for key in (
        "vehicle_brand_edit", "vehicle_model_edit", "vehicle_year_edit",
        "vehicle_engine_edit", "vehicle_fuel_type_edit", "vehicle_odometer_edit",
    ):
        st.session_state.pop(key, None)


def cancel_database_reset():
    st.session_state.confirm_database_reset = False


def open_vehicle_consumption(vehicle_id):
    st.session_state.selected_vehicle_for_consumption = vehicle_id
    st.session_state.page_selector = "Consumo"


def return_to_vehicle_list():
    st.session_state.selected_vehicle_for_consumption = None
    st.session_state.page_selector = "Veículos"


def open_vehicle_for_edit(vehicle_id):
    for field in ("brand", "model", "year", "engine", "fuel_type", "odometer"):
        st.session_state.pop(f"vehicle_{field}_edit", None)
    st.session_state.vehicle_to_edit = vehicle_id
    st.session_state.selected_vehicle_for_consumption = None
    st.session_state.page_selector = "Cadastro"


def cancel_edit():
    st.session_state.vehicle_to_edit = None
    st.session_state.selected_vehicle_for_consumption = None
    st.session_state.page_selector = "Veículos"
    for field in ("brand", "model", "year", "engine", "fuel_type", "odometer"):
        st.session_state.pop(f"vehicle_{field}_edit", None)


def save_vehicle_form(vehicle_id):
    field_keys = {
        "brand": "vehicle_brand_edit",
        "model": "vehicle_model_edit",
        "year": "vehicle_year_edit",
        "engine": "vehicle_engine_edit",
        "fuel_type": "vehicle_fuel_type_edit",
        "initial_odometer": "vehicle_odometer_edit",
    }
    values = {name: st.session_state[key] for name, key in field_keys.items()}
    if not values["brand"].strip() or not values["model"].strip() or not values["fuel_type"].strip():
        st.session_state.form_error = "Preencha marca, modelo e combustível."
        return

    values["brand"] = values["brand"].strip()
    values["model"] = values["model"].strip()
    values["engine"] = values["engine"].strip()
    values["fuel_type"] = values["fuel_type"].strip()
    if vehicle_id is None:
        create_vehicle(
            values["brand"], values["model"], values["year"],
            values["engine"], values["fuel_type"], values["initial_odometer"],
        )
        st.session_state.form_success = "Veículo cadastrado."
    else:
        update_vehicle(vehicle_id, **values)
        st.session_state.form_success = "Veículo atualizado."

    st.session_state.vehicle_to_edit = None
    st.session_state.page_selector = "Veículos"
    st.session_state.pop("form_error", None)
    for key in field_keys.values():
        st.session_state.pop(key, None)


def show_vehicle_list():
    st.header("Veículos cadastrados")
    vehicles = list_vehicles()

    st.metric("Total de veículos", len(vehicles))

    if not vehicles:
        st.info("Nenhum veículo cadastrado ainda.")
        return

    column_widths = [0.45, 1.1, 1.1, 0.6, 0.75, 1.05, 1.15, 0.75, 0.5, 0.5]
    headers = [
        "ID", "Marca", "Modelo", "Ano", "Motor", "Combustível",
        "Hodômetro", "Consumo", "", "",
    ]
    with st.container(border=True):
        header_columns = st.columns(column_widths, gap="small", vertical_alignment="center")
        for column, label in zip(header_columns, headers):
            column.markdown(f"**{label}**" if label else "&nbsp;", unsafe_allow_html=True)

    for vehicle in vehicles:
        vehicle_id, brand, model, year, engine, fuel_type, odometer = vehicle
        with st.container(border=True):
            row = st.columns(column_widths, gap="small", vertical_alignment="center")
            values = [vehicle_id, brand, model, year, engine or "—", fuel_type, f"{odometer:,}".replace(",", ".")]
            for column, value in zip(row[:7], values):
                column.write(value)

            row[7].button(
                "Consumo",
                key=f"consumption_{vehicle_id}",
                help="Ver consumo do veículo",
                on_click=open_vehicle_consumption,
                args=(vehicle_id,),
                width="stretch",
            )
            row[8].button(
                "✏️",
                key=f"edit_{vehicle_id}",
                help="Editar veículo",
                on_click=open_vehicle_for_edit,
                args=(vehicle_id,),
                width="stretch",
            )
            if row[9].button(
                "🗑️", key=f"delete_{vehicle_id}", help="Excluir veículo",
                width="stretch",
            ):
                delete_vehicle(vehicle_id)
                st.rerun()


def show_vehicle_form():
    vehicle_id = st.session_state.vehicle_to_edit
    vehicle = None
    if vehicle_id is not None:
        connection = get_connection()
        try:
            vehicle = consulta_vehicle(connection, vehicle_id)
        finally:
            connection.close()
        if vehicle is None:
            st.warning("O veículo selecionado não foi encontrado.")
            st.button("Voltar para veículos", on_click=cancel_edit)
            return

    st.header("Editar veículo" if vehicle else "Cadastrar veículo")
    if st.session_state.get("form_error"):
        st.error(st.session_state.form_error)
    with st.form("vehicle_form"):
        brand = st.text_input(
            "Marca", value=vehicle[1] if vehicle else "", key="vehicle_brand_edit"
        )
        model = st.text_input(
            "Modelo", value=vehicle[2] if vehicle else "", key="vehicle_model_edit"
        )
        year = st.number_input(
            "Ano", min_value=1886, max_value=2100,
            value=int(vehicle[3]) if vehicle else 2024, step=1,
            key="vehicle_year_edit",
        )
        engine = st.text_input(
            "Motor", value=(vehicle[4] or "") if vehicle else "",
            key="vehicle_engine_edit",
        )
        fuel_type = st.text_input(
            "Combustível", value=vehicle[5] if vehicle else "Flex",
            key="vehicle_fuel_type_edit",
        )
        initial_odometer = st.number_input(
            "Hodômetro inicial", min_value=0,
            value=int(vehicle[6]) if vehicle else 0, step=1,
            key="vehicle_odometer_edit",
        )
        st.form_submit_button(
            "Salvar alterações" if vehicle else "Cadastrar",
            on_click=save_vehicle_form,
            args=(vehicle_id,),
        )

    if vehicle:
        st.button("Cancelar edição", on_click=cancel_edit)


def show_consumption_page(vehicle_id):
    connection = get_connection()
    try:
        vehicle = consulta_vehicle(connection, vehicle_id)
    finally:
        connection.close()

    if vehicle is None:
        st.warning("O veículo selecionado não foi encontrado.")
        st.button("Voltar para veículos", on_click=return_to_vehicle_list)
        return

    st.header(f"Consumo — {vehicle[1]} {vehicle[2]}")
    intervals = calculate_consumption(vehicle_id)
    historical_consumption = calculate_historical_consumption(intervals)

    with st.container(border=True):
        if historical_consumption is None:
            st.info("Ainda não há dados suficientes para calcular o consumo histórico.")
        else:
            st.metric("Consumo histórico", f"{historical_consumption:.2f} km/L")

    if not intervals:
        st.info("Ainda não há intervalos de consumo para este veículo.")
    else:
        interval_rows = [
            {
                "Combustível": interval[1],
                "ID inicial": interval[2],
                "ID final": interval[3],
                "Litros": interval[4],
                "Distância (km)": interval[5],
                "Consumo (km/L)": (
                    f"{interval[6]:.2f}" if interval[6] is not None else "—"
                ),
            }
            for interval in intervals
        ]
        st.dataframe(interval_rows, hide_index=True, use_container_width=True)

    st.button("Voltar para veículos", on_click=return_to_vehicle_list)


with st.sidebar:
    st.title("🚗 Car Manager")
    st.caption("Controle seus veículos")
    st.divider()
    page = st.radio(
        "MENU",
        ["Veículos", "Cadastro", "Consumo"],
        key="page_selector",
        format_func=lambda item: {
            "Veículos": "🚘  Veículos",
            "Cadastro": "＋  Cadastrar veículo",
            "Consumo": "⛽  Consumo",
        }[item],
        label_visibility="visible",
    )
    st.divider()
    st.subheader("Manutenção")
    if not st.session_state.confirm_database_reset:
        st.button(
            "🗑️  Resetar banco",
            key="start_database_reset",
            width="stretch",
            on_click=lambda: setattr(st.session_state, "confirm_database_reset", True),
        )
    else:
        st.warning("Isso excluirá todos os veículos cadastrados.")
        st.button(
            "Confirmar reset",
            key="confirm_database_reset_button",
            type="primary",
            width="stretch",
            on_click=reset_database,
        )
        st.button(
            "Cancelar",
            key="cancel_database_reset_button",
            width="stretch",
            on_click=cancel_database_reset,
        )

if st.session_state.get("form_success"):
    st.success(st.session_state.pop("form_success"))

st.title("Gerenciador de Veículos")
st.caption("Cadastre e acompanhe as informações da sua frota.")

if page == "Veículos":
    show_vehicle_list()
elif page == "Cadastro":
    show_vehicle_form()
elif page == "Consumo":
    show_consumption_page(st.session_state.get("selected_vehicle_for_consumption"))
