from core.imports import *

from services.google_sheets import append_row_to_sheet

from config.settings import DOWNLOADS_EMITIDOS

from services.file_service import (
    _file_is_stable,
    _is_temporary_download,
    crear_estructura_carpetas,
    detectar_tipo_archivo,
    sanitize_identifier,
)

from services.progress_service import actualizar_progreso_documento, obtener_ultimo_progreso


def _normalizar_texto(texto):
    texto = (texto or "").lower()
    reemplazos = {
        "á": "a", "é": "e", "í": "i", "ó": "o", "ú": "u",
        "ñ": "n", ".": "", "#": "", "\n": " ",
    }
    for origen, destino in reemplazos.items():
        texto = texto.replace(origen, destino)
    return " ".join(texto.split())


def _texto_celda(celda):
    try:
        boton = celda.find_element(By.TAG_NAME, "button")
        texto = boton.text.strip()
        if texto:
            return _limpiar_valor_sheets(texto)
    except Exception:
        pass
    return _limpiar_valor_sheets(celda.text.strip())


def _limpiar_valor_sheets(valor):
    valor = valor or ""
    texto_omitido = "COOPERATIVA MULTIACTIVA DE SERVICIOS SOLIDARIOS - COPSERVIR LTDA"
    return valor.replace(texto_omitido, "").strip()


def _indices_encabezados(driver):
    indices = {}
    try:
        headers = driver.find_elements(By.CSS_SELECTOR, "#table thead th")
        for idx, header in enumerate(headers):
            texto = _normalizar_texto(header.text)
            if texto:
                indices[texto] = idx
    except Exception:
        pass
    return indices


def _valor_por_encabezado(tds, indices, aliases, fallback_idx):
    for alias in aliases:
        alias_norm = _normalizar_texto(alias)
        for header, idx in indices.items():
            if alias_norm in header and idx < len(tds):
                return _texto_celda(tds[idx])
    if fallback_idx < len(tds):
        return _texto_celda(tds[fallback_idx])
    return ""


def _omitir_dato_no_necesario(valor):
    if valor.strip().upper() == "COOPERATIVA MULTIACTIVA DE SERVICIOS SOLIDARIOS - COPSERVIR LTDA":
        return ""
    return valor


def construir_fila_sheets(driver, fila_numero, fecha, pagina_actual, archivos_procesados, identificador, nota, estado):
    fila = driver.find_element(By.XPATH, f"//*[@id='table']/tbody/tr[{fila_numero}]")
    tds = fila.find_elements(By.TAG_NAME, "td")
    indices = _indices_encabezados(driver)

    emisor = _valor_por_encabezado(tds, indices, ["emisor", "identificacion del emisor"], 2)
    emisor_nombre = _valor_por_encabezado(tds, indices, ["nombre emisor", "razon social emisor"], 3)
    tipo_emisor = _valor_por_encabezado(tds, indices, ["tipo emisor"], 4)
    tipo_documento = _valor_por_encabezado(tds, indices, ["tipo documento"], 5)
    cufe = _valor_por_encabezado(tds, indices, ["cufe", "cude"], 7)
    valor_total = _valor_por_encabezado(tds, indices, ["valor total", "valor a pagar", "total"], 8)
    estado_negocio = _valor_por_encabezado(tds, indices, ["estado negocio", "estado"], 9)
    fecha_creacion = _valor_por_encabezado(tds, indices, ["fecha creacion"], 10)
    fecha_documento = _valor_por_encabezado(tds, indices, ["fecha documento"], 11)
    fecha_vencimiento = _valor_por_encabezado(tds, indices, ["fecha vencimiento"], 12)

    return [
        datetime.now().isoformat(),
        fecha,
        identificador or f"pagina{pagina_actual}-fila{fila_numero}",
        emisor,
        _omitir_dato_no_necesario(emisor_nombre),
        tipo_documento,
        cufe,
        valor_total,
        estado_negocio,
        fecha_documento,
        fecha_vencimiento,
        archivos_procesados,
        estado,
    ]


def obtener_identificador_fila(driver, fila_numero, pagina_actual=1):
    try:
        fila = driver.find_element(By.XPATH, f"//*[@id='table']/tbody/tr[{fila_numero}]")
        tds = fila.find_elements(By.TAG_NAME, "td")

        numero_documento = ""
        receptor = ""

        if len(tds) > 6:
            try:
                boton_documento = tds[6].find_element(By.TAG_NAME, "button")
                numero_documento = boton_documento.text.strip()
            except Exception:
                numero_documento = tds[6].text.strip()

        if len(tds) > 3:
            receptor = tds[3].text.strip()

        if numero_documento:
            return numero_documento
        if receptor:
            return receptor

        return f"pagina{pagina_actual}-fila{fila_numero}"
    except Exception:
        return None


def detectar_error(driver):
    try:
        error_element = WebDriverWait(driver, 5).until(
            EC.presence_of_element_located((By.CSS_SELECTOR, "#mensaje"))
        )

        # Obtener a todo el texto del span
        mensaje = error_element.text.strip()

        #Validar si tiene contenido
        if mensaje:
            print("Mensaje encontrado:")
            print(mensaje)
            cerrar_error = WebDriverWait(driver, 10).until(
                EC.element_to_be_clickable((By.CSS_SELECTOR, "#msgModal > div > div > div.modal-footer > button"))
            )
            cerrar_error.click()
            logging.info("boton para cerrar el error clickeado...")
            return mensaje

    except Exception as e:
        logging.info(f"No se encontro mensaje: {e}")
        return False

    logging.info("No se encontro mensaje de error con contenido.")
    return False


def boton_descargar(driver, fila_numero=1):
    try:
        #buscando boton de descarga de documento
        xpath_boton_descarga = f"//*[@id='table']/tbody/tr[{fila_numero}]/td[2]/button"
        boton_descargar = WebDriverWait(driver, 10).until(
            EC.element_to_be_clickable((By.XPATH, xpath_boton_descarga))
        ).click()

        time.sleep(5)
        logging.info(f"Boton de descarga encontrado en fila {fila_numero}")

    except Exception as e:
        logging.error(f"No se encontro el boton de descarga..: {e}")
        return False

    try:

        #boton para seleccionar el pdf
        boton_pdf = WebDriverWait(driver, 15).until(
            EC.element_to_be_clickable((By.ID, "pdf_representation"))
        ).click()

        time.sleep(0.6)
        logging.info("Boton de pdf encontrado")

    except Exception as e:
        logging.error(f"No se encontro el boton de pdf..: {e}")
        return False

    try:
        #Boton de Excel
        boton_excel = WebDriverWait(driver, 15).until(
            EC.element_to_be_clickable((By.ID, "xml_attached_document"))
        ).click()

        time.sleep(0.6)
        logging.info("Boton de excel encontrado")
    except Exception as e:
        logging.error(f"No se enontro el boton de excel...: {e}")
        return False

    try:

        #boton para descargar el pdf
        boton_download = WebDriverWait(driver, 15).until(
            EC.element_to_be_clickable((By.ID, "download"))
        ).click()

        time.sleep(4)
        logging.info("Boton de continuar encontrado")

    except Exception as e:
        logging.info(f"no se hizo click en el boton de continuar..: {e}")
        return True

    except Exception as e:
        logging.error(f"✗ Error clickeando botón: {e}")
        return False

    return True


def boton_exportar(driver):

    # ===== CLICKEAR EL BOTÓN ACEPTAR DEL MODAL (POR COORDENADAS) =====
    try:
        WebDriverWait(driver, 15).until(
            EC.element_to_be_clickable((By.XPATH, "/html/body/section/div[2]/div[4]/div[31]/div/div/div[2]/button"))
        ).click()



        logging.info("✓ Click en export ejecutado")
        time.sleep(5)

        return True

    except TimeoutException:
        logging.error("✗ Timeout esperando modal visible")
        return False


def mover_y_renombrar_descargas_recientes(fecha, identificador, descarga_inicio, expected=2, timeout=60):
    rutas_carpetas = crear_estructura_carpetas(fecha)
    archivos_encontrados = []
    start = time.time()

    while time.time() - start < timeout and len(archivos_encontrados) < expected:
        try:
            for nombre in os.listdir(DOWNLOADS_EMITIDOS):
                ruta = os.path.join(DOWNLOADS_EMITIDOS, nombre)

                if not os.path.isfile(ruta):
                    continue
                if _is_temporary_download(nombre):
                    continue
                if not (nombre.lower().endswith(".pdf") or nombre.lower().endswith(".xml")):
                    continue

                try:
                    mtime = os.path.getmtime(ruta)
                except OSError:
                    continue

                if mtime < descarga_inicio - 5:
                    continue
                if ruta in archivos_encontrados:
                    continue
                if not _file_is_stable(ruta, wait_seconds=0.5, checks=2):
                    continue

                archivos_encontrados.append(ruta)

                if len(archivos_encontrados) >= expected:
                    break
        except OSError as e:
            logging.warning(f"No se pudo revisar la carpeta de descargas {DOWNLOADS_EMITIDOS}: {e}")

        if len(archivos_encontrados) < expected:
            time.sleep(0.5)

    if not archivos_encontrados:
        logging.warning(f"No se encontraron archivos recientes para mover/renombrar: {identificador}")
        return 0

    nombre_seguro = sanitize_identifier(identificador) or "documento"
    archivos_movidos = 0

    for ruta_archivo in archivos_encontrados:
        tipo_archivo = detectar_tipo_archivo(ruta_archivo)

        if tipo_archivo not in [".pdf", ".xml"]:
            logging.warning(f"Archivo con tipo no reconocido: {ruta_archivo}")
            continue

        carpeta_destino = rutas_carpetas["PDF"] if tipo_archivo == ".pdf" else rutas_carpetas["XML"]
        ruta_final = os.path.join(carpeta_destino, f"{nombre_seguro}{tipo_archivo}")

        contador = 1
        while os.path.exists(ruta_final):
            ruta_final = os.path.join(carpeta_destino, f"{nombre_seguro}-{contador}{tipo_archivo}")
            contador += 1

        try:
            shutil.move(ruta_archivo, ruta_final)
            logging.info(f"Archivo movido y renombrado: {os.path.basename(ruta_archivo)} -> {os.path.basename(ruta_final)}")
            logging.info(f"Ubicacion final: {ruta_final}")
            archivos_movidos += 1
        except Exception as e:
            logging.error(f"Error moviendo/renombrando {ruta_archivo}: {e}")

    return archivos_movidos


def descargar_filas_tabla(driver, fila_inicio=1, fila_fin=100, fecha=None, pagina_actual=1, progreso=None):
    """Recorre los botones de descarga de la tabla y confirma cada descarga."""
    ultimo_progreso = {"processed_ids": []}
    if fecha and progreso:
        ultimo_progreso = obtener_ultimo_progreso(fecha, progreso)

    try:
        filas_reales = driver.find_elements(By.XPATH, "//*[@id='table']/tbody/tr")
        total_filas = len(filas_reales)
        if total_filas == 0:
            logging.info(f"No hay filas para procesar en pagina {pagina_actual}.")
            return True

        fila_fin = min(fila_fin, total_filas)
        logging.info(f"Filas detectadas en pagina {pagina_actual}: {total_filas}. Procesando hasta fila {fila_fin}.")
    except Exception as e:
        logging.warning(f"No se pudo contar filas de la tabla, usando rango configurado: {e}")

    for fila_numero in range(fila_inicio, fila_fin + 1):
        logging.info(f"Iniciando descarga para fila {fila_numero}")
        identificador = obtener_identificador_fila(driver, fila_numero, pagina_actual)

        if fecha and progreso and identificador in ultimo_progreso["processed_ids"]:
            logging.info(f"Documento {identificador} ya fue procesado previamente, saltando...")
            continue

        descarga_inicio = time.time()

        if not boton_descargar(driver, fila_numero):
            logging.warning(f"No se pudo procesar la fila {fila_numero}. Cerrando error y continuando con la siguiente fila.")
            detectar_error(driver)
            if fecha and progreso and identificador:
                try:
                    row = construir_fila_sheets(driver, fila_numero, fecha, pagina_actual, 0, identificador, "No se pudo procesar la descarga", "Fallido")
                    append_row_to_sheet(row)
                except Exception as e:
                    logging.error(f"Error escribiendo fallo en Sheets para {identificador}: {e}")
                actualizar_progreso_documento(fecha, pagina_actual, identificador, progreso)
            time.sleep(1)
            continue

        if not boton_exportar(driver):
            logging.warning(f"No se pudo confirmar/exportar la fila {fila_numero}. Cerrando error y continuando con la siguiente fila.")
            detectar_error(driver)
            if fecha and progreso and identificador:
                try:
                    row = construir_fila_sheets(driver, fila_numero, fecha, pagina_actual, 0, identificador, "No se pudo confirmar/exportar", "Fallido")
                    append_row_to_sheet(row)
                except Exception as e:
                    logging.error(f"Error escribiendo fallo en Sheets para {identificador}: {e}")
                actualizar_progreso_documento(fecha, pagina_actual, identificador, progreso)
            time.sleep(1)
            continue

        logging.info(f"Fila {fila_numero} procesada correctamente")
        archivos_movidos = 0
        if fecha:
            identificador = identificador or f"pagina{pagina_actual}-fila{fila_numero}"
            archivos_movidos = mover_y_renombrar_descargas_recientes(fecha, identificador, descarga_inicio)
            try:
                nota = "" if archivos_movidos > 0 else "No se descargaron archivos"
                estado = "Exitoso" if archivos_movidos > 0 else "Fallido"
                row = construir_fila_sheets(driver, fila_numero, fecha, pagina_actual, archivos_movidos, identificador, nota, estado)
                append_row_to_sheet(row)
            except Exception as e:
                logging.error(f"Error escribiendo en Sheets para {identificador}: {e}")

        if fecha and progreso:
            identificador = identificador or f"pagina{pagina_actual}-fila{fila_numero}"
            actualizar_progreso_documento(fecha, pagina_actual, identificador, progreso)
        time.sleep(1)

    return True
