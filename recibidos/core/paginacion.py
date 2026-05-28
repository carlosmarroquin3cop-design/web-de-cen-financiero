from core.imports import *


def boton_next_page(driver):
    try:
        boton_next = WebDriverWait(driver, 15).until(
            EC.element_to_be_clickable((By.CSS_SELECTOR, "#answerTable > div.bootstrap-table > div.fixed-table-container > div.fixed-table-pagination > div.pull-right.pagination > ul > li.page-next > a"))
        )

        li_next = boton_next.find_element(By.XPATH, "./..")
        if "disabled" in li_next.get_attribute("class").lower():
            logging.info("No hay mas paginas disponibles.")
            return False

        driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", boton_next)
        boton_next.click()
        logging.info("Boton de siguiente pagina encontrado... dando click")
        time.sleep(5)

        try:
            numero_pagina = WebDriverWait(driver, 10).until(
                EC.presence_of_element_located((By.CSS_SELECTOR, "#answerTable li.page-number.active > a"))
            )
            pagina_detectada = numero_pagina.text.strip()
            logging.info(f"Pagina Actual: {pagina_detectada}")
            if pagina_detectada == "1":
                logging.info("El portal regreso a pagina 1 despues de dar siguiente.")
                return "VOLVIO_PAGINA_1"
        except Exception as e:
            logging.warning(f"No se pudo detectar pagina actual despues de avanzar: {e}")

        return True

    except Exception as e:
        logging.error(f"No se encontro el boton de siguiente pagina...: {e}")
        return False
