import flet as ft


def build_abastecimentos_screen():
    return ft.Column(
        expand=True,
        alignment=ft.MainAxisAlignment.CENTER,
        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
        controls=[
            ft.Text("Abastecimentos", size=24, weight=ft.FontWeight.BOLD),
            ft.Text("Em construçãoooooo", size=18),
        ],
    )