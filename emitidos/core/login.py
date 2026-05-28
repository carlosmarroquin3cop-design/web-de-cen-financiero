from core.imports import *



def login(driver):
    try:
        driver.maximize_window()
        logging.info("Iniciando carga de la pagina...")
        driver.get('https://cenf.cen.biz/site/')

        # --- PARTE 1: LOGIN (CON TRY PARA NO DETENERSE) ---
        try:
            # Esperar a que el campo de usuario esté presente
            # user_input = WebDriverWait(driver, 10).until(
            #     EC.presence_of_element_located((By.ID, "username"))
            # )
            # pass_input = driver.find_element(By.ID, "password")
            
            # # # Limpiar y escribir con una pequeña pausa
            # user_input.clear()
            # user_input.send_keys('javier_perdomo@copservir.com')
            # time.sleep(0.5)
            # pass_input.clear()
            # pass_input.send_keys('Cl4v31234*')
            # logging.info("Credenciales escritas.")

            login_btn = WebDriverWait(driver, 10).until(
                EC.element_to_be_clickable((By.ID, "button-login"))
            )
            driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", login_btn)
            time.sleep(10)
            login_btn.click()
            logging.info("Click en Entrar ejecutado.")

            try:
                WebDriverWait(driver, 8).until(
                    EC.presence_of_element_located((By.CSS_SELECTOR, "section div.leftpanel"))
                )
                logging.info("Dashboard detectado despues del login.")
            except TimeoutException:
                page_text = driver.find_element(By.TAG_NAME, "body").text.lower()
                if "captcha" in page_text:
                    screenshot = "login_captcha_error.png"
                    driver.save_screenshot(screenshot)
                    logging.error(
                        f"El portal esta solicitando validacion captcha. "
                        f"Se guardo captura en {screenshot}."
                    )
                    input(
                        "El portal esta pidiendo captcha. Si aparece algo en el navegador, "
                        "resuelvelo o revisa la captura y luego presiona ENTER para continuar..."
                    )
                else:
                    logging.warning("No se detecto dashboard aun; esperando unos segundos mas...")

            time.sleep(5) # Espera necesaria para que el dashboard cargue
        except Exception as e:
            logging.warning(f"No se pudo completar el formulario de login (quizás ya estás dentro): {e}")

        # --- PARTE 2: NAVEGACIÓN (FORZAR ENTRADA A MENÚS) ---
        logging.info("Intentando acceder a los menús de Comprobantes...")
        
        # 1. Clic en el menú lateral principal
        menu_principal = WebDriverWait(driver, 15).until(
            EC.element_to_be_clickable((By.CSS_SELECTOR, 'body > section > div.leftpanel > div.leftpanelinner > ul > li:nth-child(2) > a'))
        )
        menu_principal.click()
        time.sleep(1)

        # 2. Clic en el submenú (item 10 - Comprobantes)
        sub_menu = WebDriverWait(driver, 10).until(
            EC.element_to_be_clickable((By.CSS_SELECTOR, 'body > section > div.leftpanel > div.leftpanelinner > ul > li.nav-parent.nav-active > ul > li:nth-child(10) > a'))
        )
        sub_menu.click()
        logging.info("Navegación a la sección de historicos exitosa.")

        return True 

    except Exception as e:
        logging.error(f"Error durante el logeo: {e}")
        return False