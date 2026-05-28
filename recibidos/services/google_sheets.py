from config.settings import *
from core.imports import *

_HAVE_GS_LIBS = True
try:
    import gspread
    from google.oauth2.service_account import Credentials

except Exception:
    _HAVE_GS_LIBS = False

_GS_WORKSHEET = None

def _connect_sheet():
    global _GS_WORKSHEET
    if not _HAVE_GS_LIBS:
        logging.warning("gspread/google-auth no estan instalados; se omite la escritura en sheets")
        return None
    if not SHEETS_CREDENTIALS or not SPREADSHEET_ID:
        logging.warning("SPREADSHEETS_ID no esta definida; se omite...")
        return None 
    if _GS_WORKSHEET is not None:
        return _GS_WORKSHEET

    try:

        try:
            client = gspread.service_account(filename=SHEETS_CREDENTIALS)

        except Exception:
            scopes = ['https://www.googleapis.com/auth/spreadsheets']
            creds = Credentials.from_service_account_file(SHEETS_CREDENTIALS, scopes=scopes)
            client = gspread.authorize(creds)

        sh = client.open_by_key(SPREADSHEET_ID)
        ws = sh.worksheet(WORKSHEET_NAME)
        _GS_WORKSHEET = ws
        logging.info("Conectado a Google Sheet correctamente")
        return ws
    except Exception as e:
        logging.error(f"Error conectando a Google Sheets: {e}")
        return None
    

def append_row_to_sheet(row_values, max_retries=3):

    ws = _connect_sheet()
    if ws is None:
        logging.debug("Wrksheet no diponible; fila no sera escrita.")
        return False
    
    attempt = 0
    backoff = 1
    while attempt < max_retries:
        try:

            data = ws.get_all_values()
            next_row = len(data) + 1
            if next_row == 1:
                next_row = 2

            num_cols = len(row_values)
            range_start = f'A{next_row}'
            range_end = f'{chr(65 + num_cols - 1)}{next_row}'
            table_range = f'{range_start}:{range_end}'

            ws.update(table_range, [row_values], value_input_option='USER_ENTERED')
            logging.info(f"Fila añadida a Google Sheets en rango {table_range}")
            return True
        except Exception as e:
            attempt += 1
            logging.warning(f"Error escribiendo en sheets (intento {attempt}): {e}")
            time.sleep(backoff)
            backoff *= 2

    logging.error("No se pudo escribir en Google Sheets después de varios intentos.")
    return False

def extract_row_data(fila, fecha, pagina, archivos_procesados, identificador=None, nota="" ):


    cols = [''] * 11
    try: 
        tdf = fila.find_elements(By.TAG_NAME, 'td')

        base_idx = 2
        for i in range(11):
            idx = base_idx + i
            try:
                cols[i] = tds[idx].text.strip()
            except Exception:
                cols[i] = ""
    except Exception as e:
        logging.error(f"Error extrayendo datos de fila: {e}")
        
    timestamp = datetime.now().isoformat()
    fecha_str = fecha
    identificador_val = identificador if identificador else (cols[0] if cols else "")

    # NOTE: cols[4] (numero_documento) intentionally omitted because it duplicates the identificador
    row = [
        timestamp, #timestamp
        fecha_str, # 2 fecha
        identificador_val, # 3 identificador
        cols[0], # 4 emisor
        cols[1], # 5 emisor_nombre
        cols[2], # 6 tipo_documento
        cols[3], # 7 cufe 
        cols[4], # 8 valor_total
        cols[5], # 9 estado_negocio
        cols[6], # 10 fecha_documento
        cols[7], # 11 fecha_vencimiento
        cols[8], # 12 archivos_procesados
        archivos_procesados,
        #13 estado will be appended by caller
    ]
    return row
