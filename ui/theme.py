import flet as ft


THEMES = {
    "light": {
        "background": "#F3F5F7",
        "bar": "#142B3B",
        "card": "#FFFFFF",
        "accent": "#FFB300",
        "text": "#142B3B",
        "icon": "#FFFFFF",
    },
    "dark": {
        "background": "#101820",
        "bar": "#1B2A35",
        "card": "#1B2A35",
        "accent": "#FFB300",
        "text": "#F3F5F7",
        "icon": "#FFFFFF",
    },
}

ICON_SIZE_MENU = 33


def get_colors(page: ft.Page) -> dict:
    theme_name = "dark" if page.theme_mode == ft.ThemeMode.DARK else "light"
    return THEMES[theme_name]


def apply_theme(page: ft.Page, is_dark: bool) -> None:
    colors = THEMES["dark" if is_dark else "light"]

    page.theme_mode = ft.ThemeMode.DARK if is_dark else ft.ThemeMode.LIGHT
    page.bgcolor = colors["background"]

    page.appbar.bgcolor = colors["bar"]
    page.appbar.color = colors["icon"]

    page.bottom_appbar.bgcolor = colors["bar"]

    page.floating_action_button.bgcolor = colors["accent"]
    page.floating_action_button.foreground_color = colors["bar"]