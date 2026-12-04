# Invernadero Automatizado con ESP32

Sistema de monitoreo y control de un invernadero automatizado, desarrollado mediante la simulación de una ESP32 en Wokwi. El proyecto permite supervisar diferentes condiciones ambientales y controlar los actuadores mediante una interfaz gráfica, utilizando MQTT para la comunicación entre los componentes.

# Objetivo del proyecto

Desarrollar un sistema de invernadero automatizado que permita monitorear las condiciones ambientales, controlar diferentes actuadores y visualizar la información mediante una interfaz gráfica.

# Tecnologías utilizadas

- **ESP32:** Unidad principal encargada del control del sistema.
- **MicroPython:** Lenguaje utilizado para programar la ESP32.
- **Wokwi:** Plataforma utilizada para simular el circuito electrónico.
- **MQTT:** Protocolo utilizado para la comunicación entre la ESP32 y la interfaz.
- **Python:** Lenguaje utilizado para desarrollar la aplicación de escritorio.
- **Flet:** Herramienta utilizada para crear la interfaz gráfica.

# Componentes del proyecto

## Sensores
- DHT22: permite medir la temperatura y humedad del ambiente.
- Potenciometro: Se uso para simular la cantidad de luz

## Actuadores
- Bomba de agua: utilizada para el riego.
- Ventilador: utilizado para regular la temperatura.
- Luz de crecimiento: utilizada para proporcionar iluminación.
- Buzzer: utilizado para generar alertas.

# Funcionamiento del sistema

El sistema obtiene información de los sensores conectados a la ESP32 y utiliza estos datos para determinar las acciones necesarias.

El invernadero cuenta con dos modos de funcionamiento:

- **Modo automático:** el sistema controla los actuadores según las condiciones ambientales y los valores configurados.
- **Modo manual:** permite al usuario controlar los actuadores directamente desde la interfaz gráfica.

# Comunicación MQTT

La comunicación entre la ESP32 y la interfaz gráfica se realiza mediante MQTT.

A través de este protocolo se envían las mediciones de los sensores y se reciben las instrucciones para controlar los actuadores.

## Interfaz gráfica

El proyecto cuenta con una aplicación de escritorio desarrollada en Python utilizando Flet.

Entre sus principales funciones se encuentran:

- Visualización de las mediciones de los sensores.
- Gráficas de las condiciones ambientales.
- Historial de mediciones.
- Control manual de los actuadores.
- Configuración de los valores de funcionamiento.
- Visualización de alertas y estados de conexión.

## Simulación en Wokwi

El circuito electrónico y el funcionamiento de la ESP32 fueron desarrollados mediante Wokwi.

Puedes acceder a la simulación a través del siguiente enlace:

[Simulación del Invernadero en Wokwi](https://wokwi.com/projects/479639981254297601)

# Instalación y ejecución

### 1. Clonar el repositorio

```bash
git clone https://github.com/Jhoiner31/InvernaderoESP32.git
```

### 2. Instalar las dependencias

```bash
pip install flet paho-mqtt
```

### 3. Configurar el proyecto

Revisar los archivos de configuración y establecer los datos necesarios para la conexión.

### 4. Ejecutar la interfaz

Desde la carpeta `interfaz_flet`, ejecutar:

```bash
python main.py
```