from datetime import date

import streamlit as st

from pages.maintenance import show_maintenance_page
from pages.finance import show_finance_page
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
    calculate_historical_consumption_by_fuel,
    compare_fuel_prices,
    create_refill,
    delete_refill,
    list_refills,
    update_refill,
)
from database.connection import get_connection
from database.number_format import (
    format_decimal,
    format_integer,
    parse_decimal,
    parse_integer,
)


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
if "refill_to_edit" not in st.session_state:
    st.session_state.refill_to_edit = None
if "pending_confirmation" not in st.session_state:
    st.session_state.pending_confirmation = None
if "selected_vehicle_for_maintenance" not in st.session_state:
    st.session_state.selected_vehicle_for_maintenance = None


def reset_database():
    reset_tables()
    st.session_state.confirm_database_reset = False
    st.session_state.vehicle_to_edit = None
    st.session_state.selected_vehicle_for_consumption = None
    st.session_state.refill_to_edit = None
    st.session_state.pending_confirmation = None
    st.session_state.selected_vehicle_for_maintenance = None
    st.session_state.page_selector = "Veículos"
    st.session_state.form_success = "Banco de dados resetado. A tabela foi recriada."
    for key in (
        "vehicle_brand_edit", "vehicle_model_edit", "vehicle_year_edit",
        "vehicle_engine_edit", "vehicle_fuel_type_edit", "vehicle_odometer_edit",
    ):
        st.session_state.pop(key, None)


def cancel_database_reset():
    st.session_state.confirm_database_reset = False


def request_confirmation(action, target_id):
    st.session_state.pending_confirmation = {
        "action": action,
        "target_id": target_id,
    }


def cancel_confirmation():
    st.session_state.pending_confirmation = None


def confirm_pending_action():
    pending = st.session_state.pending_confirmation
    if pending is None:
        return

    action = pending["action"]
    target_id = pending["target_id"]

    if action == "edit_vehicle":
        open_vehicle_for_edit(target_id)
        st.session_state.form_success = "Modo de edição do veículo aberto."
    elif action == "delete_vehicle":
        delete_vehicle(target_id)
        st.session_state.form_success = "Veículo excluído com sucesso."
    elif action == "edit_refill":
        open_refill_for_edit(target_id)
        st.session_state.form_success = "Modo de edição do abastecimento aberto."
    elif action == "delete_refill":
        delete_refill(target_id)
        if st.session_state.refill_to_edit == target_id:
            st.session_state.refill_to_edit = None
        st.session_state.form_success = "Abastecimento excluído com sucesso."

    st.session_state.pending_confirmation = None


def show_confirmation(action, target_id, message, key):
    pending = st.session_state.pending_confirmation
    if not pending or pending["action"] != action or pending["target_id"] != target_id:
        return

    st.warning(message)
    confirm_column, cancel_column = st.columns(2)
    confirm_column.button(
        "Confirmar",
        key=f"confirm_{key}",
        type="primary",
        on_click=confirm_pending_action,
        width="stretch",
    )
    cancel_column.button(
        "Cancelar",
        key=f"cancel_{key}",
        on_click=cancel_confirmation,
        width="stretch",
    )


def open_vehicle_consumption(vehicle_id):
    st.session_state.selected_vehicle_for_consumption = vehicle_id
    st.session_state.page_selector = "Consumo"


def return_to_vehicle_list():
    st.session_state.selected_vehicle_for_consumption = None
    st.session_state.refill_to_edit = None
    st.session_state.pending_confirmation = None
    st.session_state.page_selector = "Veículos"


def open_vehicle_for_edit(vehicle_id):
    for field in ("brand", "model", "year", "engine", "fuel_type", "odometer"):
        st.session_state.pop(f"vehicle_{field}_edit", None)
    st.session_state.vehicle_to_edit = vehicle_id
    st.session_state.selected_vehicle_for_consumption = None
    st.session_state.refill_to_edit = None
    st.session_state.pending_confirmation = None
    st.session_state.page_selector = "Cadastro"


def cancel_edit():
    st.session_state.vehicle_to_edit = None
    st.session_state.selected_vehicle_for_consumption = None
    st.session_state.refill_to_edit = None
    st.session_state.pending_confirmation = None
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
    try:
        values["year"] = parse_integer(values["year"])
        values["initial_odometer"] = parse_integer(values["initial_odometer"])
    except ValueError:
        st.session_state.form_error = "Ano e hodômetro devem ser números inteiros válidos."
        return
    if not 1886 <= values["year"] <= 2100 or values["initial_odometer"] < 0:
        st.session_state.form_error = "Informe um ano entre 1886 e 2100 e um hodômetro válido."
        return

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
                "⛽",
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
                on_click=request_confirmation,
                args=("edit_vehicle", vehicle_id),
                width="stretch",
            )
            row[9].button(
                "🗑️", key=f"delete_{vehicle_id}", help="Excluir veículo",
                on_click=request_confirmation,
                args=("delete_vehicle", vehicle_id),
                width="stretch",
            )
            show_confirmation(
                "edit_vehicle",
                vehicle_id,
                "Deseja abrir este veículo para edição?",
                f"vehicle_edit_{vehicle_id}",
            )
            show_confirmation(
                "delete_vehicle",
                vehicle_id,
                "Deseja realmente excluir este veículo e todos os seus abastecimentos? "
                "Esta ação não pode ser desfeita.",
                f"vehicle_delete_{vehicle_id}",
            )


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
        year = st.text_input(
            "Ano", value=format_integer(vehicle[3] if vehicle else 2024),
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
        initial_odometer = st.text_input(
            "Hodômetro inicial",
            value=format_integer(vehicle[6] if vehicle else 0),
            key="vehicle_odometer_edit",
        )
        st.form_submit_button(
            "Salvar alterações" if vehicle else "Cadastrar",
            on_click=save_vehicle_form,
            args=(vehicle_id,),
        )

    if vehicle:
        st.button("Cancelar edição", on_click=cancel_edit)


def open_refill_for_edit(refill_id):
    st.session_state.refill_to_edit = refill_id


def cancel_refill_edit():
    st.session_state.refill_to_edit = None


def save_refill_form(vehicle_id, refill_id, values):
    if not values["fuel_type"].strip():
        st.error("Informe o tipo de combustível.")
        return False

    values["fuel_type"] = values["fuel_type"].strip()
    values["date"] = values["date"].isoformat()

    if refill_id is None:
        create_refill(vehicle_id=vehicle_id, **values)
        st.session_state.form_success = "Abastecimento cadastrado."
    else:
        update_refill(refill_id, vehicle_id=vehicle_id, **values)
        st.session_state.form_success = "Abastecimento atualizado."

    st.session_state.refill_to_edit = None
    return True


def show_refill_form(vehicle, refill=None, form_key="refill_create_form"):
    refill_id = refill[0] if refill else None
    is_editing = refill is not None
    default_date = (
        date.fromisoformat(refill[2]) if refill else date.today()
    )
    fuel_options = ["Gasolina", "Etanol"]
    saved_fuel_type = refill[3] if refill else vehicle[5]
    default_fuel_type = next(
        (
            option for option in fuel_options
            if option.lower() == str(saved_fuel_type).lower()
        ),
        fuel_options[0],
    )
    default_liters = float(refill[4]) if refill else 1.0
    default_price = float(refill[5]) if refill else 0.01
    default_odometer = int(refill[7]) if refill else int(vehicle[6])
    default_full_tank = bool(refill[8]) if refill else True

    st.subheader("Editar abastecimento" if is_editing else "Novo abastecimento")
    with st.form(form_key):
        first_row = st.columns(2)
        refill_date = first_row[0].date_input(
            "Data", value=default_date, key=f"{form_key}_date"
        )
        fuel_type = first_row[1].selectbox(
            "Combustível",
            options=fuel_options,
            index=fuel_options.index(default_fuel_type),
            key=f"{form_key}_fuel",
        )

        second_row = st.columns(3)
        liters_text = second_row[0].text_input(
            "Litros", value=format_decimal(default_liters),
            key=f"{form_key}_liters"
        )
        price_text = second_row[1].text_input(
            "Preço por litro (R$)", value=format_decimal(default_price),
            key=f"{form_key}_price"
        )
        second_row[2].markdown(
            "**Valor total (calculado)**\n\nSerá calculado ao salvar"
        )

        third_row = st.columns(2)
        odometer_text = third_row[0].text_input(
            "Hodômetro", value=format_integer(default_odometer),
            key=f"{form_key}_odometer"
        )
        full_tank = third_row[1].checkbox(
            "Tanque cheio", value=default_full_tank, key=f"{form_key}_full_tank"
        )

        submitted = st.form_submit_button(
            "Salvar alterações" if is_editing else "Cadastrar abastecimento",
            type="primary",
        )

    if submitted:
        try:
            liters = parse_decimal(liters_text)
            price_per_liter = parse_decimal(price_text)
            odometer = parse_integer(odometer_text)
        except ValueError:
            st.error(
                "Litros, preço por litro e hodômetro devem conter números válidos."
            )
            return

        if liters <= 0 or price_per_liter <= 0 or odometer < 0:
            st.error("Litros e preço devem ser maiores que zero; hodômetro não pode ser negativo.")
            return

        total_amount = liters * price_per_liter
        values = {
            "date": refill_date,
            "fuel_type": fuel_type,
            "liters": liters,
            "price_per_liter": price_per_liter,
            "total_amount": total_amount,
            "odometer": odometer,
            "full_tank": int(full_tank),
        }
        if save_refill_form(vehicle[0], refill_id, values):
            st.rerun()

    if is_editing:
        st.button(
            "Cancelar edição",
            key=f"{form_key}_cancel",
            on_click=cancel_refill_edit,
        )


def show_refill_list(vehicle_id):
    st.subheader("Abastecimentos registrados")
    refills = list_refills(vehicle_id)
    if not refills:
        st.info("Nenhum abastecimento cadastrado para este veículo.")
        return

    column_widths = [1.0, 1.0, 0.8, 0.9, 0.9, 1.0, 0.8, 0.45, 0.45]
    headers = [
        "Data", "Combustível", "Litros", "Preço/L", "Total", "Hodômetro",
        "Tanque cheio", "", "",
    ]
    with st.container(border=True):
        header_columns = st.columns(column_widths, gap="small", vertical_alignment="center")
        for column, label in zip(header_columns, headers):
            column.markdown(f"**{label}**" if label else "&nbsp;", unsafe_allow_html=True)

    for refill in refills:
        refill_id, _, refill_date, fuel_type, liters, price, total, odometer, full_tank = refill
        with st.container(border=True):
            row = st.columns(column_widths, gap="small", vertical_alignment="center")
            values = [
                refill_date,
                fuel_type,
                f"{liters:.2f}",
                f"R$ {price:.2f}",
                f"R$ {total:.2f}",
                f"{odometer:,}".replace(",", "."),
                "Sim" if full_tank else "Não",
            ]
            for column, value in zip(row[:7], values):
                column.write(value)

            row[7].button(
                "✏️", key=f"edit_refill_{refill_id}", help="Editar abastecimento",
                on_click=request_confirmation,
                args=("edit_refill", refill_id),
                width="stretch",
            )
            row[8].button(
                "🗑️", key=f"delete_refill_{refill_id}", help="Excluir abastecimento",
                on_click=request_confirmation,
                args=("delete_refill", refill_id),
                width="stretch",
            )
            show_confirmation(
                "edit_refill",
                refill_id,
                "Deseja abrir este abastecimento para edição?",
                f"refill_edit_{refill_id}",
            )
            show_confirmation(
                "delete_refill",
                refill_id,
                "Deseja realmente excluir este abastecimento? Esta ação não pode ser desfeita.",
                f"refill_delete_{refill_id}",
            )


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
    history_tab, refill_tab = st.tabs(["📊 Histórico", "⛽ Cadastrar abastecimento"])

    with refill_tab:
        show_refill_form(vehicle)

    with history_tab:
        intervals = calculate_consumption(vehicle_id)
        historical_by_fuel = calculate_historical_consumption_by_fuel(intervals)

        st.subheader("Histórico por combustível")
        if not historical_by_fuel:
            st.info("Ainda não há dados suficientes para calcular o consumo histórico.")
        else:
            historical_rows = [
                {
                    "Combustível": fuel_type,
                    "Litros totais": history["total_liters"],
                    "Distância (km)": history["total_distance"],
                    "Consumo histórico (km/L)": (
                        f"{history['consumption_km_l']:.2f}"
                    ),
                    "Custo histórico (R$/km)": (
                        f"R$ {history['cost_per_km']:.2f}"
                    ),
                }
                for fuel_type, history in historical_by_fuel.items()
            ]
            st.dataframe(historical_rows, hide_index=True, use_container_width=True)

        if len(historical_by_fuel) == 1:
            st.info(
                "A comparação foi desconsiderada: este veículo possui histórico "
                "válido de apenas um combustível."
            )
        elif len(historical_by_fuel) > 1:
            st.subheader("Calculadora de comparação")
            st.caption(
                "Informe o preço atual por litro. A projeção usa o km/L histórico "
                "de cada combustível."
            )
            current_prices = {}
            price_columns = st.columns(len(historical_by_fuel))
            for column, fuel_type in zip(price_columns, historical_by_fuel):
                with column:
                    price_text = st.text_input(
                        f"Preço atual — {fuel_type} (R$/L)",
                        value="",
                        key=f"current_price_{vehicle_id}_{fuel_type}",
                    )
                    try:
                        current_prices[fuel_type] = (
                            parse_decimal(price_text) if price_text else None
                        )
                    except ValueError:
                        current_prices[fuel_type] = None

            comparison = compare_fuel_prices(historical_by_fuel, current_prices)
            if comparison is None:
                st.warning("Informe um preço positivo para cada combustível para comparar.")
            else:
                recommended_fuel = comparison["recommended_fuel"]
                recommended = comparison["comparisons"][recommended_fuel]
                st.success(
                    f"Recomendação: {recommended_fuel}. "
                    f"Custo projetado de R$ {recommended['projected_cost_per_km']:.2f}/km."
                )

                for alternative, break_even in comparison["break_even"].items():
                    minimum_difference = break_even["minimum_difference"]
                    if minimum_difference > 0:
                        message = (
                            f"Para {recommended_fuel} continuar valendo a pena contra "
                            f"{alternative}, {alternative} precisa custar pelo menos "
                            f"R$ {break_even['minimum_price']:.2f}/L — uma diferença "
                            f"mínima de R$ {minimum_difference:.2f}/L."
                        )
                    elif minimum_difference < 0:
                        message = (
                            f"No ponto de equilíbrio, {alternative} pode custar "
                            f"R$ {abs(minimum_difference):.2f}/L menos que "
                            f"{recommended_fuel} (R$ {break_even['minimum_price']:.2f}/L) "
                            f"e empatar; abaixo disso, {alternative} passa a ser mais econômico."
                        )
                    else:
                        message = (
                            f"{alternative} precisa custar pelo menos o mesmo que "
                            f"{recommended_fuel} para não empatar no custo por km."
                        )
                    st.info(message)

        if not intervals:
            st.info("Ainda não há intervalos de consumo para este veículo.")
        else:
            interval_rows = [
                {
                    "Combustível": interval[1],
                    "ID inicial": interval[2],
                    "ID final": interval[3],
                    "Litros": interval[4],
                    "Custo total": f"R$ {interval[5]:.2f}",
                    "Distância (km)": interval[6],
                    "Consumo (km/L)": (
                        f"{interval[7]:.2f}" if interval[7] is not None else "—"
                    ),
                    "Custo (R$/km)": (
                        f"R$ {interval[8]:.2f}" if interval[8] is not None else "—"
                    ),
                }
                for interval in intervals
            ]
            st.dataframe(interval_rows, hide_index=True, use_container_width=True)

        show_refill_list(vehicle_id)

        if st.session_state.refill_to_edit is not None:
            refill = next(
                (
                    item for item in list_refills(vehicle_id)
                    if item[0] == st.session_state.refill_to_edit
                ),
                None,
            )
            if refill is None:
                st.session_state.refill_to_edit = None
            else:
                st.divider()
                show_refill_form(vehicle, refill, "refill_edit_form")

    st.button("Voltar para veículos", on_click=return_to_vehicle_list)


with st.sidebar:
    st.title("🚗 Car Manager")
    st.caption("Controle seus veículos")
    st.divider()
    page = st.radio(
        "MENU",
        ["Veículos", "Cadastro", "Consumo", "Manutenção", "Financeiro"],
        key="page_selector",
        format_func=lambda item: {
            "Veículos": "🚘  Veículos",
            "Cadastro": "＋  Cadastrar veículo",
            "Consumo": "⛽  Consumo",
            "Manutenção": "🔧  Manutenção",
            "Financeiro": "💰  Financeiro",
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
elif page == "Manutenção":
    show_maintenance_page(
        list_vehicles(), st.session_state.get("selected_vehicle_for_maintenance")
    )
elif page == "Financeiro":
    show_finance_page(list_vehicles())
