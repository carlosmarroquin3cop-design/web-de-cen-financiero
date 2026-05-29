from core.imports import *
from core.paginacion import *
import sys
import os

# Importar configuración global desde la raíz del proyecto
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))
from config_global import obtener_meses_actuales, validar_fecha_en_rango, obtener_config_modulo

# Detectar módulo actual (emitidos o recibidos)
_MODULO_ACTUAL = os.path.basename(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
_CONFIG_MODULO = obtener_config_modulo(_MODULO_ACTUAL)

# MESES_DESCARGA ahora se obtiene dinámicamente de config_global
MESES_DESCARGA = obtener_meses_actuales()

XPATH_HEADER_MES = "/html/body/div[2]/div[1]/table/thead/tr[1]/th[2]"
XPATH_MES_ANTERIOR = "/html/body/div[2]/div[1]/table/thead/tr[1]/th[1]"
XPATH_MES_SIGUIENTE = "/html/body/div[2]/div[1]/table/thead/tr[1]/th[3]"


def _obtener_fecha_descarga(fecha):
    """Validar fecha usando config_global"""
    try:
        return validar_fecha_en_rango(fecha)
    except ValueError as e:
        # Mantener comportamiento original pero con mensaje actualizado
        raise ValueError(f"Fecha no válida: {fecha}")


def _xpath_dia(dia):
    return (
        "//td[contains(concat(' ', normalize-space(@class), ' '), ' day ') "
        "and not(contains(concat(' ', normalize-space(@class), ' '), ' old ')) "
        "and not(contains(concat(' ', normalize-space(@class), ' '), ' new ')) "
        f"and normalize-space()='{dia}']"
    )


def _seleccionar_dia_visible(driver, dia):
    WebDriverWait(driver, 10).until(
        EC.element_to_be_clickable((By.XPATH, _xpath_dia(dia)))
    ).click()


def _ir_al_mes_visible(driver, nombre_mes, direccion="anterior"):
    xpath_flecha = XPATH_MES_ANTERIOR if direccion == "anterior" else XPATH_MES_SIGUIENTE

    for _ in range(12):
        header_mes = WebDriverWait(driver, 10).until(
            EC.presence_of_element_located((By.XPATH, XPATH_HEADER_MES))
        ).text.strip()

        logging.info(f"Mes actual detectado: {header_mes}")

        if nombre_mes in header_mes:
            logging.info(f"Mes {nombre_mes} detectado")
            return True

        WebDriverWait(driver, 10).until(
            EC.element_to_be_clickable((By.XPATH, xpath_flecha))
        ).click()
        time.sleep(1.2)

    raise TimeoutException(f"No se pudo llegar al mes {nombre_mes}")


def filtros_comprobantes(driver):
    """Aplicar filtros de comprobantes usando configuración dinámica"""
    try:
        # Obtener tipo de servicio desde configuración global
        tipo_servicio = _CONFIG_MODULO.get('tipo_servicio', 'RECEPCION')
        
        dropdown_service = WebDriverWait(driver, 15).until (EC.presence_of_element_located((By.ID, 'typeService')))
        Select(dropdown_service).select_by_value(tipo_servicio)
        
        logging.info(f"Filtro de {tipo_servicio} aplicado...")
        time.sleep(1)

    #segundos filtro necesario para seleccionar facturas a descargar
      
        dropdown_query = WebDriverWait(driver, 10).until(EC.presence_of_element_located((By.ID, 'queryTypeSender')))
        Select(dropdown_query).select_by_value('RECEIPTS_INVOICE')
        
        logging.info("Filtro Tipo de consulta aplicado exitosamente....")
        time.sleep(1)

        return True

    except Exception as e:
        logging.error(f"No se pudo seleccionar los filtros...: {e}")
        return False


def seleccionar_tipo_documento(driver, indice):
    id_box = _CONFIG_MODULO.get('id_box', 'box-RECEPCION')
    boton = WebDriverWait(driver, 10).until(
        EC.element_to_be_clickable((By.XPATH, f'//*[@id="{id_box}"]/div[1]/div[2]/div/button'))
    )
    driver.execute_script("arguments[0].click();", boton)
    time.sleep(1)

    xpaths = [
        f'//*[@id="{id_box}"]/div[1]/div[2]/div/div/div/div/button[{indice}]',
        f'//*[@id="{id_box}"]/div[1]/div[2]/div/div/ul/li[{indice}]/a/span[1]',
    ]
    for xpath in xpaths:
        try:
            opcion = WebDriverWait(driver, 5).until(EC.element_to_be_clickable((By.XPATH, xpath)))
            driver.execute_script("arguments[0].click();", opcion)
            logging.info(f"Tipo de documento {indice} seleccionado")
            time.sleep(1)
            return True
        except Exception:
            continue

    logging.error(f"No se pudo seleccionar tipo de documento {indice}")
    return False


def desmarcar_tipo_documento(driver, indice):
    return seleccionar_tipo_documento(driver, indice)

def _filtrar_fechas_legacy(driver, fecha):
    try:
        fecha_dt, nombre_mes = _obtener_fecha_descarga(fecha)
        dia = str(fecha_dt.day)
        mes = fecha_dt.month
    except Exception as e:
        logging.error(f"Fecha no valida para descargar {fecha}: {e}")
        return False

    try:
        # -------- DATE FROM --------
        input_fecha = WebDriverWait(driver, 10).until(
            EC.element_to_be_clickable((By.ID, "dateFrom"))
        )
        input_fecha.click()
        logging.info("Calendario dateFrom abierto")
        time.sleep(1)

        # Cambiar a vista de meses/años
        driver.find_element(By.XPATH, "/html/body/div[2]/div[1]/table/thead/tr[1]/th[2]").click()
        time.sleep(1)

        # Detectar año mostrado
        elemento_anio = driver.find_element(By.XPATH, "/html/body/div[2]/div[2]/table/thead/tr/th[2]")
        anio_detectado = elemento_anio.text.strip()
        logging.info(f"Año detectado: {anio_detectado}")

        numeros = re.findall(r'\d{4}', anio_detectado)

        if len(numeros) == 1:
            if numeros[0] == "2021":
                logging.info("Año 2021 detectado directamente")
            else:
                # 🔹 navegar hacia atrás hasta llegar a 2021
                while numeros[0] != "2021":
                    driver.find_element(By.XPATH, "/html/body/div[2]/div[2]/table/thead/tr/th[1]").click()
                    time.sleep(1)

                    elemento_anio = driver.find_element(By.XPATH, "/html/body/div[2]/div[2]/table/thead/tr/th[2]")
                    anio_detectado = elemento_anio.text.strip()
                    numeros = re.findall(r'\d{4}', anio_detectado)

        elif len(numeros) == 2:
            inicio, fin = int(numeros[0]), int(numeros[1])
            if inicio <= 2021 <= fin:
                WebDriverWait(driver, 10).until(
                    EC.element_to_be_clickable((By.XPATH, "//span[text()='2021']"))
                ).click()
                time.sleep(1)

        else:
            # 🔹 2023 → 2022
            driver.find_element(By.XPATH, "/html/body/div[2]/div[2]/table/thead/tr/th[1]").click()
            time.sleep(1)

            # 🔹 2022 → 2021
            driver.find_element(By.XPATH, "/html/body/div[2]/div[2]/table/thead/tr/th[1]").click()
            time.sleep(1)

            # 🔹 ahora sí seleccionar 2021
            WebDriverWait(driver, 10).until(
                EC.element_to_be_clickable((By.XPATH, "//span[text()='2021']"))
            ).click()
            time.sleep(1)
            logging.info("Nvegacion hasta 2021 correctamente")
            

    except Exception as e:
        logging.error(f"No se pudo navegar hasta 2021...")
        return False

    try:
        
        # Seleccionar mes de la fecha actual (Agosto-Diciembre)
        xpath_mes = f"//span[@class='month'][{mes}]"
        WebDriverWait(driver, 10).until(
            EC.element_to_be_clickable((By.XPATH, xpath_mes))
        ).click()
        time.sleep(1)

        # Seleccionar día
        

        # 🔹 AHORA SÍ SELECCIONAR DÍA
        _seleccionar_dia_visible(driver, dia)

        logging.info(f"dateFrom listo para {fecha}")

        # -------- DATE END --------
        date_end = WebDriverWait(driver, 10).until(
            EC.element_to_be_clickable((By.ID, "dateEnd"))
        )
        date_end.click()
        logging.info("Calendario dateEnd abierto")
        time.sleep(1)

        WebDriverWait(driver, 10).until(
            EC.visibility_of_element_located((By.XPATH, "/html/body/div[2]"))
        )

        # 🔁 Mover hasta llegar a Agosto
        while True:
            # Leer mes actual del header
            header_mes = WebDriverWait(driver, 10).until(
                EC.presence_of_element_located((By.XPATH, "/html/body/div[2]/div[1]/table/thead/tr[1]/th[2]"))
            ).text.strip()

            logging.info(f"Mes actual detectado en dateEnd: {header_mes}")

            if "Agosto" in header_mes:
                logging.info("Mes Agosto detectado ✔")
                break

            # Click en flecha izquierda (mes anterior)
            WebDriverWait(driver, 10).until(
                EC.element_to_be_clickable((By.XPATH, "/html/body/div[2]/div[1]/table/thead/tr[1]/th[1]"))
            ).click()

            time.sleep(1.2)  # 🔥 lento para que el DOM actualice bien


        # ✅ Cuando ya esté en Agosto → seleccionar día 1
        dia_dateEnd = WebDriverWait(driver, 10).until(
            EC.element_to_be_clickable((By.XPATH, f"//td[@class='day' and text()='{dia}']"))
        ).click()

        logging.info(f"dateEnd listo para {fecha}")

        time.sleep(7)

        return True

    except Exception as e:
        logging.error(f"No se pudieron seleccionar fechas en calendario: {e}")
        return False
        

def boton_buscar(driver):
    """Clickea el botón 'Realizar búsqueda' y espera a que carguen los resultados."""
    try:
        logging.info("Buscando botón 'Realizar búsqueda'...")
        
        # El botón es "Realizar búsqueda" en texto
        boton = WebDriverWait(driver, 15).until(
            EC.element_to_be_clickable((By.XPATH, "//button[contains(text(), 'Realizar búsqueda')]"))
        )
        
        # Scroll a la vista
        driver.execute_script("arguments[0].scrollIntoView(true);", boton)
        time.sleep(1)
        
        # Click
        boton.click()
        logging.info("✓ Botón 'Realizar búsqueda' clickeado exitosamente")
        time.sleep(3)
        
        # Esperar a que el loader desaparezca (esta es la señal de que los datos llegaron)
        try:
            WebDriverWait(driver, 60).until(
                EC.invisibility_of_element_located((By.CSS_SELECTOR, '.fixed-table-loading'))
            )
            logging.info("✓ Datos cargados - Tabla lista para procesar")
        except TimeoutException:
            logging.warning("⚠ El loader persiste tras 60 segundos, pero continuando...")
        
        time.sleep(2)
        return True
        
    except Exception as e:
        logging.error(f"✗ Error clickeando botón 'Realizar búsqueda': {e}")
        return False
        


def boton_contar(driver):
    try:
        boton = WebDriverWait(driver, 15).until(
            EC.element_to_be_clickable((By.ID, "btn_count_documents"))
        )
        driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", boton)
        boton.click()
        logging.info("Conteo de documentos ejecutado")
        time.sleep(5)
        return True
    except Exception as e:
        logging.warning(f"No se pudo ejecutar conteo de documentos: {e}")
        return False


# def boton_contar(driver):
#     try:
#         boton_contar = WebDriverWait(driver, 15).until(
#             EC.element_to_be_clickable((By.XPATH, "//*[@id='btn_count_documents']"))
#         )

#         driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", boton_contar)
#         boton_contar.click()
#         logging.info("Se encontro boton de contar... dando click")

#         # Esperar resultado
#         cantidad = WebDriverWait(driver, 15).until(
#             EC.presence_of_element_located((By.XPATH, "//*[@id='documents_amount_span']"))
#         )
#         time.sleep(10)

#         texto_cantidad = cantidad.text.strip()
#         match = re.search(r'\d+', texto_cantidad)

#         if match:
#             numero = int(match.group())
#         else:
#             logging.error(f"No se pudo extraer número de: {texto_cantidad}")
#             return False

#         logging.info(f"Cantidad de documentos encontrados: {numero}")

#         if numero > 1000:
#             logging.info("son mas de 1000 documentos, ejecutando acciones...")

#             driver.execute_script("window.scrollTo(0, 0);")
#             time.sleep(5)
            

#             boton_documentos = WebDriverWait(driver, 10).until(
#                 EC.element_to_be_clickable((By.XPATH, "//*[@id='box-RECEPCION']/div[1]/div[2]/div/button"))
#             )

#             boton_documentos.click()
#             logging.info("Box de recepcion seleccionado...")

#             for i in range (1, 8):
#                 try:
#                     xpath_li = f"//*[@id='box-RECEPCION']/div[1]/div[2]/div/div/ul/li[{i}]/a/span[1]"

#                     opcion = WebDriverWait(driver, 10).until(
#                         EC.element_to_be_clickable((By.XPATH, xpath_li))
#                     )

#                     opcion.click()
#                     logging.info(f"opcion {i} seleccionado correctamente")

#                     time.sleep(2)

#                 except Exception as e:
#                     logging.error(f"No se pudo seleccionar la opcion {i}: {e}")

#         return True

#     except Exception as e:
#         logging.error(f"✗ Error en boton_contar: {e}")
#         return False
    

# def opciones_uno_a_uno(driver):
#     # seleccionar tipo de documento uno a uno y ejecutar descarga

#     for i in range(1, 8):
#         try:
#             xpath_li = f"//*[@id='box-RECEPCION']/div[1]/div[2]/div/div/ul/li[{i}]/a/span[1]"

#             opcion = WebDriverWait(driver, 10).until(
#                 EC.element_to_be_clickable((By.XPATH, xpath_li))
#             )

#             opcion.click()
#             logging.info(f"opcion {i} seleccionado correctamente")

#             time.sleep(2)

#         except Exception as e:
#             logging.error(f"No se pudo seleccionar la opcion {i}: {e}")
#             continue

#         try:
#             # Seleccionar boton de busqueda tras seleccionar solo un tipo de factura y luego boton contar
#             boton_buscar = WebDriverWait(driver, 10).until(
#                 EC.element_to_be_clickable((By.XPATH, "//button[contains(text(), 'Realizar búsqueda')]"))
#             )
#             #scroll boton buscar
#             driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", boton_buscar)
#             logging.info("Boton de busqueda encontrado... dando click")
#             boton_buscar.click()
#             time.sleep(5)

#             boton_contar = WebDriverWait(driver, 10).until(
#                 EC.element_to_be_clickable((By.XPATH, "//*[@id='btn_count_documents']"))
#             )
#             driver.execute_script("arguments[0].scrollIntoView({block: 'center'})", boton_contar)
#             boton_contar.click()
#             logging.info(f"Opcion {i} procesada con busqueda y conteo. No se intentaran mas opciones.")
#             return True
#         except Exception as e:
#             logging.error(f"No se pudo encontrar el boton de busqueda: {e}")
#             return False

def _filtrar_fechas_y_buscar_legacy(driver, fecha):
    dia = str(int(fecha.split("/")[0]))
    driver.execute_script("window.scrollTo(0, 0);")

    try:
        input_fecha = WebDriverWait(driver, 10).until(
            EC.element_to_be_clickable((By.ID, "dateFrom"))
        )
        input_fecha.click()
        time.sleep(1)

        WebDriverWait(driver, 10).until(
            EC.element_to_be_clickable((By.XPATH, f"//td[@class='day' and text()='{dia}']"))
        ).click()
        logging.info(f"dateFrom actualizado rapido para {fecha}")

        date_end = WebDriverWait(driver, 10).until(
            EC.element_to_be_clickable((By.ID, "dateEnd"))
        )
        date_end.click()
        time.sleep(1)

        while True:
            header_mes = WebDriverWait(driver, 10).until(
                EC.presence_of_element_located((By.XPATH, "/html/body/div[2]/div[1]/table/thead/tr[1]/th[2]"))
            ).text.strip()

            if "Agosto" in header_mes:
                break

            WebDriverWait(driver, 10).until(
                EC.element_to_be_clickable((By.XPATH, "/html/body/div[2]/div[1]/table/thead/tr[1]/th[1]"))
            ).click()
            time.sleep(1.2)

        WebDriverWait(driver, 10).until(
            EC.element_to_be_clickable((By.XPATH, f"//td[@class='day' and text()='{dia}']"))
        ).click()
        logging.info(f"dateEnd actualizado rapido para {fecha}")

    except Exception as e:
        logging.error(f"No se pudo actualizar fechas rapido para {fecha}: {e}")
        return False

    if not boton_buscar(driver):
        logging.error(f"No se pudo ejecutar busqueda para {fecha}.")
        return False

    return True


def _seleccionar_anio_2021(driver):
    driver.find_element(By.XPATH, XPATH_HEADER_MES).click()
    time.sleep(1)

    elemento_anio = driver.find_element(By.XPATH, "/html/body/div[2]/div[2]/table/thead/tr/th[2]")
    anio_detectado = elemento_anio.text.strip()
    logging.info(f"Anio detectado: {anio_detectado}")

    numeros = re.findall(r'\d{4}', anio_detectado)

    if len(numeros) == 1:
        while numeros[0] != "2021":
            driver.find_element(By.XPATH, "/html/body/div[2]/div[2]/table/thead/tr/th[1]").click()
            time.sleep(1)

            elemento_anio = driver.find_element(By.XPATH, "/html/body/div[2]/div[2]/table/thead/tr/th[2]")
            anio_detectado = elemento_anio.text.strip()
            numeros = re.findall(r'\d{4}', anio_detectado)
        return True

    if len(numeros) == 2:
        inicio, fin = int(numeros[0]), int(numeros[1])
        if inicio <= 2021 <= fin:
            WebDriverWait(driver, 10).until(
                EC.element_to_be_clickable((By.XPATH, "//span[text()='2021']"))
            ).click()
            time.sleep(1)
            return True

    while "2021" not in numeros:
        driver.find_element(By.XPATH, "/html/body/div[2]/div[2]/table/thead/tr/th[1]").click()
        time.sleep(1)
        elemento_anio = driver.find_element(By.XPATH, "/html/body/div[2]/div[2]/table/thead/tr/th[2]")
        anio_detectado = elemento_anio.text.strip()
        numeros = re.findall(r'\d{4}', anio_detectado)

    WebDriverWait(driver, 10).until(
        EC.element_to_be_clickable((By.XPATH, "//span[text()='2021']"))
    ).click()
    time.sleep(1)
    return True


def _seleccionar_date_end(driver, fecha, dia, mes, nombre_mes):
    date_end = WebDriverWait(driver, 10).until(
        EC.element_to_be_clickable((By.ID, "dateEnd"))
    )
    date_end.click()
    logging.info("Calendario dateEnd abierto")
    time.sleep(1)

    WebDriverWait(driver, 10).until(
        EC.visibility_of_element_located((By.XPATH, "/html/body/div[2]"))
    )

    if mes != 12:
        _ir_al_mes_visible(driver, nombre_mes, direccion="anterior")

    _seleccionar_dia_visible(driver, dia)
    logging.info(f"dateEnd listo para {fecha}")


def filtrar_fechas(driver, fecha):
    try:
        fecha_dt, nombre_mes = _obtener_fecha_descarga(fecha)
        dia = str(fecha_dt.day)
        mes = fecha_dt.month
    except Exception as e:
        logging.error(f"Fecha no valida para descargar {fecha}: {e}")
        return False

    try:
        input_fecha = WebDriverWait(driver, 10).until(
            EC.element_to_be_clickable((By.ID, "dateFrom"))
        )
        input_fecha.click()
        logging.info("Calendario dateFrom abierto")
        time.sleep(1)

        _seleccionar_anio_2021(driver)

        xpath_mes = f"//span[@class='month'][{mes}]"
        WebDriverWait(driver, 10).until(
            EC.element_to_be_clickable((By.XPATH, xpath_mes))
        ).click()
        time.sleep(1)

        _seleccionar_dia_visible(driver, dia)
        logging.info(f"dateFrom listo para {fecha}")

        _seleccionar_date_end(driver, fecha, dia, mes, nombre_mes)
        time.sleep(7)
        return True

    except Exception as e:
        logging.error(f"No se pudieron seleccionar fechas en calendario: {e}")
        return False


def filtrar_fechas_y_buscar(driver, fecha):
    try:
        fecha_dt, nombre_mes = _obtener_fecha_descarga(fecha)
        dia = str(fecha_dt.day)
        mes = fecha_dt.month
    except Exception as e:
        logging.error(f"Fecha no valida para descargar {fecha}: {e}")
        return False

    driver.execute_script("window.scrollTo(0, 0);")

    try:
        input_fecha = WebDriverWait(driver, 10).until(
            EC.element_to_be_clickable((By.ID, "dateFrom"))
        )
        input_fecha.click()
        time.sleep(1)

        _ir_al_mes_visible(driver, nombre_mes, direccion="siguiente")
        _seleccionar_dia_visible(driver, dia)
        logging.info(f"dateFrom actualizado rapido para {fecha}")

        _seleccionar_date_end(driver, fecha, dia, mes, nombre_mes)

    except Exception as e:
        logging.error(f"No se pudo actualizar fechas rapido para {fecha}: {e}")
        return False

    if not boton_buscar(driver):
        logging.error(f"No se pudo ejecutar busqueda para {fecha}.")
        return False

    return True

