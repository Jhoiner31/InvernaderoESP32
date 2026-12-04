"""Conecta la interfaz con el ESP32 (Wokwi) por MQTT.

- Recibe: sensores, estado de actuadores, alertas y conexion.
- Envia: modo, actuadores (manual) y umbrales.
Requiere:  pip install paho-mqtt
"""
import csv
import json
import os
import threading
import time
import traceback
from collections import deque
from datetime import datetime

import flet as ft
import flet_charts as fch
import paho.mqtt.client as mqtt

import ajustes as aj
from funciones import ui, evaluar_estado

colores = aj.COLORES

# ---------- MQTT (deben coincidir con firmware/config.py) ----------
BROKER = "test.mosquitto.org"
PUERTO = 1883
CLIENT_ID = "flet_gui_invernadero_utp_g105"   # distinto al del ESP32
P = "invernadero_utp_g105"
T_SENSORES = f"{P}/sensores"
T_ACTUADORES = f"{P}/actuadores/estado"
T_ALERTAS = f"{P}/alertas"
T_CONEXION = f"{P}/conexion"
T_CMD_MODO = f"{P}/cmd/modo"
T_CMD_UMBRALES = f"{P}/cmd/umbrales"
T_CMD_ACT = {
    "bomba": f"{P}/cmd/bomba",
    "ventilador": f"{P}/cmd/ventilador",
    "luz": f"{P}/cmd/luz",
}

# ---------- Graficas e historial ----------
INTERVALO = 2                  # s entre lecturas del ESP32
GUARDAR_CADA = 10              # s entre registros del historial
ARCHIVO_CSV = "lecturas.csv"
# nombre en el dropdown -> (clave, indice en la tupla, ymin, ymax)
VARIABLES = {
    "Temperatura (°C)": ("temp", 1, 0, 50),
    "Humedad del aire (%)": ("hum_aire", 2, 0, 100),
    "Humedad del suelo (%)": ("hum_suelo", 3, 0, 100),
    "Luz (%)": ("luz", 4, 0, 100),
}
SEG_RANGO = {"1 min": 60, "10 min": 600, "1 h": 3600}
SEG_HISTORIAL = {"Última hora": 3600, "Últimas 24 h": 86400,
                 "Últimos 7 días": 7 * 86400, "Todo": None}
LIMITES = {c: (mn, mx, nombre) for c, nombre, _u, mn, mx in aj.UMBRALES_CAMPOS}


def _celda(texto):
    return ft.DataCell(ft.Text(texto, size=13, color=colores["texto"]))


def _cargar_csv():
    filas = []
    if not os.path.exists(ARCHIVO_CSV):
        return filas
    with open(ARCHIVO_CSV, newline="") as f:
        for r in csv.reader(f):
            try:
                filas.append(tuple(float(x) if x != "" else None for x in r))
            except ValueError:
                pass
    return filas


def iniciar(page: ft.Page):
    umbrales = dict(aj.UMBRALES_INICIALES)
    est = {"modo": "auto", "act": {}, "ultimo_dato": 0.0,
           "esp": "", "ultimo_guardado": 0.0}
    buffer = deque(maxlen=3600 // INTERVALO)   # lecturas recientes (monitor)
    lecturas = _cargar_csv()                   # historial completo

    cliente = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id=CLIENT_ID)

    # ------------------------------------------------ utilidades
    def act(control):
        try:
            control.update()
        except Exception:
            traceback.print_exc()

    def poner_indicador(fila, texto, color):
        fila.controls[0].bgcolor = color
        fila.controls[1].value = texto
        act(fila)

    def poner_esp(texto, color):
        if est["esp"] != texto:
            est["esp"] = texto
            poner_indicador(ui["esp"], texto, color)

    def evento(nombre, valor="", alerta=False):
        tabla = ui["tabla_eventos"]
        fila = ft.DataRow(
            cells=[_celda(datetime.now().strftime("%d/%m/%Y %H:%M:%S")),
                   _celda(nombre), _celda(str(valor))],
            color=colores["fila_alerta"] if alerta else None,
        )
        tabla.rows.insert(0, fila)
        del tabla.rows[100:]
        act(tabla)

    def publicar(topico, mensaje):
        cliente.publish(topico, mensaje)

    # ------------------------------------------------ monitor (grafica)
    def dibujar_monitor(_e=None):
        _, idx, ymin, ymax = VARIABLES[ui["dd_var"].value]
        n = SEG_RANGO[ui["dd_rango"].value] // INTERVALO
        datos = [r[idx] for r in list(buffer)[-n:]]
        base = n - len(datos)
        puntos = [fch.LineChartDataPoint(base + i, v)
                  for i, v in enumerate(datos) if v is not None]
        if not puntos:
            puntos = [fch.LineChartDataPoint(0, ymin)]
        g = ui["graf_monitor"]
        g.data_series[0].points = puntos
        g.max_x = n - 1
        g.min_y, g.max_y = ymin, ymax
        g.left_axis.title = ft.Text(ui["dd_var"].value, color=colores["tenue"])
        g.bottom_axis.label_spacing = max(1, n // 10)
        g.vertical_grid_lines.interval = max(1, n // 10)
        act(g)

    # ------------------------------------------------ historial
    def refrescar_historial(_e=None):
        _, idx, ymin, ymax = VARIABLES[ui["hist_var"].value]
        seg = SEG_HISTORIAL[ui["hist_rango"].value]
        desde = time.time() - seg if seg else 0
        filas = [r for r in lecturas if r[0] >= desde]
        valores = [r[idx] for r in filas if r[idx] is not None]

        if valores:
            ui["hist_min"].value = f"{min(valores):.1f}"
            ui["hist_max"].value = f"{max(valores):.1f}"
            ui["hist_prom"].value = f"{sum(valores) / len(valores):.1f}"
        else:
            for k in ("hist_min", "hist_max", "hist_prom"):
                ui[k].value = "--"
        for k in ("hist_min", "hist_max", "hist_prom"):
            act(ui[k])

        paso = max(1, len(valores) // 300)
        pts = valores[::paso]
        g = ui["hist_graf"]
        g.data_series[0].points = (
            [fch.LineChartDataPoint(i, v) for i, v in enumerate(pts)]
            or [fch.LineChartDataPoint(0, ymin)])
        g.max_x = max(1, len(pts) - 1)
        g.min_y, g.max_y = ymin, ymax
        g.left_axis.title = ft.Text(ui["hist_var"].value, color=colores["tenue"])
        g.bottom_axis.label_spacing = max(1, len(pts) // 10)
        g.vertical_grid_lines.interval = max(1, len(pts) // 10)
        act(g)

        def f(v):
            return "--" if v is None else f"{v:.1f}"
        tabla = ui["hist_tabla"]
        tabla.rows = [
            ft.DataRow(cells=[
                _celda(datetime.fromtimestamp(r[0]).strftime("%d/%m/%Y %H:%M:%S")),
                _celda(f(r[1])), _celda(f(r[2])), _celda(f(r[3])), _celda(f(r[4])),
            ])
            for r in reversed(filas[-100:])
        ]
        act(tabla)

    # ------------------------------------------------ mensajes recibidos
    def proc_sensores(d):
        est["ultimo_dato"] = time.time()
        poner_esp("ESP32: conectado", colores["ok"])

        temp, aire = d.get("temp"), d.get("hum_aire")
        suelo, luz = d.get("hum_suelo"), d.get("luz")
        for clave, valor in (("temp", temp), ("hum_aire", aire),
                             ("hum_suelo", suelo), ("luz", luz)):
            if valor is not None:   # el DHT22 puede fallar y mandar null
                ui["tarjetas"][clave].actualizar(
                    valor, evaluar_estado(clave, valor, umbrales))

        fila = (time.time(), temp, aire, suelo, luz)
        buffer.append(fila)
        if fila[0] - est["ultimo_guardado"] >= GUARDAR_CADA:
            est["ultimo_guardado"] = fila[0]
            lecturas.append(fila)
            with open(ARCHIVO_CSV, "a", newline="") as f:
                csv.writer(f).writerow(["" if v is None else v for v in fila])
        dibujar_monitor()

        # ocultar el banner cuando ya no hay nada critico
        critico = ((suelo is not None and suelo < aj.CRIT_SUELO) or
                   (temp is not None and temp > aj.CRIT_TEMP))
        if ui["banner"].visible and not critico:
            ui["banner"].visible = False
            act(ui["banner"])

    def proc_actuadores(d):
        modo = d.get("modo", "auto")
        for clave, sw in ui["switches"].items():
            nuevo = bool(d.get(clave))
            sw.value = nuevo
            sw.disabled = modo != "manual"
            act(sw)
            anterior = est["act"].get(clave)
            if anterior is not None and anterior != nuevo:
                evento(aj.TEXTO_ACTUADORES[clave][0 if nuevo else 1],
                       "ON" if nuevo else "OFF")
            est["act"][clave] = nuevo
        if modo != est["modo"]:
            evento("Modo cambiado", modo)
            est["modo"] = modo
        ui["modo"].value = modo
        act(ui["modo"])

    def proc_alerta(d):
        tipo, valor = d.get("tipo", "?"), d.get("valor", "")
        nombre = aj.NOMBRES_ALERTA.get(tipo, tipo)
        unidad = "°C" if tipo == "temp_alta" else "%"
        ui["banner_texto"].value = f"ALERTA: {nombre} ({valor} {unidad})"
        ui["banner"].visible = True
        act(ui["banner"])
        evento(nombre, f"{valor} {unidad}", alerta=True)

    def proc_conexion(texto):
        if texto == "online":
            poner_esp("ESP32: conectado", colores["ok"])
        else:
            poner_esp("ESP32: desconectado", colores["crit"])

    # ------------------------------------------------ callbacks de paho
    def al_conectar(c, userdata, flags, rc, props):
        if rc.is_failure:
            return
        c.subscribe([(T_SENSORES, 0), (T_ACTUADORES, 0),
                     (T_ALERTAS, 0), (T_CONEXION, 0)])
        poner_indicador(ui["broker"], "Broker MQTT: conectado", colores["ok"])

    def al_desconectar(c, userdata, flags, rc, props):
        poner_indicador(ui["broker"], "Broker MQTT: desconectado", colores["crit"])

    def al_mensaje(c, userdata, msg):
        try:
            texto = msg.payload.decode(errors="ignore")
            if msg.topic == T_SENSORES:
                proc_sensores(json.loads(texto))
            elif msg.topic == T_ACTUADORES:
                proc_actuadores(json.loads(texto))
            elif msg.topic == T_ALERTAS:
                proc_alerta(json.loads(texto))
            elif msg.topic == T_CONEXION:
                proc_conexion(texto)
        except Exception:
            traceback.print_exc()

    cliente.on_connect = al_conectar
    cliente.on_disconnect = al_desconectar
    cliente.on_message = al_mensaje

    # ------------------------------------------------ eventos de la interfaz
    # Modo
    ui["modo"].on_select = lambda e: publicar(T_CMD_MODO, e.control.value)

    # Interruptores (solo activos en modo manual)
    for clave, sw in ui["switches"].items():
        sw.on_change = (lambda e, c=clave:
                        publicar(T_CMD_ACT[c], "1" if e.control.value else "0"))

    # Banner
    def cerrar_banner(_e):
        ui["banner"].visible = False
        act(ui["banner"])
    ui["banner_cerrar"].on_click = cerrar_banner

    # Filtros de grafica e historial
    ui["dd_var"].on_select = dibujar_monitor
    ui["dd_rango"].on_select = dibujar_monitor
    ui["hist_var"].on_select = refrescar_historial
    ui["hist_rango"].on_select = refrescar_historial

    # Umbrales: slider <-> campo de texto
    def slider_a_campo(e, clave):
        ui["campos"][clave].value = str(int(e.control.value))
        act(ui["campos"][clave])

    def campo_a_slider(e, clave):
        mn, mx, nombre = LIMITES[clave]
        try:
            v = int(float(e.control.value))
        except ValueError:
            ui["error"].value = f"{nombre}: valor no numérico"
        else:
            if mn <= v <= mx:
                ui["error"].value = ""
                ui["sliders"][clave].value = v
                act(ui["sliders"][clave])
            else:
                ui["error"].value = f"{nombre}: debe estar entre {mn} y {mx}"
        act(ui["error"])

    for clave in LIMITES:
        ui["sliders"][clave].on_change = lambda e, c=clave: slider_a_campo(e, c)
        ui["campos"][clave].on_submit = lambda e, c=clave: campo_a_slider(e, c)
        ui["campos"][clave].on_blur = lambda e, c=clave: campo_a_slider(e, c)

    def aplicar_umbrales(_e):
        nuevos = {}
        for clave, (mn, mx, nombre) in LIMITES.items():
            try:
                v = int(float(ui["campos"][clave].value))
            except ValueError:
                ui["error"].value = f"{nombre}: valor no numérico"
                act(ui["error"])
                return
            if not mn <= v <= mx:
                ui["error"].value = f"{nombre}: debe estar entre {mn} y {mx}"
                act(ui["error"])
                return
            nuevos[clave] = v
        ui["error"].value = ""
        act(ui["error"])
        umbrales.update(nuevos)
        publicar(T_CMD_UMBRALES, json.dumps(nuevos))
        evento("Umbrales actualizados", json.dumps(nuevos))
    ui["aplicar"].on_click = aplicar_umbrales

    # ------------------------------------------------ reloj y vigilancia
    def bucle():
        n = 0
        while True:
            ui["reloj"].value = datetime.now().strftime("%d/%m/%Y  %H:%M:%S")
            act(ui["reloj"])
            if est["ultimo_dato"] and time.time() - est["ultimo_dato"] > 10:
                poner_esp("ESP32: sin datos", colores["aviso"])
            n += 1
            if n % 10 == 0:
                refrescar_historial()
            time.sleep(1)

    refrescar_historial()
    cliente.reconnect_delay_set(1, 10)
    cliente.connect_async(BROKER, PUERTO, 60)
    cliente.loop_start()
    threading.Thread(target=bucle, daemon=True).start()
