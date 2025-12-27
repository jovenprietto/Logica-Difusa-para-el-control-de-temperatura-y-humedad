import numpy as np
import skfuzzy as fuzz
from skfuzzy import control as ctrl
import serial
import time
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d import Axes3D

# --- 1. Definición de Variables Difusas ---
temperatura = ctrl.Antecedent(np.arange(0, 51, 1), 'temperatura')
humedad = ctrl.Antecedent(np.arange(0, 101, 1), 'humedad')

velocidad_ventilador = ctrl.Consequent(np.arange(0, 256, 1), 'velocidad_ventilador')
potencia_calefactor = ctrl.Consequent(np.arange(0, 256, 1), 'potencia_calefactor')

# --- 2. Funciones de Membresía ---
temperatura['frio'] = fuzz.trimf(temperatura.universe, [0, 0, 25])
temperatura['normal'] = fuzz.trimf(temperatura.universe, [24, 25, 26])
temperatura['caliente'] = fuzz.trimf(temperatura.universe, [25, 50, 50])

humedad['seco'] = fuzz.trimf(humedad.universe, [0, 0, 40])
humedad['confortable'] = fuzz.trimf(humedad.universe, [30, 50, 70])
humedad['humedo'] = fuzz.trimf(humedad.universe, [60, 100, 100])

velocidad_ventilador['bajo'] = fuzz.trimf(velocidad_ventilador.universe, [0, 0, 128])
velocidad_ventilador['medio'] = fuzz.trimf(velocidad_ventilador.universe, [80, 170, 255])
velocidad_ventilador['alto'] = fuzz.trimf(velocidad_ventilador.universe, [180, 255, 255])

potencia_calefactor['apagado'] = fuzz.trimf(potencia_calefactor.universe, [0, 0, 80])
potencia_calefactor['medio'] = fuzz.trimf(potencia_calefactor.universe, [40, 150, 220])
potencia_calefactor['alto'] = fuzz.trimf(potencia_calefactor.universe, [180, 255, 255])

# --- 3. Reglas Difusas ---
regla1 = ctrl.Rule(temperatura['caliente'] & humedad['humedo'],
                   [velocidad_ventilador['alto'], potencia_calefactor['apagado']])
regla2 = ctrl.Rule(temperatura['frio'] & humedad['seco'],
                   [velocidad_ventilador['bajo'], potencia_calefactor['alto']])
regla3 = ctrl.Rule(temperatura['normal'] & humedad['confortable'],
                   [velocidad_ventilador['bajo'], potencia_calefactor['apagado']])
regla4 = ctrl.Rule(temperatura['caliente'] & humedad['seco'],
                   [velocidad_ventilador['medio'], potencia_calefactor['apagado']])
regla5 = ctrl.Rule(temperatura['frio'] & humedad['humedo'],
                   [velocidad_ventilador['medio'], potencia_calefactor['medio']])
regla6 = ctrl.Rule(temperatura['normal'] & humedad['humedo'],
                   [velocidad_ventilador['medio'], potencia_calefactor['apagado']])
regla7 = ctrl.Rule(temperatura['frio'] & humedad['confortable'],
                   [velocidad_ventilador['bajo'], potencia_calefactor['alto']])

# --- 4. Creación del Sistema de Control ---
sistema_control = ctrl.ControlSystem([regla1, regla2, regla3, regla4, regla5, regla6, regla7])
controlador = ctrl.ControlSystemSimulation(sistema_control)

# --- 5. Gráficas de funciones de membresía ---
print("Mostrando funciones de membresía...")
temperatura.view()
plt.title("Funciones de Membresía - Temperatura")

humedad.view()
plt.title("Funciones de Membresía - Humedad")

velocidad_ventilador.view()
plt.title("Funciones de Membresía - Velocidad del Ventilador")

potencia_calefactor.view()
plt.title("Funciones de Membresía - Potencia del Calefactor")

plt.show()

# --- 6. Comunicación Serial y registro de datos ---
temps, hums, fans, heaters = [], [], [], []

try:
    arduino = serial.Serial(port='COM4', baudrate=9600, timeout=1)
    time.sleep(2)
    print("Conexión con Arduino establecida.")

    inicio = time.time()
    while True:
        if arduino.in_waiting > 0:
            linea_datos = arduino.readline().decode('utf-8').rstrip()

            if linea_datos.startswith("T:"):
                try:
                    partes = linea_datos.split(',')
                    temp_val = float(partes[0].split(':')[1])
                    hum_val = float(partes[1].split(':')[1])

                    controlador.input['temperatura'] = temp_val
                    controlador.input['humedad'] = hum_val
                    controlador.compute()

                    fan_output = int(controlador.output['velocidad_ventilador'])
                    heater_output = int(controlador.output['potencia_calefactor'])

                    print(f"Temp={temp_val}°C, Hum={hum_val}%, Ventilador={fan_output}, Calefactor={heater_output}")

                    comando = f"<{fan_output},{heater_output}>\n"
                    arduino.write(comando.encode())

                    # Guardar datos para graficar después
                    temps.append(temp_val)
                    hums.append(hum_val)
                    fans.append(fan_output)
                    heaters.append(heater_output)

                    # Parar después de 30 segundos para análisis
                    if time.time() - inicio > 30:
                        break

                except Exception as e:
                    print(f"Error procesando datos: {e}. Datos recibidos: {linea_datos}")

        time.sleep(0.1)

except serial.SerialException as e:
    print(f"Error al abrir el puerto serial: {e}")

except KeyboardInterrupt:
    print("Programa terminado manualmente.")

finally:
    if 'arduino' in locals() and arduino.is_open:
        arduino.close()
        print("Puerto cerrado correctamente.")

# --- 7. Gráficas de comportamiento en tiempo real ---
if temps:
    plt.figure()
    plt.plot(temps, label='Temperatura (°C)')
    plt.plot(hums, label='Humedad (%)')
    plt.title("Lecturas del Sensor")
    plt.xlabel("Tiempo (muestras)")
    plt.legend()
    plt.grid(True)

    plt.figure()
    plt.plot(fans, label='Velocidad Ventilador')
    plt.plot(heaters, label='Potencia Calefactor')
    plt.title("Respuestas del Controlador Difuso")
    plt.xlabel("Tiempo (muestras)")
    plt.legend()
    plt.grid(True)
    plt.show()

# --- 8. Superficies de Control ---
print("Generando superficies de control...")

# Nuevo simulador limpio (importante)
controlador_superficie = ctrl.ControlSystemSimulation(sistema_control)

temp_range = np.arange(0, 51, 5)
hum_range = np.arange(0, 101, 5)
x, y = np.meshgrid(temp_range, hum_range)
z_fan = np.zeros_like(x)
z_heat = np.zeros_like(x)

for i in range(x.shape[0]):
    for j in range(x.shape[1]):
        try:
            controlador_superficie.input['temperatura'] = x[i, j]
            controlador_superficie.input['humedad'] = y[i, j]
            controlador_superficie.compute()

            z_fan[i, j] = controlador_superficie.output['velocidad_ventilador']
            z_heat[i, j] = controlador_superficie.output['potencia_calefactor']

        except Exception:
            # En caso de error, dejar en cero para evitar KeyError
            z_fan[i, j] = 0
            z_heat[i, j] = 0

# Superficie del ventilador
fig = plt.figure()
ax = fig.add_subplot(111, projection='3d')
ax.plot_surface(x, y, z_fan, cmap='viridis')
ax.set_xlabel('Temperatura (°C)')
ax.set_ylabel('Humedad (%)')
ax.set_zlabel('Velocidad Ventilador')
plt.title("Superficie de Control - Ventilador")
plt.show()

# Superficie del calefactor
fig = plt.figure()
ax = fig.add_subplot(111, projection='3d')
ax.plot_surface(x, y, z_heat, cmap='plasma')
ax.set_xlabel('Temperatura (°C)')
ax.set_ylabel('Humedad (%)')
ax.set_zlabel('Potencia Calefactor')
plt.title("Superficie de Control - Calefactor")
plt.show()