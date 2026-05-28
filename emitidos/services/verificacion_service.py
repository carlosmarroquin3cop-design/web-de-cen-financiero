import os 
import json 
from datetime import datetime

from config.settings import DOWNLOADS_EMITIDOS
from services.file_service import sanitize_identifier
from services.progress_service import cargar_progreso

JSON_VERIFICACION = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..", "data", "progress", "verificacion_descargas.json")
)

MESES = {
    1: "Enero",
    2: "Febrero",
    3: "Marzo",
    4: "Abril",
    5: "Mayo",
    6: "Junio",
    7: "Julio",
    8: "Agosto",
    9: "Septiembre",
    10: "Octubre",
    11: "Noviembre",
    12: "Diciembre",
}

def _rutas_fechas(fecha):
    dt = datetime.strptime(fecha, "%d/%m/%Y")

    carpeta_dia = os.path.join(
        DOWNLOADS_EMITIDOS,
        str(dt.year),
        MESES[dt.month],
        f"{dt.day:02d}", 
    )
    return {
        "base": carpeta_dia,
        "PDF": os.path.join(carpeta_dia, "PDF"),
        "XML": os.path.join(carpeta_dia, "XML"),
    }


def _archivo_existe(carpeta, identificador, extension):
    if not os.path.isdir(carpeta):
        return False

    base = sanitize_identifier(identificador)
    if not base:
        return False

    for nombre in os.listdir(carpeta):
        nombre_lower = nombre.lower()
        if not nombre_lower.endswith(extension):
            continue

        nombre_base = os.path.splitext(nombre)[0]
        if nombre_base == base or nombre_base.startswith(f"{base}-"):
            return True

    return False


def verificar_descargas_progreso():
    progreso = cargar_progreso()
    fechas = progreso.get("fechas_procesadas", {})
    reporte = {
        "generado_en": datetime.now().isoformat(),
        "resumen": {
            "fechas": 0,
            "ids_revisados": 0,
            "ids_sin_archivos": 0,
            "ids_incompletos": 0,
        },
        "fechas": [],
    }

    resumen = reporte["resumen"]

    for fecha, datos in fechas.items():
        ids = datos.get("processed_ids", [])
        rutas = _rutas_fecha(fecha)

        resumen["fechas"] += 1
        resumen["ids_revisados"] += len(ids)

        resultado_fecha = {
            "fecha": fecha,
            "carpeta_revisada": rutas["base"],
            "carpeta_pdf": rutas["PDF"],
            "carpeta_xml": rutas["XML"],
            "ids_revisados": len(ids),
            "ids_sin_archivos": [],
            "ids_incompletos": [],
        }

        if not ids:
            reporte["fechas"].append(resultado_fecha)
            continue

        faltantes_totales = []
        incompletos = []

        for identificador in ids:
            tiene_pdf = _archivo_existe(rutas["PDF"], identificador, ".pdf")
            tiene_xml = _archivo_existe(rutas["XML"], identificador, ".xml")

            if not tiene_pdf and not tiene_xml:
                faltantes_totales.append(identificador)
            elif not tiene_pdf or not tiene_xml:
                incompletos.append({
                    "id": identificador,
                    "pdf": "OK" if tiene_pdf else "FALTA",
                    "xml": "OK" if tiene_xml else "FALTA",
                })

        resumen["ids_sin_archivos"] += len(faltantes_totales)
        resumen["ids_incompletos"] += len(incompletos)

        resultado_fecha["ids_sin_archivos"] = faltantes_totales
        resultado_fecha["ids_incompletos"] = incompletos
        reporte["fechas"].append(resultado_fecha)

    os.makedirs(os.path.dirname(JSON_VERIFICACION), exist_ok=True)
    with open(JSON_VERIFICACION, "w", encoding="utf-8") as f:
        json.dump(reporte, f, indent=4, ensure_ascii=False)

    return resumen