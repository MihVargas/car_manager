import flet as ft

from components.app_layout import (
    apply_theme,
    build_appbar,
    build_bottom_appbar,
    build_floating_button,
    get_colors,
)
from views.list_abastecimento import build_abastecimentos_screen
from views.list_car import build_car_screen
from views.list_manutencao import build_manutencoes_screen
from views.home import build_home_screen


def build_construction_screen(title: str):
    return ft.Column(
        expand=True,
        alignment=ft.MainAxisAlignment.CENTER,
        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
        controls=[
            ft.Text(
                title,
                size=24,
                weight=ft.FontWeight.BOLD,
            ),
            ft.Text("Em construção", size=18),
        ],
    )


def main(page: ft.Page):
    page.title = "Car Manager"

    page.fonts = {
        "Rajdhani": "/fonts/Rajdhani-Regular.ttf",
        "RajdhaniBold": "/fonts/Rajdhani-Bold.ttf",
    }
    page.theme = ft.Theme(font_family="Rajdhani")

    content_host = ft.Container(expand=True)

    def render_route(e=None):
        colors = get_colors(page)

        if page.route == "/carros":
            content_host.content = build_car_screen(colors)
        elif page.route == "/abastecimentos":
            content_host.content = build_abastecimentos_screen()
        elif page.route == "/manutencoes":
            content_host.content = build_manutencoes_screen()
        elif page.route == "/cadastro":
            content_host.content = build_construction_screen("Cadastro")
        elif page.route == "/":
            content_host.content = build_home_screen()

        page.update()

    def change_theme(e):
        is_dark = page.theme_mode != ft.ThemeMode.DARK
        apply_theme(page, is_dark)
        theme_button.icon = (
            ft.Icons.DARK_MODE_ROUNDED
            if is_dark
            else ft.Icons.DARK_MODE_OUTLINED
        )
        render_route()

    theme_button = ft.IconButton(
        icon=ft.Icons.DARK_MODE_OUTLINED,
        icon_color=ft.Colors.WHITE,
        tooltip="Alternar tema",
        on_click=change_theme,
    )

    page.appbar = build_appbar(theme_button)
    page.bottom_appbar = build_bottom_appbar(page)
    page.floating_action_button = build_floating_button(page)
    page.floating_action_button_location = (
        ft.FloatingActionButtonLocation.CENTER_DOCKED
    )

    page.add(content_host)
    page.on_route_change = render_route

    apply_theme(page, is_dark=False)
    page.navigate("/")


ft.run(main, assets_dir="assets")
