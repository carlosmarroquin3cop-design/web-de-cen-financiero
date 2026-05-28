from core.imports import *


def cerrar_modal(driver, timeout=5):
    """detecta y cierra el modal de error "mensaje de notificacion" si aparece."""

    try:
        #se verifica si el modal esta visible usando el id del ocontenedor
        try: 
            modal_elem = WebDriverWait(driver, timeout).until(
                EC.visibility_of_element_located((By.ID, "msgModal"))
            )
            logging.warning("Se detecto el modal, intentado cerrarlo....")
        except TimeException:
            return False

        #modal visible. ahora buscar y hacer clic en el boton aceptar
        botones_a_intentar = [
            (By.XPATH, '//*[@id="msgModal"]/div/div/div[3]/button', "XPATH oficial"),
            (By.CSS_SELECTOR, '#msgModal > div > div > div.modal-footer > button', "CSS oficial"),
            (By.CSS_SELECTOR, '#msgModal button.btn', "CSS alternativo btn"),
            (By.CSS_SELECTOR, '.modal-footer button', "CSS genérico"),
            (By.XPATH, '//button[contains(@class, "btn")]', "XPATH genérico"),
        ]

        boton_clickeado = False
        for locator_type, locator_value, descripcion in botones_a_intentar:
            try:
                boton = WebDriverWait(driver, 2).until(
                    EC.element_to_be_clickable((locator_type, locator_value))
                )
                logging.info(f" Boton Encontrado: {descripcion}")
                driver.execute_script("arguments[0].click();", boton)
                logging.info(f" boton clickeado: {descripcion}")
                time.sleep(0.5)
                break
            except Exception as e:
                logging.debug(f"No se pudo usar{descripcion}: {e}")
                continue
        
        if not boton_clickeado:
            logging.warning("Boton no encontrado con ningun selector, intentando ESC")
            try:
                actions = webdriver.ActionChains(driver)
                actions.send_keys(Keys.ESCAPE).perform()
                time.sleep(0.5)
            except Exception as e:
                    logging.warning(f" ESC fallo: {e}")

                    try:
                        driver.exceute_script("""
                            var modal = document.getElementById('msgModal');
                            if(modal) { 
                                modal.style.display = 'none'; 
                                modal.classList.remove('in');
                            }
                            var backdrop = document.querySelector('.modal-backdrop');
                            if(backdrop) { backdrop.style.display = 'none'; }
                        """)
                        logging.info("  → Modal ocultado por JavaScript")
                        time.sleep(0.5)
                    except Exception as js_error:
                        logging.error(f"  ✗ Fallo en JavaScript: {js_error}") 

        
        try: 
            WebDriverWait(driver, 3).until(
                EC.invisibility_of_element_located((By.ID, "msgModal"))
            )
            logging.info("Modal de notificacio cerrado exitosamente")
            time.sleep(1)
            return True
        except TimeoutException:
            logging.warning("modal aun visible tras intento de cierro forzando ocultarlo...")
            try:
                driver.except_script("""
                document.getElementById('msgModal').style.display = 'none';
                    var backdrops = document.querySelectorAll('.modal-backdrop');
                    backdrops.forEach(b => b.style.display = 'none');
                """)
                time.sleep(1)
                return True
            except Exception as e:
                logging.error(f"✗ No se pudo forzar cierre: {e}")
                return False

    except Exception as e:
        logging.debug(f"No se pudo cerrar el modal de notificacion....: {e}")
        return False

def cerrar_modal_si_aparece(driver, timeout=3):

    try:
        return cerrar_modal(driver, timeout)
    except Exception as e:
        logging.debug(f"No apareció modal: {e}")
        return False