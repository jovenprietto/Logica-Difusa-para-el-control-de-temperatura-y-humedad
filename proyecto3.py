import numpy as np
import skfuzzy as fuzz
from skfuzzy import control as ctrl
import serial
import time

# --- 1. Definición de Variables Difusas ---

temperatura = ctrl.Antecedent(np.arange(0, 51, 1), 'temperatura') 
humedad = ctrl.Antecedent(np.arange(0, 101, 1), 'humedad')       

velocidad_ventilador = ctrl.Consequent(np.arange(0, 256, 1), 'velocidad_ventilador')
potencia_calefactor = ctrl.Consequent(np.arange(0, 256, 1), 'potencia_calefactor')

# --- 2. Definición de Funciones de Membresía (Conjuntos Difusos) ---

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

# --- 3. Definición de Reglas Difusas ---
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

# --- 5. Comunicación Serial y Bucle Principal ---

try:
    arduino = serial.Serial(port='COM4', baudrate=9600, timeout=1)
    time.sleep(2) 
    print("Conexión con Arduino establecida.")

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

                    print(f"Lectura: Temp={temp_val}°C, Hum={hum_val}%")
                    print(f"Salida Difusa: Ventilador={fan_output}, Calefactor={heater_output}")

                    comando = f"<{fan_output},{heater_output}>\n"
                    arduino.write(comando.encode())

                except Exception as e:
                    print(f"Error procesando datos: {e}. Datos recibidos: {linea_datos}")
        
        time.sleep(0.1) 

except serial.SerialException as e:
    print(f"Error al abrir el puerto serial: {e}")

except KeyboardInterrupt:
    print("Programa terminado. Cerrando puerto.")
    if 'arduino' in locals() and arduino.is_open:
        arduino.close()