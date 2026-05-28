from config.settings import *
from core.imports import *

def cargar_progreso():

    estructura_default = {
        "Ultima_ejecucion": datetime.now().isoformat(),
        "fechas_procesadas": {},
        "current_date": ""
    }

    try:
        os.makedirs(os.path.dirname(PROGRESS_FILE), exist_ok=True)
        if os.path.exists(PROGRESS_FILE):
            try:
                with open(PROGRESS_FILE, 'r', encoding='utf-8') as f:
                    contenido = f.read(). strip()
                    if not contenido:
                        logging.warning("Archivo progressHistoricos2.json esta vacio, usando estructura default")
                        guardar_progreso(estructura_default)
                        return estructura_default
                    
                    try:
                        return json.loads(contenido)
                    except json.JSONDecodeError as je:
                        logging.error(f"error descodificando JSON: {je}. Usando estructura default")
                        
                        backup_name = f"progress_backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"

                        try:
                            shutil.copy2(PROGRESS_FILE, backup_name)
                            logging.info(f"Backup del archivo corrupto guardado como {backup_name}")
                        except Exception as be:
                            logging.error(f"No se pudo hacer backup del archivo corrupto: {be}")
                        guardar_progreso(estructura_default)
                        return estructura_default
            except IOError as e:
                logging.error(f"Error de I/o leyendo el archivo: {e}. Usando estructura default")
                guardar_progreso(estructura_default)
                return estructura_default
            except Exception as e:
                logging.error(f"Error leyendo el archivo: {e}. Usando estructura default")
                guardar_progreso(estructura_default)
                return estructura_default
        else:
            logging.info ("Archivo progress.json no existe, creando nuevo")
            guardar_progreso(estructura_default)
            return estructura_default
    except Exception as e:
        logging.error(f"Error al cargar el progreso: {e}, usando estructura default")
        return estructura_default

def actualizar_progreso_documento(fecha, pagina, identificador, progreso, completada=False):

    if fecha not in progreso["fechas_procesadas"]:
        progreso["fechas_procesadas"][fecha] = {
            
            "completed": False,
            "timestamp": datetime.now().isoformat(),
            "last_page": 1,
            "last_id": "",
            "processed_ids": []
        }

    fecha_data = progreso["fechas_procesadas"][fecha]
    if completada:
        fecha_data["completed"] = True
    else:
        fecha_data["last_page"] = pagina
        fecha_data["last_id"] = pagina
        if identificador and identificador not in fecha_data["processed_ids"]:
            fecha_data["processed_ids"].append(identificador)

    guardar_progreso(progreso)

def obtener_ultimo_progreso(fecha, progreso):
    if fecha in progreso["fechas_procesadas"]:
        data = progreso["fechas_procesadas"][fecha]
        return {
            "completed": data.get("completed", False),
            "last_page": data.get("last_page", 1),
            "last_id": data.get("last_id", ""),
            "processed_ids": data.get("processed_ids", [])
        }
    return {
        "completed": False,
        "last_page": 1,
        "last_id": "",
        "processed_ids": []
    }

def guardar_progreso(progreso):
    """Guarda el progreso en el archivo JSON."""
    try:
        # Escribir con encoding explícito para evitar problemas de caracteres
        os.makedirs(os.path.dirname(PROGRESS_FILE), exist_ok=True)
        with open(PROGRESS_FILE, 'w', encoding='utf-8') as f:
            json.dump(progreso, f, indent=4, ensure_ascii=False)
        logging.debug(f"Progreso guardado exitosamente")
    except IOError as e:
        logging.error(f"Error de I/O al guardar progreso: {e}")
        # Intentar guardar con nombre alternativo como backup
        try:
            backup_name = f"progress_backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
            with open(backup_name, 'w', encoding='utf-8') as f:
                json.dump(progreso, f, indent=4, ensure_ascii=False)
            logging.warning(f"Progreso guardado en backup: {backup_name}")
        except Exception as e2:
            logging.error(f"No se pudo guardar ni el backup: {e2}")
    except json.JSONEncodeError as e:
        logging.error(f"Error de JSON al guardar progreso: {e}")
    except Exception as e:
        logging.error(f"Error desconocido al guardar el progreso: {e}")

def fecha_ya_procesada(fecha, progreso):
    """Verifica si una fecha ya fue procesada completamente."""
    if fecha in progreso["fechas_procesadas"]:
        return progreso["fechas_procesadas"][fecha].get("completed", False)
    return False

def marcar_fecha_procesada(fecha, progreso):
    """Marca una fecha como procesada completamente."""
    actualizar_progreso_documento(fecha, 0, "", progreso, completada=True)


                    
                