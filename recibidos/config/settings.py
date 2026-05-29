import os

CURRENT_PROGRESS =  None

SPREADSHEET_ID= "1f1iIGntDZznzDvbx-lXffGQPXCnMX-GfICZ6v-akBdg"

WORKSHEET_NAME= "emitidos-agosto-diciembre"

PROJECT_ROOT = r"C:\Users\cmarroquin\Documents\ensayo pagina web para cen financiero"
RANGO_MESES = os.environ.get("CEN_RANGO_MESES", "AGOSTO_DICIEMBRE")

DOWNLOADS_EMITIDOS = os.path.join(PROJECT_ROOT, "Descargas Recibidos")

SHEETS_CREDENTIALS = r"C:\Users\cmarroquin\Documents\ensayo pagina web para cen financiero\recibidos\config\prueba-de-gmail-486215-df047e777bf9.json"

PROGRESS_FILE = os.path.join(
    PROJECT_ROOT,
    "recibidos",
    "data",
    "progress",
    "progress_enero_julio.json" if RANGO_MESES == "ENERO_JULIO" else "progressHistoricos2021.json",
)
