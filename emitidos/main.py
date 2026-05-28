from utils.logger import logging

from core.driver import *

from core.login import *

from core.filtros import (
    boton_buscar,
    # boton_contar,
    filtrar_fechas,
    filtrar_fechas_y_buscar,
    filtros_comprobantes,
    # opciones_uno_a_uno,
)

from core.descarga_tabla import descargar_filas_tabla



from core.paginacion import boton_next_page
from datetime import datetime, timedelta
from services.progress_service import cargar_progreso, guardar_progreso, marcar_fecha_procesada, fecha_ya_procesada
import sys
import os

# Importar configuración global desde la raíz del proyecto
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from config_global import obtener_fechas_modulo

# Detectar módulo actual (emitidos o recibidos)
MODULO_ACTUAL = os.path.basename(os.path.dirname(os.path.abspath(__file__)))


def main():

    driver = None

    try:
        progreso = cargar_progreso()
        
        # Obtener fechas dinámicamente desde config_global
        fechas_config = obtener_fechas_modulo(MODULO_ACTUAL)
        fecha_inicial = datetime.strptime(fechas_config["fecha_inicial"], "%d/%m/%Y")
        fecha_final = datetime.strptime(fechas_config["fecha_final"], "%d/%m/%Y")

        driver = iniciar_driver()

        if login(driver):
            logging.info("Inicio de sesion exitoso..")

            filtros_comprobantes(driver)

            # boton_contar(driver)

            # opciones_uno_a_uno(driver)

            fecha_actual = fecha_inicial
            usar_filtro_completo = True
            while fecha_actual <= fecha_final:
                fecha_progreso = fecha_actual.strftime("%d/%m/%Y")

                if fecha_ya_procesada(fecha_progreso, progreso):
                    logging.info(f"Fecha {fecha_progreso} ya procesada, saltando...")
                    fecha_actual += timedelta(days=1)
                    continue

                progreso["current_date"] = fecha_progreso
                guardar_progreso(progreso)
                logging.info(f"Iniciando proceso para fecha {fecha_progreso}")

                if usar_filtro_completo:
                    filtro_ok = filtrar_fechas(driver, fecha_progreso) and boton_buscar(driver)
                    usar_filtro_completo = False
                else:
                    filtro_ok = filtrar_fechas_y_buscar(driver, fecha_progreso)

                if not filtro_ok:
                    logging.error(f"No se pudo preparar la busqueda para {fecha_progreso}. Saltando al siguiente dia.")
                    fecha_actual += timedelta(days=1)
                    usar_filtro_completo = True
                    continue

                pagina_actual = 1
                while True:
                    logging.info(f"Iniciando procesamiento de pagina {pagina_actual} para {fecha_progreso}")
                    descargar_filas_tabla(driver, 1, 100, fecha_progreso, pagina_actual, progreso)

                    resultado_next = boton_next_page(driver)

                    if resultado_next == "VOLVIO_PAGINA_1":
                        logging.info(f"El portal volvio a pagina 1. Fecha {fecha_progreso} finalizada.")
                        marcar_fecha_procesada(fecha_progreso, progreso)
                        break

                    if not resultado_next:
                        logging.info(f"No hay mas paginas para la fecha {fecha_progreso}.")
                        marcar_fecha_procesada(fecha_progreso, progreso)
                        break

                    pagina_actual += 1

                fecha_actual += timedelta(days=1)

        else:
            logging.error("No se pudo completar el login. abierto.")

    except KeyboardInterrupt:
        logging.info("Interrupcion manula por el usuario detectado")
    except Exception as e:
        logging.critical(f"Error fatal inesperado: {e}")
    finally:
        logging.info("Proceso Finalizado")


if __name__ == "__main__":
    main()
