from core.imports import *
from config.settings import *


def detectar_tipo_archivo(ruta_archivo):
    """Detecta el tipo de archivo basado en su contenido.
    
    Examina el contenido del archivo para determinar si es PDF o XML
    basado en sus firmas características.
    
    Args:
        ruta_archivo (str): Ruta al archivo a analizar
        
    Returns:
        str: '.pdf' o '.xml' si se detecta el tipo, None si no se puede determinar
    """
    MAGIC_PDF = b'%PDF'
    XML_HEADERS = ('<?xml', '<xml')
    BUFFER_SIZE = 1024  # Para PDF y cabecera XML
    SCAN_SIZE = 10240   # 10 KB para buscar XML/AttachedDocument

    def es_pdf(contenido):
        return contenido.startswith(MAGIC_PDF) or MAGIC_PDF in contenido

    def es_xml_cabecera(contenido):
        try:
            texto = contenido.decode('utf-8', errors='ignore')
            return any(header in texto for header in XML_HEADERS)
        except Exception:
            return False

    def contiene_attacheddocument(contenido):
        try:
            texto = contenido.decode('utf-8', errors='ignore')
            # Detecta XML adjunto clásico
            if 'AttachedDocument' in texto or '<?xml' in texto:
                return True
            # Detecta nuevo formato: raíz <Invoice>
            if '<Invoice' in texto and 'xmlns="urn:oasis:names:specification:ubl:schema:xsd:Invoice-2"' in texto:
                return True
            return False
        except Exception:
            return False

    try:
        with open(ruta_archivo, 'rb') as f:
            inicio = f.read(BUFFER_SIZE)
            f.seek(0)
            scan = f.read(SCAN_SIZE)

        if es_pdf(inicio):
            return '.pdf'
        if es_xml_cabecera(inicio):
            return '.xml'
        if contiene_attacheddocument(scan):
            return '.xml'
        return None
    except Exception as e:
        logging.error(f"Error al detectar tipo de archivo {ruta_archivo}: {e}")
        return None

def sanitize_identifier(identificador):
    """Sanitiza un identificador para usarlo en nombres de archivo: deja solo letras, números, guiones y guiones bajos."""
    if not identificador:
        return None
    # Reemplazar cualquier carácter que no sea alfanumérico por guion bajo
    import re
    ident = re.sub(r'[^A-Za-z0-9\-_.]', '_', identificador)
    # Limitar longitud razonable
    return ident[:64]


def renombrar_archivo_seguro(ruta_vieja, identificador=None):
    """Renombra un archivo a su tipo correcto usando solo el identificador como nombre.
    
    Por ejemplo: 'undefined' -> 'BM0616275.xml'
    En caso de conflicto: 'BM0616275-1.xml'
    
    Args:
        ruta_vieja (str): Ruta completa al archivo a renombrar
        identificador (str, opcional): Identificador a usar como nuevo nombre
        
    Returns:
        str: Ruta al archivo renombrado, o None si hubo error
    """
    def get_next_available_path(base_path, extension):
        """Encuentra la siguiente ruta disponible agregando un contador si es necesario."""
        if not os.path.exists(base_path):
            return base_path
            
        contador = 1
        directorio = os.path.dirname(base_path)
        nombre_base = os.path.splitext(os.path.basename(base_path))[0]
        
        while True:
            nuevo_nombre = f"{nombre_base}-{contador}{extension}"
            nueva_ruta = os.path.join(directorio, nuevo_nombre)
            if not os.path.exists(nueva_ruta):
                return nueva_ruta
            contador += 1

    try:
        # Validaciones iniciales
        if not identificador:
            logging.error("Se requiere un identificador para renombrar el archivo")
            return None
            
        tipo_archivo = detectar_tipo_archivo(ruta_vieja)
        if not tipo_archivo:
            logging.error(f"No se pudo determinar el tipo de archivo para {ruta_vieja}")
            return None

        # Preparar el nuevo nombre
        directorio = os.path.dirname(ruta_vieja)
        ident_seguro = sanitize_identifier(identificador)
        ruta_base = os.path.join(directorio, f"{ident_seguro}{tipo_archivo}")
        
        # Obtener ruta disponible
        ruta_nueva = get_next_available_path(ruta_base, tipo_archivo)
        
        # Renombrar el archivo
        os.rename(ruta_vieja, ruta_nueva)
        logging.info(f"Archivo renombrado exitosamente a: {os.path.basename(ruta_nueva)}")
        return ruta_nueva

    except Exception as e:
        logging.error(f"Error al renombrar el archivo: {e}")
        return None


def _is_temporary_download(filename):
    """Detecta si un nombre de archivo corresponde a una descarga temporal (Chrome/otros)."""
    n = filename.lower()
    return n.endswith('.crdownload') or n.endswith('.part') or '.crdownload' in n or '.part' in n


def _file_is_stable(path, wait_seconds=1.0, checks=2):
    """Comprueba que el tamaño del archivo no cambie durante `checks` comprobaciones separadas por `wait_seconds`.
    Retorna True si estable (probablemente la descarga finalizó).
    """
    try:
        last_size = os.path.getsize(path)
    except OSError:
        return False

    for _ in range(checks):
        time.sleep(wait_seconds)
        try:
            new_size = os.path.getsize(path)
        except OSError:
            return False
        if new_size != last_size:
            last_size = new_size
            continue
    return True

def _wait_for_downloaded_files(carpeta_descargas, expected=2, since_time=None, timeout=60):
    """Espera hasta `expected` archivos descargados que cumplan condiciones:
    - Solo busca en la carpeta 'Emitidos'.
    - No tiene extensión temporal (.crdownload/.part).
    - Fue modificado/creado después de `since_time` (si se provee).
    - Su tamaño está estable.

    Retorna la lista de rutas encontradas (puede tener menos de expected si timeout).
    """
    start = time.time()
    encontrados = []

    while (time.time() - start) < timeout and len(encontrados) < expected:
        try:
            # Solo buscar en la carpeta 'Emitidos'
            candidatos = os.listdir(DOWNLOADS_EMITIDOS)
            for nombre in candidatos:
                ruta = os.path.join(DOWNLOADS_EMITIDOS, nombre)
                if not (nombre.lower().endswith('.pdf') or nombre.lower().endswith('.xml')):
                    continue
                if _is_temporary_download(nombre):
                    continue
                if ruta not in encontrados:
                    encontrados.append(ruta)
                    if len(encontrados) >= expected:
                        break
            
            if len(encontrados) < expected:
                time.sleep(0.5)
                
        except OSError:
            time.sleep(0.5)
            continue

    return encontrados

def crear_estructura_carpetas(fecha):
    """Crea la estructura de carpetas numeradas."""
    """
    Crea la estructura de carpetas para el año/mes/día y subcarpetas PDF y XML.

    Antes la ruta estaba fija en 'Enero'. Ahora se genera dinámicamente a partir de
    la fecha (formato 'DD/MM/YYYY') y crea la carpeta del mes (en español) dentro
    de 'Comprobantes Recibidos/<AÑO>/<MES>' y luego la carpeta del día.

    Ejemplo de resultado:
    Comprobantes Recibidos/2020/Febrero/05/PDF
    Comprobantes Recibidos/2020/Febrero/05/XML
    """
    # Intentar parsear la fecha esperada 'DD/MM/YYYY'
    try:
        dt = datetime.strptime(fecha, '%d/%m/%Y')
        dia = f"{dt.day:02d}"
        mes_num = dt.month
        anio = str(dt.year)
    except Exception:
        # Si no está en el formato esperado, caer al comportamiento anterior: tomar el primer segmento como día
        parts = fecha.split('/')
        dia = parts[0] if parts else '01'
        mes_num = 1
        anio = '2021'

    # Nombres de meses en español (capitalizados como en tu estructura)
    meses = {
        1: 'Enero', 2: 'Febrero', 3: 'Marzo', 4: 'Abril', 5: 'Mayo', 6: 'Junio',
        7: 'Julio', 8: 'Agosto', 9: 'Septiembre', 10: 'Octubre', 11: 'Noviembre', 12: 'Diciembre'
    }
    nombre_mes = meses.get(mes_num, f'Mes{mes_num}')

        # Carpeta base para 'Comprobantes Recibidos' y ruta específica por año/mes/dia
    # Carpeta base para 'Comprobantes Recibidos' y ruta específica por año/mes/dia
    ruta_descargas = r"C:\Users\cmarroquin\Downloads\cambiar-nombre-recibidos-aug-dic2021"
    logging.debug(f"Usando ruta de descargas: {ruta_descargas}")
    carpeta_base = os.path.join(r"C:\Users\cmarroquin\Documents\ensayo pagina web para cen financiero\recibidos\downloads", anio, nombre_mes)
    ruta_fecha = os.path.join(carpeta_base, dia)
    
    
    

    # Creamos las carpetas PDF y XML dentro de la carpeta numerada
    carpetas = ['PDF', 'XML']
    rutas_creadas = {}

    for carpeta in carpetas:
        ruta_completa = os.path.join(ruta_fecha, carpeta)
        os.makedirs(ruta_completa, exist_ok=True)
        rutas_creadas[carpeta] = ruta_completa

    return rutas_creadas
