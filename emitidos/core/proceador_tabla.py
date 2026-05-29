from core.imports import *

from core.modales import *
from config.settings import DOWNLOADS_EMITIDOS

from services.file_service import (
    _is_temporary_download,
    _wait_for_downloaded_files,
    crear_estructura_carpetas,
    detectar_tipo_archivo,
    sanitize_identifier,
)

from services.google_sheets import *

from services.progress_service import *


def seleccionar_formatos_descarga(driver, identificador):
    """Selecciona XML/PDF normales o, como fallback, el XML adjunto."""
    archivos_esperados = 0

    try:
        xml_checkbox = WebDriverWait(driver, 10).until(
            EC.presence_of_element_located((By.ID, 'xml_invoice'))
        )
        if not xml_checkbox.is_selected():
            xml_checkbox.click()
            time.sleep(0.5)
        archivos_esperados += 1
        logging.info(f"Checkbox XML encontrado y seleccionado para {identificador}")
    except Exception:
        logging.info(f"Checkbox XML no disponible para {identificador}")

    try:
        pdf_checkbox = driver.find_element(By.ID, 'pdf_representation')
        if not pdf_checkbox.is_selected():
            pdf_checkbox.click()
            time.sleep(0.5)
        archivos_esperados += 1
        logging.info(f"Checkbox PDF encontrado y seleccionado para {identificador}")
    except NoSuchElementException:
        logging.info(f"Checkbox PDF no disponible para {identificador}")

    if archivos_esperados > 0:
        return archivos_esperados

    try:
        attached_xml_checkbox = WebDriverWait(driver, 10).until(
            EC.presence_of_element_located((By.ID, 'xml_attached_document'))
        )
        if not attached_xml_checkbox.is_selected():
            attached_xml_checkbox.click()
            time.sleep(0.5)
        logging.info(f"Checkbox XML adjunto encontrado y seleccionado para {identificador}")
        return 1
    except Exception:
        logging.info(f"Checkbox XML adjunto no disponible para {identificador}")
        return 0


def procesar_tabla_actual(driver, fecha, progreso):
    """Procesa la tabla de resultados actualmente visible (paginación, descargas y registros).

    Esta función extrae la lógica que antes estaba inline en `procesar_descargas` para poder
    invocarla tanto en la búsqueda por día completo como por intervalos horario de 2 horas.

    Retorna True si todo se procesó correctamente, "REINICIAR" si se detectó que
    el flujo requiere reiniciar el driver, o False en caso de error.
    """
    try:
        try:
            WebDriverWait(driver, 60).until(
                EC.invisibility_of_element_located((By.CSS_SELECTOR, '.fixed-table-loading'))
            )
            logging.info("Loader de consulta desapareció, la tabla está lista para procesar.")
        except TimeoutException:
            logging.warning("El loader de consulta no desapareció tras 60 segundos. Puede que la tabla no esté lista.")

        # Crear la estructura de carpetas UNA vez para la fecha (se usará dentro del bucle)
        rutas_carpetas = crear_estructura_carpetas(fecha)
        
        # Variables de control para la paginación
        pagina_actual = 1
        
        # Esperar a que la tabla se cargue inicialmente
        try:
            WebDriverWait(driver, 15).until(
                EC.presence_of_element_located((By.CSS_SELECTOR, '#table > tbody > tr'))
            )
        except TimeoutException:
            logging.error(f"No se encontraron resultados en la tabla para la fecha {fecha}")
            return False

        # Si hay progreso previo y quedó en una página > 1, intentar navegar allí antes de procesar
        ultimo_progreso = obtener_ultimo_progreso(fecha, progreso)
        try:
            if ultimo_progreso.get("last_page", 1) and int(ultimo_progreso.get("last_page", 1)) > 1:
                objetivo = int(ultimo_progreso.get("last_page", 1))
                logging.info(f"Se detectó progreso previo. Intentando navegar a la página {objetivo} para reanudar...")
                try:
                    # Intentar encontrar el botón de número de página y clickearlo
                    pagina_link = driver.find_element(By.XPATH, f"//ul[contains(@class,'pagination')]//li[contains(@class,'page-number')]/a[text()='{objetivo}']")
                    pagina_link.click()
                    WebDriverWait(driver, 8).until(
                        EC.text_to_be_present_in_element((By.CSS_SELECTOR, 'ul.pagination li.page-number.active a'), str(objetivo))
                    )
                    pagina_actual = objetivo
                    logging.info(f"Navegado a la página {pagina_actual} para reanudar")
                    time.sleep(1.5)
                except Exception:
                    # Fallback: usar '>' repetidamente hasta alcanzar la página objetivo o detectar wrap-around
                    logging.info("No se pudo clickear directamente el número de página; avanzando con '>' hasta alcanzar objetivo (fallback)")
                    intentos_nav = 0
                    while pagina_actual < objetivo and intentos_nav < 20:
                        try:
                            siguiente = driver.find_element(By.CSS_SELECTOR, 'li.page-next:not(.disabled) a')
                            siguiente.click()
                            time.sleep(1)
                            try:
                                activo = driver.find_element(By.CSS_SELECTOR, 'ul.pagination li.page-number.active a').text.strip()
                                pagina_actual = int(activo)
                            except Exception:
                                pass
                            intentos_nav += 1
                        except Exception:
                            break
                    logging.info(f"Posición final tras fallback de navegación: página {pagina_actual}")
        except Exception as e:
            logging.warning(f"Error intentando reanudar en página guardada: {e}")

        while True:  # Procesamos cada página
            try:
                # Obtener las filas de la página actual
                filas = WebDriverWait(driver, 10).until(
                    EC.presence_of_all_elements_located((By.CSS_SELECTOR, '#table > tbody > tr'))
                )
            except TimeoutException:
                logging.info(f"No se encontraron filas en la página {pagina_actual}")
                break
                
            if not filas:
                logging.info("No hay más registros para procesar.")
                break
                
            num_filas = len(filas)
            logging.info(f"Procesando página {pagina_actual}: {num_filas} registros encontrados para la fecha {fecha}")
            
            # Inicializar contador de errores stale element
            errores_stale_consecutivos = 0
            
            # Procesar las filas de la página actual
            for indice, fila in enumerate(filas, 1):
                try:
                    # Extraer el identificador único de la fila
                    try:
                        # Extraer valores desde los TDs: receptor (No. Identificación del Receptor) y
                        # numero_documento (No. Documento). Según la estructura de la tabla:
                        # td[3] => receptor, td[6] => numero_documento (puede contener un botón).
                        tds = fila.find_elements(By.TAG_NAME, 'td')
                        receptor = tds[3].text.strip() if len(tds) > 3 else ''
                        numero_documento = ''
                        if len(tds) > 6:
                            try:
                                # el número usualmente está dentro de un <button>
                                btn = tds[6].find_element(By.TAG_NAME, 'button')
                                numero_documento = btn.text.strip()
                            except Exception:
                                numero_documento = tds[6].text.strip()

                        # Preferir numero_documento como identificador; si no existe usar receptor; si no, fallback fila#
                        if numero_documento:
                            identificador = numero_documento
                        elif receptor:
                            identificador = receptor
                        else:
                            identificador = f"fila{pagina_actual}-{indice}"
                    except Exception:
                        identificador = f"fila{pagina_actual}-{indice}"
                    logging.info(f"Procesando documento {identificador} (fila {indice} de {num_filas} en página {pagina_actual})")

                    # Solo verificamos si el documento ya fue procesado
                    if identificador in ultimo_progreso["processed_ids"]:
                        logging.info(f"Documento {identificador} ya fue procesado previamente, saltando...")
                        continue                    # Encontramos el botón de descarga en la fila actual
                    boton_descarga = fila.find_element(By.CSS_SELECTOR, 'button[onclick*="openInvoiceFileDownloadModal"], button.btn.btn-default[onclick*="openInvoiceFileDownloadModal"]')
                    # Antes de hacer click, asegurarnos que no haya modales residuales que intercepten el click
                    try:
                        # Si existe el modal de confirmación abierto, intentar cerrarlo/esperar que desaparezca
                        modal_selector = '#download_confirmation'
                        modal_elem = driver.find_element(By.CSS_SELECTOR, modal_selector)
                        if modal_elem.is_displayed():
                            logging.info('Se detectó modal residual antes de iniciar descarga; intentando cerrarlo')
                            try:
                                # intentar cerrar con botón en el footer
                                try:
                                    btn_footer = modal_elem.find_element(By.CSS_SELECTOR, '.modal-footer button')
                                    btn_footer.click()
                                except Exception:
                                    # intentar cerrar con la X
                                    try:
                                        modal_elem.find_element(By.CSS_SELECTOR, '.close').click()
                                    except Exception:
                                        # intentar click en backdrop
                                        try:
                                            driver.find_element(By.CSS_SELECTOR, 'div.modal-backdrop').click()
                                        except Exception:
                                            # intentar enviar ESC
                                            actions = webdriver.ActionChains(driver)
                                            actions.send_keys(Keys.ESCAPE).perform()
                            except Exception:
                                pass
                            
                            # esperar a que desaparezca
                            try:
                                WebDriverWait(driver, 8).until(
                                    EC.invisibility_of_element_located((By.CSS_SELECTOR, modal_selector))
                                )
                            except Exception:
                                logging.warning('No se pudo cerrar modal residual antes de la descarga; continuando con precaución')
                    except Exception:
                        pass

                    boton_descarga.click()
                    time.sleep(2)

                    archivos_esperados = seleccionar_formatos_descarga(driver, identificador)

                    # Si no hay ningún formato disponible, saltar esta fila
                    if archivos_esperados == 0:
                        logging.warning(f"No se encontró ningún checkbox de descarga para {identificador}, saltando...")
                        try:
                            # Cerrar el modal si quedó abierto
                            driver.find_element(By.CSS_SELECTOR, '#download_confirmation .close').click()
                        except Exception:
                            try:
                                actions = webdriver.ActionChains(driver)
                                actions.send_keys(Keys.ESCAPE).perform()
                            except Exception:
                                pass
                        time.sleep(1)
                        continue

                    time.sleep(1)

                    # Iniciar descarga
                    boton_continuar = driver.find_element(By.XPATH, '//*[@id="download"]')
                    boton_continuar.click()
                    # Pausa corta tras presionar continuar para que el modal/UX responda
                    time.sleep(3)
                    
                    # DETECTAR MODAL DE ERROR DESPUÉS DE INTENTAR DESCARGAR
                    logging.debug(f"Verificando modal de notificación después de click en download para {identificador}")
                    if cerrar_modal_si_aparece(driver, timeout=2):
                        logging.error(f"✗ Modal de error detectado durante descarga de {identificador} - archivo no disponible o error en servidor")
                        # Registrar como fallido
                        try:
                            nota = 'Error al descargar - Archivo no disponible o error en servidor'
                            row = extract_row_data(fila, fecha, pagina_actual, 0, identificador=identificador, nota=nota)
                            row.append('Fallido')
                            append_row_to_sheet(row)
                        except Exception as e:
                            logging.error(f"Error registrando fallo en Sheets: {e}")
                        try:
                            actualizar_progreso_documento(fecha, pagina_actual, identificador, progreso)
                        except Exception as e:
                            logging.error(f"Error actualizando progreso: {e}")
                        time.sleep(1)
                        continue  # Ir al siguiente documento

                    # Confirmar descarga
                    boton_aceptar = WebDriverWait(driver, 10).until(
                        EC.presence_of_element_located((By.CSS_SELECTOR, '#download_confirmation > div > div > div.modal-footer > button'))
                    )
                    boton_aceptar.click()
                    # Esperar a que el modal de confirmación desaparezca para evitar que bloquee futuros clicks
                    try:
                        WebDriverWait(driver, 20).until(
                            EC.invisibility_of_element_located((By.CSS_SELECTOR, '#download_confirmation'))
                        )
                    except Exception:
                        logging.warning('El modal de descarga no desapareció tras aceptar; intentando forzar cierre')
                        try:
                            # Intentar cerrar con la X o clic en backdrop
                            try:
                                driver.find_element(By.CSS_SELECTOR, '#download_confirmation .close').click()
                            except Exception:
                                try:
                                    driver.find_element(By.CSS_SELECTOR, 'div.modal-backdrop').click()
                                except Exception:
                                    try:
                                        actions = webdriver.ActionChains(driver)
                                        actions.send_keys(Keys.ESCAPE).perform()
                                    except Exception:
                                        # Como último recurso, esconder el modal mediante JS
                                        try:
                                            driver.execute_script("var m = document.querySelector('#download_confirmation'); if(m){ m.style.display='none'; } var b = document.querySelector('.modal-backdrop'); if(b){ b.parentNode.removeChild(b); }")
                                        except Exception:
                                            logging.error('No se pudo forzar el cierre del modal de descarga')
                        except Exception:
                            logging.exception('Error intentando forzar cierre del modal de descarga')
                    # Pequeña espera adicional para estabilizar la UI
                    time.sleep(0.6)

                    # DETECTAR MODAL DE NOTIFICACIÓN INMEDIATAMENTE DESPUÉS DE LA DESCARGA
                    logging.debug(f"Buscando modal de notificación después de descargar para {identificador}")
                    if cerrar_modal_si_aparece(driver):
                        logging.info(f"Modal de error detectado y cerrado para {identificador}. Registrando como fallido")
                        # Registrar intento fallido en Google Sheets
                        try:
                            nota = 'Error en descarga - Modal de notificación detectado'
                            row = extract_row_data(fila, fecha, pagina_actual, 0, identificador=identificador, nota=nota)
                            row.append('Fallido')
                            appended = append_row_to_sheet(row)
                            if not appended:
                                logging.warning(f"No se pudo escribir en Sheets para {identificador}")
                        except Exception as e:
                            logging.error(f"Error registrando en Sheets para {identificador}: {e}")
                        # Marcar como procesado (fallido)
                        try:
                            actualizar_progreso_documento(fecha, pagina_actual, identificador, progreso)
                        except Exception as e:
                            logging.error(f"Error actualizando progress.json para {identificador}: {e}")
                        # Pausa antes de continuar con el siguiente documento
                        time.sleep(1)
                        continue  # Ir al siguiente documento
                    

                    # Detectar si aparece el modal de "Cargando" y si se queda pegado
                    inicio_espera = time.time()
                    timeout_carga = 15  # Máximo 15 segundos esperando el modal de carga
                    while time.time() - inicio_espera < timeout_carga:
                        try:
                            modal_cargando = driver.find_element(By.CSS_SELECTOR, 'div.modal-body img[src*="loading.gif"]')
                            if modal_cargando.is_displayed():
                                time.sleep(2)  # Esperar un poco por si termina solo
                                continue
                            break  # Si no está visible, continuamos
                        except NoSuchElementException:
                            break  # Si no existe el modal, continuamos

                    # Si después del timeout sigue el modal de carga, hacer click fuera para cerrarlo y registrar en Sheets como Fallido
                    try:
                        modal_cargando = driver.find_element(By.CSS_SELECTOR, 'div.modal-body img[src*="loading.gif"]')
                        if modal_cargando.is_displayed():
                            logging.warning(f"Modal de carga se quedó abierto para {identificador} - intentando cerrar")
                            # Registrar intento fallido en Google Sheets para trazabilidad
                            try:
                                nota = 'Modal de carga se quedó abierto'
                                row = extract_row_data(fila, fecha, pagina_actual, 0, identificador=identificador, nota=nota)
                                row.append('Fallido')
                                appended = append_row_to_sheet(row)
                                if not appended:
                                    logging.warning(f"No se pudo escribir en Sheets la fila de modal de carga fallido para {identificador}")
                            except Exception as e:
                                logging.error(f"Error registrando en Sheets (modal de carga fallido) para {identificador}: {e}")
                            # Marcar el identificador como procesado (fallido) para no repetirlo en ejecuciones futuras
                            try:
                                actualizar_progreso_documento(fecha, pagina_actual, identificador, progreso)
                            except Exception as e:
                                logging.error(f"Error actualizando progress.json para fallido {identificador}: {e}")
                            # Click en el fondo del modal para cerrarlo
                            try:
                                modal_backdrop = driver.find_element(By.CSS_SELECTOR, 'div.modal-backdrop')
                                modal_backdrop.click()
                            except:
                                # Si no podemos hacer click en el backdrop, click en el body
                                driver.find_element(By.TAG_NAME, 'body').click()
                            time.sleep(2)
                            continue  # Seguir con la siguiente fila
                    except NoSuchElementException:
                        pass  # Si no existe el modal, continuamos normal

                    # Detectar si apareció un modal de error/notification (por ejemplo: "ERROR AL OBTENER EL ARCHIVO")
                    try:
                        # Buscamos el span con id 'mensaje' dentro de cualquier modal
                        error_span = WebDriverWait(driver, 2).until(
                            EC.presence_of_element_located((By.CSS_SELECTOR, 'div.modal .modal-body #mensaje'))
                        )
                        texto_error = (error_span.text or '').strip()
                        if texto_error:
                            logging.warning(f"Se detectó modal de notificación para {identificador}: {texto_error[:120]}")
                            # Intentar cerrar el modal usando el botón 'Aceptar' en el footer
                            try:
                                aceptar_btn = driver.find_element(By.CSS_SELECTOR, 'div.modal-footer button')
                                aceptar_btn.click()
                            except Exception:
                                # Fallback: intentar cerrar con la X o click en el backdrop/body
                                try:
                                    driver.find_element(By.CSS_SELECTOR, '.modal .close').click()
                                except Exception:
                                    try:
                                        driver.find_element(By.CSS_SELECTOR, 'div.modal-backdrop').click()
                                    except Exception:
                                        driver.find_element(By.TAG_NAME, 'body').click()
                            time.sleep(1)
                            # Saltar al siguiente registro ya que hubo un error en la obtención
                            logging.info(f"Saltando {identificador} por error en obtención")
                            continue
                    except TimeoutException:
                        # No apareció el modal de error; continuar normalmente
                        pass

                    # Esperar y procesar descargas
                    carpeta_descargas = DOWNLOADS_EMITIDOS
                    descarga_inicio = time.time()

                    rutas_encontradas = _wait_for_downloaded_files(
                        carpeta_descargas,
                        expected=archivos_esperados,
                        since_time=descarga_inicio,
                        timeout=60
                    )

                    # --- INICIO LÓGICA INTEGRADA ---
                    # --- INICIO LÓGICA INTEGRADA (CORREGIDA) ---
                    archivos_procesados = 0
                    archivos_encontrados = []

                    # 1. Detectar archivos descargados (undefined + PDF/XML recientes)
                    if rutas_encontradas:
                        archivos_encontrados.extend(rutas_encontradas)

                    for nombre in os.listdir(carpeta_descargas):
                        ruta = os.path.join(carpeta_descargas, nombre)
                        try:
                            mtime = os.path.getmtime(ruta)
                        except Exception:
                            continue
                        if mtime < descarga_inicio - 5:
                            continue
                        if not (nombre.lower().endswith('.pdf') or nombre.lower().endswith('.xml')):
                            continue
                        if _is_temporary_download(nombre):
                            continue
                        if ruta not in archivos_encontrados:
                            archivos_encontrados.append(ruta)

                    # 2. EXTRAER DATOS REALES DE LA FILA
                    numero_documento = ""
                    receptor_id = ""

                    try:
                        tds = fila.find_elements(By.TAG_NAME, 'td')
                        # Columna 4 → No. Identificación del Receptor (índice 3)
                        if len(tds) > 2:
                            receptor_id = tds[2].text.strip()
                        # Columna 7 → No. Documento (índice 6) → dentro de <button> que contiene <a>
                        if len(tds) > 6:
                            celda_doc = tds[6]
                            try:
                                btn = celda_doc.find_element(By.TAG_NAME, 'button')
                                numero_documento = btn.text.strip()
                                if not numero_documento:                     # si el botón está vacío, buscar en <a>
                                    try:
                                        a_tag = btn.find_element(By.TAG_NAME, 'a')
                                        numero_documento = a_tag.text.strip()
                                    except:
                                        pass
                            except:
                                numero_documento = celda_doc.text.strip()
                    except Exception as e:
                        logging.warning(f"No se pudieron extraer datos de la fila: {e}")

                    # 3. CONSTRUIR NOMBRE: NoDocumento_ReceptorID
                    if numero_documento and receptor_id:
                        nombre_base = f"{numero_documento}_{receptor_id}"
                    elif numero_documento:
                        nombre_base = numero_documento
                    elif receptor_id:
                        nombre_base = receptor_id
                    else:
                        nombre_base = identificador          # fallback

                    nombre_seguro = sanitize_identifier(nombre_base)

                    # 4. MOVER Y RENOMBRAR ARCHIVOS (REFACTORIZADO - CORREGIDO)
                    for ruta_archivo in archivos_encontrados:
                        tipo_archivo = detectar_tipo_archivo(ruta_archivo)
                        if tipo_archivo not in ['.pdf', '.xml']:
                            logging.warning(f"Archivo con tipo no reconocido: {ruta_archivo}")
                            continue

                        try:
                            # Determinar carpeta destino según tipo
                            carpeta_destino = rutas_carpetas['PDF'] if tipo_archivo == '.pdf' else rutas_carpetas['XML']
                            
                            # Preparar nombre final seguro: nombre_base + extensión
                            nombre_seguro = sanitize_identifier(nombre_base)
                            ruta_destino = os.path.join(carpeta_destino, f"{nombre_seguro}{tipo_archivo}")
                            
                            # Evitar sobrescritura: agregar contador si ya existe
                            contador = 1
                            ruta_final = ruta_destino
                            while os.path.exists(ruta_final):
                                ruta_final = os.path.join(carpeta_destino, f"{nombre_seguro}-{contador}{tipo_archivo}")
                                contador += 1
                            
                            # MOVER y RENOMBRAR de una sola vez
                            shutil.move(ruta_archivo, ruta_final)
                            logging.info(f"✓ Archivo movido y renombrado: {os.path.basename(ruta_archivo)} → {os.path.basename(ruta_final)}")
                            logging.info(f"  Ubicación final: {ruta_final}")
                            archivos_procesados += 1
                            
                        except Exception as e:
                            logging.error(f"Error moviendo/renombrando {os.path.basename(ruta_archivo)} a {carpeta_destino}: {e}")
                            continue

                    # 5. REGISTRAR RESULTADO EN HOJA Y PROGRESO
                    if archivos_procesados > 0:
                        actualizar_progreso_documento(fecha, pagina_actual, identificador, progreso)
                        row = extract_row_data(fila, fecha, pagina_actual, archivos_procesados,
                                            identificador=identificador, nota='')
                        row.append('Exitoso')
                        append_row_to_sheet(row)
                    else:
                        nota = 'No se descargaron archivos'
                        row = extract_row_data(fila, fecha, pagina_actual, 0,
                                            identificador=identificador, nota=nota)
                        row.append('Fallido')
                        append_row_to_sheet(row)
                        actualizar_progreso_documento(fecha, pagina_actual, identificador, progreso)

                    time.sleep(1)
                except Exception as e:
                    logging.error(f"Error procesando documento en página {pagina_actual}, fila {indice}: {e}")
                    
                    # Verificar si es un error de stale element
                    if "stale element reference" in str(e):
                        errores_stale_consecutivos += 1
                        if errores_stale_consecutivos >= 3:
                            logging.warning("Detectados 3 o más errores stale element consecutivos. Forzando reinicio del proceso...")
                            # Simular una interrupción controlada
                            guardar_progreso(progreso)  # Guardar el progreso actual
                            # driver.quit()  # Cerrar el navegador actual
                            return "REINICIAR"  # Señal especial para reiniciar
                    else:
                        errores_stale_consecutivos = 0  # Resetear contador si no es stale element
                    
                    try:
                        driver.find_element(By.CSS_SELECTOR, '.modal .close').click()
                        time.sleep(1)
                    except:
                        pass
                    continue

            # Al terminar todas las filas de la página actual
            logging.info(f"Completado el procesamiento de la página {pagina_actual}")

            # Navegación de paginación: evitamos usar el botón 'last' (>>) porque puede saltar y confundir
            # Comportamiento deseado: procesar los números visibles (por ejemplo 1..5), luego hacer click en '>'
            # para cargar el siguiente bloque; si al avanzar la página activa vuelve a 1 o a un número
            # menor o igual al actual, asumimos que la paginación terminó y salimos.

            try:
                # Obtener el número de página activo actual (si está disponible en la UI)
                try:
                    activo_elem = driver.find_element(By.CSS_SELECTOR, 'ul.pagination li.page-number.active a')
                    activo_text = activo_elem.text.strip()
                    pagina_actual = int(activo_text)
                except Exception:
                    # Si no podemos leerlo, mantenemos el valor que tengamos
                    logging.debug('No se pudo leer la página activa; manteniendo pagina_actual actual')

                # Intentar avanzar a la siguiente página visible
                try:
                    siguiente = driver.find_element(By.CSS_SELECTOR, 'li.page-next:not(.disabled) a')
                except NoSuchElementException:
                    logging.info("No hay más páginas disponibles (botón 'siguiente' deshabilitado)")
                    break

                # Click en '>' para avanzar
                siguiente.click()
                time.sleep(1)  # pequeña espera para que la paginación actualice

                # Leer el nuevo número de página activo y decidir
                try:
                    nuevo_activo = WebDriverWait(driver, 8).until(
                        EC.presence_of_element_located((By.CSS_SELECTOR, 'ul.pagination li.page-number.active a'))
                    )
                    nuevo_text = nuevo_activo.text.strip()
                    try:
                        nuevo_num = int(nuevo_text)
                    except Exception:
                        logging.warning(f"Número de página activo no numérico: '{nuevo_text}' -> finalizando paginación para evitar bucle")
                        break

                    logging.info(f"Navegación: página anterior={pagina_actual}, nueva={nuevo_num}")

                    # Si la paginación volvió a 1 o a un número menor o igual al actual, asumimos fin
                    if nuevo_num <= pagina_actual:
                        logging.info("La paginación volvió a un número menor o igual al actual; asumiendo fin de paginación.")
                        break

                    # Si avanzó correctamente, actualizamos página_actual y esperamos la recarga
                    pagina_actual = nuevo_num
                    time.sleep(1)
                    logging.info(f"Navegando a la página {pagina_actual}")

                except TimeoutException:
                    logging.warning("No se pudo detectar el número de página activo después de avanzar; finalizando para evitar bucle.")
                    break

            except Exception as e:
                logging.warning(f"Error durante la navegación de paginación: {e}")
                break

        # Marcar la fecha como procesada
        logging.info(f"Finalizando paginación para la fecha {fecha}.")
        marcar_fecha_procesada(fecha, progreso)

        logging.info(f"Proceso de descarga completado para la fecha {fecha}")
        return True
        
    except Exception as e:
        logging.error(f"Error procesando la tabla actual para la fecha {fecha}: {e}")
        return False
