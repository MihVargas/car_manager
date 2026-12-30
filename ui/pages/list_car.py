import flet as ft


CARROS = [
    {
        "modelo": "GOL",
        "marca": "Volkswagen",
        "ano": "1993",
        "hodometro": "184.000 km",
        "motor": "1.6",
        "imagem": "/images/gol.jpg",
    },
    {
        "modelo": "SPACEFOX",
        "marca": "Volkswagen",
        "ano": "2012",
        "hodometro": "145.471 km",
        "motor": "1.6",
        "imagem": "/images/spacefox.jpg",
    },
]


def build_car_screen(colors: dict):
    car_cards = []

    for carro in CARROS:
        textos = [
            ft.Text(
                carro["modelo"],
                font_family="RajdhaniBold",
                weight=ft.FontWeight.BOLD,
                size=18,
                color=colors["text"],
            ),
            ft.Text(
                carro["marca"],
                size=14,
                color=colors["text"],
            ),
            ft.Text(
                f'Ano: {carro["ano"]}',
                size=13,
                color=colors["text"],
            ),
            ft.Text(
                f'Hodômetro: {carro["hodometro"]}',
                size=13,
                color=colors["text"],
            ),
            ft.Text(
                f'Motor: {carro["motor"]}',
                size=13,
                color=colors["text"],
            ),
        ]

        card = ft.Container(
            padding=15,
            bgcolor=colors["card"],
            border_radius=12,
            content=ft.Row(
                spacing=15,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[
                    ft.Image(
                        src=carro["imagem"],
                        width=120,
                        height=80,
                        fit=ft.BoxFit.COVER,
                    ),
                    ft.Column(
                        expand=True,
                        spacing=3,
                        controls=textos,
                    ),
                ],
            ),
        )

        car_cards.append(card)

    return ft.ListView(
        expand=True,
        spacing=10,
        padding=5,
        controls=car_cards,
    )