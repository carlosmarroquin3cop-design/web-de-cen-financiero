import json
import os
from datetime import datetime, timedelta

from config.settings import PROGRESS_FILE

def es_fecha_objetivo(fecha, fecha_objetivo):
    return fecha == fecha_objetivo

def cargar_json_progreso(ruta_progreso=PROGRESS_FILE):
    if not os.path.exists(ruta_progreso):
        return {
            "Ultima_ejecucion": datetime.now().isoformat(),
            "fechas_procesadas": {},
            "current_date": ""
        }

    with open(ruta_progreso, "r", encoding="utf-8") as f:
        contenido = f.read().strip()
        if not contenido:
            return {
                "Ultima_ejecucion": datetime.now().isoformat(),
                "fechas_procesadas": {},
                "current_date": ""
            }
        return json.loads(contenido)


def guardar_json_progreso(progreso, ruta_progreso=PROGRESS_FILE):
    os.makedirs(os.path.dirname(ruta_progreso), exist_ok=True)
    with open(ruta_progreso, "w", encoding="utf-8") as f:
        json.dump(progreso, f, indent=4, ensure_ascii=False)


def obtener_bloque_fechas(progreso):
    if "fechas_procesadas" in progreso:
        return progreso["fechas_procesadas"]
    if "processed_dates" in progreso:
        return progreso["processed_dates"]

    progreso["fechas_procesadas"] = {}
    return progreso["fechas_procesadas"]


def marcar_solo_fecha_pendiente(fecha_objetivo="01/01/2021", ruta_progreso=PROGRESS_FILE):
    progreso = cargar_json_progreso(ruta_progreso)
    fechas = obtener_bloque_fechas(progreso)

    for fecha, data in fechas.items():
        if es_fecha_objetivo(fecha, fecha_objetivo):
            data["completed"] = False
        else:
            data["completed"] = True

    progreso["current_date"] = fecha_objetivo
    guardar_json_progreso(progreso, ruta_progreso)
    return progreso


def generar_rango_fechas(fecha_inicial, fecha_final, formato="%d/%m/%Y"):
    inicio = datetime.strptime(fecha_inicial, formato)
    fin = datetime.strptime(fecha_final, formato)

    fecha_actual = inicio
    while fecha_actual <= fin:
        yield fecha_actual.strftime(formato)
        fecha_actual += timedelta(days=1)