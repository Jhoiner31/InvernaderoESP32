import flet as ft

import ajustes as aj
from componentes import caja, dibujar_graficas, TarjetaSensor, dropdown, tabla

colores = aj.COLORES

# Referencias a los controles que el controlador necesita actualizar.
# Se llena cuando se construye la interfaz (crear_*).
ui = {}


def evaluar_estado(variable, valor, umbrales):
    if variable == "temp":
        if valor > aj.CRIT_TEMP:
            return "crit"
        if valor > umbrales["temp_max"]:
            return "aviso"
        return "ok"

    if variable == "hum_suelo":
        if valor < aj.CRIT_SUELO:
            return "crit"
        if valor < umbrales["suelo_min"]:
            return "aviso"
        return "ok"

    if variable == "luz":
        if valor < umbrales["luz_min"]:
            return "aviso"
        return "ok"

    # humedad del aire
    if valor < 25 or valor > 90:
        return "crit"
    if valor < 40 or valor > 80:
        return "aviso"
    return "ok"


def indicador(texto, color=None):
    """Circulo de color (LED) + texto."""
    return ft.Row(
        controls=[
            ft.Container(width=12, height=12, border_radius=6,
                         bgcolor=color or colores["tenue"]),
            ft.Text(texto, size=13, color=colores["texto"]),
        ],
        spacing=8,
        tight=True,   # la fila ocupa solo lo necesario, no todo el ancho
    )


def crear_barra_superior():
    broker = indicador("Broker MQTT: conectando...")
    esp = indicador("ESP32: esperando datos")
    reloj = ft.Text("00/00/0000  00:00:00", size=15, color=colores["texto"])
    modos = dropdown("Modos", aj.MODOS, 180)
    ui.update(broker=broker, esp=esp, reloj=reloj, modo=modos)

    return ft.Container(
        content=ft.Row(
            controls=[
                ft.Text("Invernadero inteligente", size=20, weight=ft.FontWeight.BOLD,
                        color=colores["texto"]),
                broker,
                esp,
                ft.Container(expand=True),   # "resorte": empuja lo siguiente a la derecha
                reloj,
                modos,
            ],
            spacing=20,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
        ),
        bgcolor=colores["panel"],
        border=ft.Border.only(bottom=ft.BorderSide(1, colores["borde"])),
        padding=ft.Padding.symmetric(horizontal=16, vertical=10),
    )


def crear_banner():
    texto = ft.Text("ALERTA", size=15, weight=ft.FontWeight.BOLD, color="white")
    cerrar = ft.TextButton(content="Cerrar", style=ft.ButtonStyle(color="white"))
    banner = ft.Container(
        content=ft.Row(controls=[texto, ft.Container(expand=True), cerrar]),
        bgcolor=colores["crit"],
        padding=ft.Padding.symmetric(horizontal=16, vertical=6),
        visible=False,   # True-(Alerta encendida) False-(Alerta apagada)
    )
    ui.update(banner=banner, banner_texto=texto, banner_cerrar=cerrar)
    return banner


def crear_actuadores():
    filas = []
    switches = {}
    for clave, etiqueta in aj.ACTUADORES:
        # Arranca deshabilitado: el ESP32 empieza en modo auto
        sw = ft.Switch(value=False, disabled=True, active_color=colores["ok"])
        switches[clave] = sw
        filas.append(
            ft.Row(
                controls=[indicador(etiqueta), ft.Container(expand=True), sw],
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
            )
        )
    ui["switches"] = switches
    filas.append(ft.Text("Interruptores disponibles solo en modo manual",
                         size=11, color=colores["tenue"]))
    return caja("Actuadores", ft.Column(controls=filas, spacing=4))


def crear_umbrales():
    controles = []
    sliders, campos = {}, {}
    for clave, nombre, unidad, minimo, maximo in aj.UMBRALES_CAMPOS:
        valor = aj.UMBRALES_INICIALES[clave]
        slider = ft.Slider(min=minimo, max=maximo, value=valor,
                           divisions=maximo - minimo, expand=True,
                           active_color=colores["acento"])
        campo = ft.TextField(value=str(valor), width=64, text_align=ft.TextAlign.CENTER,
                             text_size=13, dense=True, bgcolor=colores["fondo"],
                             border_color=colores["borde"])
        sliders[clave], campos[clave] = slider, campo
        controles.append(ft.Text(f"{nombre} ({unidad})", size=12, color=colores["texto"]))
        controles.append(ft.Row(controls=[slider, campo], spacing=4))

    error = ft.Text("", size=11, color=colores["crit"])   # mensaje de error (vacio)
    aplicar = ft.Button(content="Aplicar", bgcolor=colores["acento"],
                        color="white", expand=True)
    controles.append(error)
    controles.append(ft.Row(controls=[aplicar]))
    ui.update(sliders=sliders, campos=campos, error=error, aplicar=aplicar)
    return caja("Umbrales del modo automático", ft.Column(controls=controles, spacing=2))


def crear_monitor():
    # (1) Fila de tarjetas
    tarjetas_sensor = {}
    for clave, titulo, unidad, maximo, decimales, estado in aj.SENSORES:
        tarjetas_sensor[clave] = TarjetaSensor(
            titulo=titulo,
            unidad=unidad,
            maximo=maximo,
            decimales=decimales,
            estado=estado,
            expand=True,
        )
    ui["tarjetas"] = tarjetas_sensor

    fila_tarjetas = ft.Row(controls=list(tarjetas_sensor.values()), spacing=10)

    # (2) Grafica con sus dos menus
    dd_var = dropdown("Variable", aj.VARIABLES, 245)
    dd_rango = dropdown("Rango", aj.RANGOS, 110)
    graf = dibujar_graficas()
    ui.update(dd_var=dd_var, dd_rango=dd_rango, graf_monitor=graf)

    grafica = caja(
        "Grafica en tiempo real",
        ft.Column(
            controls=[ft.Row(controls=[dd_var, dd_rango]), graf],
            expand=True,
        ),
        expand=3
    )

    # (3) Registro de eventos
    tabla_ev = tabla(["Fecha y hora", "Evento", "Valor"])
    ui["tabla_eventos"] = tabla_ev.controls[0]   # el DataTable
    ui["tabla_eventos"].column_spacing = 500
    eventos = caja("Registro de eventos", tabla_ev, expand=1)

    eventos.width = 1500

    columna_izquierda = ft.Column(controls=[fila_tarjetas, grafica, eventos],
                                  spacing=10, expand=True)

    #Menu de configuraciones

    ANCHO = 320
    ANCHO_BOTON = 40
    abierto = False

    def alternar(e):
        nonlocal abierto
        abierto = not abierto
        panel.width = ANCHO if abierto else 0
        boton.width = 0 if abierto else ANCHO_BOTON

    contenido_menu = ft.Container(
        width=ANCHO,
        padding=15,
        content=ft.Column(
            controls=[
                ft.IconButton(icon=ft.Icons.CHEVRON_RIGHT, on_click=alternar),
                crear_actuadores(),
                crear_umbrales()
            ],
            horizontal_alignment=ft.CrossAxisAlignment.END,
            scroll=ft.ScrollMode.AUTO
        )
    )

    panel = ft.Container(
        width=0,
        content=contenido_menu,
        animate=ft.Animation(300, ft.AnimationCurve.EASE_IN_OUT),
        clip_behavior=ft.ClipBehavior.HARD_EDGE,
        bgcolor=colores["panel"],
        border_radius=10
    )

    boton = ft.Container(
        bgcolor=colores["fondo"],
        width=ANCHO_BOTON,
        clip_behavior=ft.ClipBehavior.HARD_EDGE,
        content=ft.IconButton(icon=ft.Icons.SETTINGS, on_click=alternar),
        animate=ft.Animation(300, ft.AnimationCurve.EASE_IN_OUT),
        padding=ft.Padding.only(top=15),
    )

    return ft.Row(
        controls=[columna_izquierda,
                  ft.Row(controls=[panel, boton], spacing=0,
                         vertical_alignment=ft.CrossAxisAlignment.START)],
        spacing=10,
        vertical_alignment=ft.CrossAxisAlignment.START,
        expand=True,
    )


def tarjeta_resumen(titulo):
    "Cuadro pequeño con un dato resumen. Devuelve (contenedor, texto_del_valor)."
    valor = ft.Text("--", size=24, weight=ft.FontWeight.BOLD, color=colores["texto"])
    cont = ft.Container(
        content=ft.Column(
            controls=[ft.Text(titulo, size=13, color=colores["tenue"]), valor],
            spacing=4,
        ),
        bgcolor=colores["panel"],
        border_radius=8,
        padding=12,
        expand=True,
    )
    return cont, valor


def crear_historial():
    dd_var = dropdown("Variable", aj.VARIABLES, 245)
    dd_rango = dropdown("Rango", aj.RANGOS_HISTORIAL, 160)
    filtros = caja(
        "Filtros",
        ft.Row(controls=[dd_var, dd_rango, ft.Container(expand=True)], spacing=10),
    )

    c_min, v_min = tarjeta_resumen("Mínimo")
    c_max, v_max = tarjeta_resumen("Máximo")
    c_prom, v_prom = tarjeta_resumen("Promedio")
    resumen = ft.Column(
        controls=[c_min, c_max, c_prom],
        spacing=10,
        width=220,   
        horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
    )

    # Gráfica historial
    graf = dibujar_graficas()
    grafica = caja("Gráfica del historial", graf, expand=True)

    fila_grafica = ft.Row(
        controls=[grafica, resumen],
        spacing=10,
        vertical_alignment=ft.CrossAxisAlignment.STRETCH,
        expand=3,
    )

    # Tabla de lecturas
    tabla_h = tabla(aj.COLUMNAS_HISTORIAL)
    tabla_h.horizontal_alignment = ft.CrossAxisAlignment.STRETCH   
    lecturas = caja("Lecturas registradas", tabla_h, expand=2) 

    ui.update(hist_var=dd_var, hist_rango=dd_rango, hist_graf=graf,
              hist_tabla=tabla_h.controls[0],
              hist_min=v_min, hist_max=v_max, hist_prom=v_prom)

    return ft.Column(
        controls=[filtros, fila_grafica, lecturas],
        spacing=10,
        expand=True,
        horizontal_alignment=ft.CrossAxisAlignment.STRETCH, 
    )
