from core.imports import *

from core.procesador_tabla import *

from services.progress_service import *

from core.driver import *

from core.login import *


def procesar_descargas(driver, fecha, progreso):
    """Procesa las descargas para una fecha específica, dividiendo por horas si es necesario."""
    try:
        logging.info(f"--- Iniciando proceso para fecha: {fecha} ---")
        
        # 1. Configurar Fechas (Desde y Hasta)
        for campo_id in ['dateFrom', 'dateEnd']:
            campo = WebDriverWait(driver, 10).until(EC.presence_of_element_located((By.ID, campo_id)))
            # Usar CONTROL+A y BACKSPACE para limpiar campos con máscara
            campo.click()
            campo.send_keys(Keys.CONTROL + "a")
            campo.send_keys(Keys.BACKSPACE)
            campo.send_keys(fecha)
            campo.send_keys(Keys.RETURN)
            time.sleep(0.5)

# =====================================================
# PROCESAR OPCIONES UNA POR UNA
# =====================================================

        for i in range(1, 8):

            try:
                logging.info(f"Procesando opción {i} para fecha {fecha}")

                # Abrir dropdown
                boton_documentos = WebDriverWait(driver, 10).until(
                    EC.element_to_be_clickable(
                        (By.XPATH, "//*[@id='box-RECEPCION']/div[1]/div[2]/div/button")
                    )
                )

                boton_documentos.click()
                time.sleep(1)

                # Seleccionar opción
                xpath_li = f"//*[@id='box-RECEPCION']/div[1]/div[2]/div/div/ul/li[{i}]/a/span[1]"

                opcion = WebDriverWait(driver, 10).until(
                    EC.element_to_be_clickable((By.XPATH, xpath_li))
                )

                opcion.click()

                logging.info(f"Opción {i} seleccionada")
                time.sleep(2)

            except Exception as e:
                logging.error(f"No se pudo seleccionar opción {i}: {e}")
                continue

            # =====================================================
            # BUSCAR
            # =====================================================

            try:
                boton_buscar = WebDriverWait(driver, 20).until(
                    EC.element_to_be_clickable(
                        (By.XPATH, '//button[@id="buscar" and contains(@onclick, "doSubmit")]')
                    )
                )

                driver.execute_script("arguments[0].click();", boton_buscar)

                logging.info(f"Búsqueda ejecutada para opción {i}")
                time.sleep(3)

            except Exception as e:
                logging.error(f"No se pudo ejecutar búsqueda para opción {i}: {e}")
                continue

            # =====================================================
            # CONTAR
            # =====================================================

            try:
                boton_contar = WebDriverWait(driver, 20).until(
                    EC.element_to_be_clickable((By.ID, "btn_count_documents"))
                )

                boton_contar.click()

                logging.info(f"Conteo ejecutado para opción {i}")
                time.sleep(5)

            except Exception as e:
                logging.error(f"No se pudo contar para opción {i}: {e}")

            # =====================================================
            # PROCESAR TABLA
            # =====================================================

            resultado = procesar_tabla_actual(driver, fecha, progreso)

            if resultado == "REINICIAR":
                return "REINICIAR"

            # =====================================================
            # DESMARCAR OPCIÓN
            # =====================================================

            try:
                boton_documentos = WebDriverWait(driver, 10).until(
                    EC.element_to_be_clickable(
                        (By.XPATH, "//*[@id='box-RECEPCION']/div[1]/div[2]/div/button")
                    )
                )

                boton_documentos.click()
                time.sleep(1)

                opcion = WebDriverWait(driver, 10).until(
                    EC.element_to_be_clickable((By.XPATH, xpath_li))
                )

                opcion.click()

                logging.info(f"Opción {i} desmarcada")
                time.sleep(1)

            except Exception as e:
                logging.error(f"No se pudo desmarcar opción {i}: {e}")

        # =====================================================
        # FECHA COMPLETADA
        # =====================================================

        marcar_fecha_procesada(fecha, progreso)

        logging.info(f"Fecha {fecha} completada correctamente")

        return True

    except Exception as e:
        logging.error(f"Error crítico en procesar_descargas: {e}")
        return False


def iniciar_bucle_fechas(driver):
    global CURRENT_PROGRESS

    progreso = cargar_progreso()
    CURRENT_PROGRESS = progreso

    fecha_inicial = datetime.strptime('01/08/2021', '%d/%m/%Y') 
    fecha_final = datetime.strptime('31/12/2021', '%d/%m/%Y')

    fecha_actual = fecha_inicial
    logging.info(f"Procesando fechas de {fecha_inicial.strftime('%d/%m/%Y')} a {fecha_final.strftime('%d/%m/%Y')}")

    intentos_maximos = 3

    while fecha_actual <= fecha_final:
        fecha_str = fecha_actual.strftime('%d/%m/%Y')

        if fecha_ya_procesada(fecha_str, progreso):
            logging.info(f"Fecha {fecha_str} ya procesada, saltando...")
            fecha_actual += timedelta(days=1)
            continue

        logging.info(f"Procesando fecha: {fecha_str}")

        intentos = 0
        exito = False

        while intentos < intentos_maximos and not exito:
            try:
                resultado = procesar_descargas(driver, fecha_str, progreso)

                if resultado == "REINICIAR":
                    logging.info("Reiniciando driver...")
                    # driver.quit()
                    driver = iniciar_driver()
                    login(driver)
                    return

                elif resultado:
                    exito = True
                    logging.info(f"✓ Fecha {fecha_str} completada")
                    fecha_actual += timedelta(days=1)
                    time.sleep(2)

                else:
                    intentos += 1
                    time.sleep(5)

            except Exception as e:
                logging.error(f"Error en fecha {fecha_str}: {e}")
                intentos += 1
                time.sleep(5)

        if not exito:
            logging.error(f"No se pudo procesar {fecha_str}")
            fecha_actual += timedelta(days=1)

    logging.info("✔ Todas las fechas procesadas")