import flet as ft


def build_manutencoes_screen():
    return ft.Column(
        expand=True,
        alignment=ft.MainAxisAlignment.CENTER,
        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
        controls=[
            ft.Text("Manutenção", size=24, weight=ft.FontWeight.BOLD),
            ft.Text("Em construção", size=18),
        ],
    )