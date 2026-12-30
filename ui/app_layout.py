import flet as ft

from ui.theme import ICON_SIZE_MENU, get_colors


def build_appbar(theme_button: ft.Control) -> ft.AppBar:
    return ft.AppBar(
        title=ft.Text("Car Manager"),
        center_title=True,
        elevation_on_scroll=4,
        toolbar_height=70,
        automatically_imply_leading=False,
        actions=[theme_button],
    )


def _nav_button(
    page: ft.Page,
    icon: str,
    tooltip: str,
    route: str,
    icon_color: str,
) -> ft.IconButton:
    return ft.IconButton(
        icon=icon,
        icon_size=ICON_SIZE_MENU,
        icon_color=icon_color,
        tooltip=tooltip,
        on_click=lambda e: page.navigate(route),
    )


def build_bottom_appbar(page: ft.Page) -> ft.BottomAppBar:
    colors = get_colors(page)
    icon_color = colors["icon"]

    return ft.BottomAppBar(
        bgcolor=colors["bar"],
        shape=ft.CircularRectangleNotchShape(),
        content=ft.Row(
            controls=[
                ft.Row(
                    expand=True,
                    alignment=ft.MainAxisAlignment.SPACE_EVENLY,
                    controls=[
                        _nav_button(page, ft.Icons.HOME, "Início", "/", icon_color),
                        _nav_button(
                            page, ft.Icons.DIRECTIONS_CAR, "Carros", "/carros", icon_color
                        ),
                    ],
                ),
                ft.Container(width=72),  # espaço para o botão flutuante
                ft.Row(
                    expand=True,
                    alignment=ft.MainAxisAlignment.SPACE_EVENLY,
                    controls=[
                        _nav_button(
                            page, ft.Icons.BUILD, "Manutenções", "/manutencoes", icon_color
                        ),
                        _nav_button(
                            page,
                            ft.Icons.LOCAL_GAS_STATION,
                            "Abastecimentos",
                            "/abastecimentos",
                            icon_color,
                        ),
                    ],
                ),
            ],
        ),
    )


def build_floating_button(page: ft.Page) -> ft.FloatingActionButton:
    colors = get_colors(page)

    return ft.FloatingActionButton(
        icon=ft.Icons.ADD,
        bgcolor=colors["accent"],
        foreground_color=colors["bar"],
        shape=ft.CircleBorder(),
        tooltip="Cadastrar",
        on_click=lambda e: page.navigate("/cadastro"),
    )