"""
CONFIGURACIÓN GLOBAL DEL PROYECTO
==================================
Archivo centralizado para definir configuración compartida entre módulos
(emitidos y recibidos) sin duplicar código.

Cambios necesarios se hacen AQUÍ, no en cada carpeta.
"""

from datetime import datetime
import os

# ============================================================================
# 1. DEFINICIÓN DE RANGOS DE MESES PERMITIDOS
# ============================================================================
# Cambiar este valor a "ENERO_JULIO" o "AGOSTO_DICIEMBRE" según necesites

RANGO_MESES = os.environ.get("CEN_RANGO_MESES", "AGOSTO_DICIEMBRE")

# Mapeo de rangos de meses
MESES_DISPONIBLES = {
    "AGOSTO_DICIEMBRE": {
        8: {"nombre": "Agosto", "dias": range(1, 32)},
        9: {"nombre": "Septiembre", "dias": range(1, 31)},
        10: {"nombre": "Octubre", "dias": range(1, 32)},
        11: {"nombre": "Noviembre", "dias": range(1, 31)},
        12: {"nombre": "Diciembre", "dias": range(1, 32)},
    },
    "ENERO_JULIO": {
        1: {"nombre": "Enero", "dias": range(1, 32)},
        2: {"nombre": "Febrero", "dias": range(1, 29)},
        3: {"nombre": "Marzo", "dias": range(1, 32)},
        4: {"nombre": "Abril", "dias": range(1, 31)},
        5: {"nombre": "Mayo", "dias": range(1, 32)},
        6: {"nombre": "Junio", "dias": range(1, 31)},
        7: {"nombre": "Julio", "dias": range(1, 32)},
    },
}

# ============================================================================
# 2. CONFIGURACIÓN POR MÓDULO (EMITIDOS vs RECIBIDOS)
# ============================================================================
MODULOS_CONFIG = {
    "emitidos": {
        "tipo_servicio": "EMISION",
        "id_box": "box-EMISION",
        "nombre_humano": "Emitidos",
    },
    "recibidos": {
        "tipo_servicio": "RECEPCION",
        "id_box": "box-RECEPCION",
        "nombre_humano": "Recibidos",
    },
}

# ============================================================================
# 3. FECHAS POR DEFECTO (pueden ser sobreescritas por cada módulo)
# ============================================================================
FECHAS_DEFECTO = {
    "emitidos": {
        "fecha_inicial": "31/08/2021",
        "fecha_final": "01/09/2021",
    },
    "recibidos": {
        "fecha_inicial": "31/08/2021",
        "fecha_final": "01/09/2021",
    },
}

# ============================================================================
# FUNCIONES AUXILIARES
# ============================================================================

def obtener_meses_actuales():
    """Retorna los meses configurados actualmente según RANGO_MESES"""
    return MESES_DISPONIBLES.get(RANGO_MESES, {})


def obtener_rango_meses_permitidos():
    """Retorna una descripción del rango de meses permitidos"""
    return RANGO_MESES.replace("_", " - ").lower()


def obtener_config_modulo(modulo_nombre):
    """Retorna la configuración específica de un módulo"""
    return MODULOS_CONFIG.get(modulo_nombre, {})


def obtener_fechas_modulo(modulo_nombre):
    """Retorna las fechas por defecto de un módulo"""
    rango_env = os.environ.get("CEN_RANGO_MESES")
    if rango_env:
        return calcular_fechas_automaticas(rango_env, 2021)
    return FECHAS_DEFECTO.get(modulo_nombre, {})


def validar_fecha_en_rango(fecha_str, formato="%d/%m/%Y"):
    """
    Valida si una fecha está dentro del rango de meses permitido
    
    Args:
        fecha_str: Fecha en formato string (ej: "31/08/2021")
        formato: Formato de la fecha
    
    Returns:
        tuple: (datetime_obj, nombre_mes) si es válida
        
    Raises:
        ValueError: Si la fecha está fuera del rango permitido
    """
    meses_permitidos = obtener_meses_actuales()
    fecha_dt = datetime.strptime(fecha_str, formato)
    info_mes = meses_permitidos.get(fecha_dt.month)

    if not info_mes or fecha_dt.day not in info_mes["dias"]:
        rango_text = obtener_rango_meses_permitidos()
        raise ValueError(
            f"Fecha {fecha_str} fuera del rango permitido ({rango_text}): {fecha}"
        )

    return fecha_dt, info_mes["nombre"]


def calcular_fechas_automaticas(rango_meses, año=2021):
    """
    Calcula automáticamente fecha_inicial y fecha_final según el rango de meses
    
    Args:
        rango_meses: "AGOSTO_DICIEMBRE" o "ENERO_JULIO"
        año: Año para las fechas (default: 2021)
    
    Returns:
        dict: {"fecha_inicial": "01/08/2021", "fecha_final": "31/12/2021"}
    
    Ejemplo:
        calcular_fechas_automaticas("ENERO_JULIO", 2021)
        → {"fecha_inicial": "01/01/2021", "fecha_final": "31/07/2021"}
    """
    meses_config = MESES_DISPONIBLES.get(rango_meses, {})
    
    if not meses_config:
        raise ValueError(f"Rango de meses inválido: {rango_meses}")
    
    # Obtener primer y último mes del rango
    meses_numeros = sorted(meses_config.keys())
    primer_mes = meses_numeros[0]
    ultimo_mes = meses_numeros[-1]
    
    # Calcular primer día del primer mes
    fecha_inicial = datetime(año, primer_mes, 1)
    
    # Calcular último día del último mes
    if ultimo_mes == 12:
        # Si es diciembre, el siguiente mes es enero del año siguiente
        fecha_final = datetime(año + 1, 1, 1)
    else:
        # Si no, es el siguiente mes
        fecha_final = datetime(año, ultimo_mes + 1, 1)
    
    # Restar un día para obtener el último día del mes
    fecha_final = fecha_final - __import__('datetime').timedelta(days=1)
    
    return {
        "fecha_inicial": fecha_inicial.strftime("%d/%m/%Y"),
        "fecha_final": fecha_final.strftime("%d/%m/%Y"),
    }


def obtener_fechas_dinamicas(rango_meses, modulo_nombre, año=2021):
    """
    Obtiene fechas dinámicas según el rango de meses y módulo
    
    Args:
        rango_meses: "AGOSTO_DICIEMBRE" o "ENERO_JULIO"
        modulo_nombre: "emitidos" o "recibidos"
        año: Año para las fechas (default: 2021)
    
    Returns:
        dict: {"fecha_inicial": "...", "fecha_final": "..."}
    """
    return calcular_fechas_automaticas(rango_meses, año)


def actualizar_rango_meses(nuevo_rango):
    """
    Actualiza el RANGO_MESES globalmente (para uso desde servidor)
    
    Args:
        nuevo_rango: "AGOSTO_DICIEMBRE" o "ENERO_JULIO"
    """
    global RANGO_MESES
    if nuevo_rango not in MESES_DISPONIBLES:
        raise ValueError(f"Rango inválido: {nuevo_rango}")
    RANGO_MESES = nuevo_rango


def actualizar_fechas_modulo(modulo_nombre, fecha_inicial, fecha_final):
    """
    Actualiza las fechas de un módulo específico
    
    Args:
        modulo_nombre: "emitidos" o "recibidos"
        fecha_inicial: "01/01/2021"
        fecha_final: "31/07/2021"
    """
    global FECHAS_DEFECTO
    if modulo_nombre not in FECHAS_DEFECTO:
        raise ValueError(f"Módulo inválido: {modulo_nombre}")
    
    FECHAS_DEFECTO[modulo_nombre] = {
        "fecha_inicial": fecha_inicial,
        "fecha_final": fecha_final,
    }


if __name__ == "__main__":
    # Pequeño test para verificar que todo funciona
    print(f"Rango actual: {obtener_rango_meses_permitidos()}")
    print(f"Meses: {list(obtener_meses_actuales().keys())}")
    print(f"Config emitidos: {obtener_config_modulo('emitidos')}")
    print(f"Config recibidos: {obtener_config_modulo('recibidos')}")
