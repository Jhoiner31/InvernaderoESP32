import os
import flet as ft
from funciones import *
import controlador

colores = aj.COLORES

ASSETS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets")


def main(page: ft.Page):
    page.title = "Invernadero inteligente - Panel de control"
    page.window.icon = os.path.join(ASSETS, "icon.ico")
    page.theme_mode = ft.ThemeMode.DARK
    page.theme = ft.Theme(font_family=aj.FUENTE)
    page.bgcolor = colores["fondo"]
    page.padding = 0
    page.window.width = 1260
    page.window.height = 820
    page.window.min_width = 1100
    page.window.min_height = 760

    pestanas = ft.Tabs(
        length=2,
        selected_index=0,
        expand=True,
        content=ft.Column(
            expand=True,
            spacing=0,
            controls=[
                ft.TabBar(tabs=[ft.Tab(label="Monitor"), ft.Tab(label="Historial")]),
                ft.TabBarView(
                    expand=True,
                    controls=[
                        ft.Container(content=crear_monitor(), padding=10),
                        ft.Container(content=crear_historial(), padding=10),
                    ],
                ),
            ],
        ),
    )

    page.add(
        ft.Column(
            controls=[crear_barra_superior(), crear_banner(), pestanas],
            spacing=0,
            expand=True,
        )
    )

    controlador.iniciar(page)


ft.run(main, assets_dir="assets")
