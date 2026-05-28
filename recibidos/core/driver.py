from core.imports import *
from config.settings import *


def iniciar_driver(download_dir=None):

    service = ChromeService(ChromeDriverManager().install())
    options = webdriver.ChromeOptions()

    

    options.add_argument(r"--user-data-dir=C:\ChromeProfiles\CEN_Profile_2")
    
    options.add_experimental_option(
        "excludeSwitches",
        ["enable-automation"]
    )
    options.add_experimental_option(
        "useAutomationExtension",
        False
    )

    options.add_argument("--disable-blink-features=AutomationControlled")
    
    final_dir = download_dir or DOWNLOADS_EMITIDOS
    prefs = {
        "download.default_directory": final_dir,
        "download.prompt_for_download": False,
        "download.directory_upgrade": True,
        "safebrowsing.enabled": True
    }
    options.add_experimental_option("prefs", prefs)
    driver = webdriver.Chrome(service=service, options=options)
    
    driver.execute_script("""
    Object.defineProperty(navigator, 'webdriver', {
    get: () => undefined
    })

    """)
    
    logging.info(f"Chrome configurado para descargar en: {final_dir}")
    return driver