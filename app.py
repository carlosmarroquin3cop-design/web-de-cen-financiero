"""
SERVIDOR FLASK - Automatización CEN Financiero
===============================================

Servidor que recibe solicitudes desde index.html y ejecuta los módulos
(emitidos/recibidos) con configuración dinámica según lo seleccionado
en el navegador.
"""

from flask import Flask, render_template, request, jsonify
import subprocess
import sys
import os
import threading
from datetime import datetime
import json

# Importar configuración global
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from config_global import (
    actualizar_rango_meses,
    actualizar_fechas_modulo,
    calcular_fechas_automaticas,
    obtener_config_modulo,
)

app = Flask(__name__)

# Para almacenar el estado de ejecución
estado_ejecucion = {
    "en_ejecucion": False,
    "modulo": None,
    "rango": None,
    "progreso": "Esperando...",
    "error": None,
}


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/status", methods=["GET"])
def status():
    """Obtener estado actual de ejecución"""
    return jsonify(estado_ejecucion)


@app.route("/api/ejecutar", methods=["POST"])
def ejecutar():
    """
    Endpoint para ejecutar un módulo con parámetros dinámicos
    
    Espera JSON:
    {
        "rango_meses": "AGOSTO_DICIEMBRE" o "ENERO_JULIO",
        "modulo": "emitidos" o "recibidos"
    }
    """
    global estado_ejecucion

    # Validar que no hay ejecución en progreso
    if estado_ejecucion["en_ejecucion"]:
        return jsonify({"error": "Ya hay una ejecución en progreso"}), 409

    try:
        data = request.json
        rango_meses = data.get("rango_meses")
        modulo = data.get("modulo")

        # Validar parámetros
        if not rango_meses or not modulo:
            return jsonify({"error": "Faltan parámetros: rango_meses, modulo"}), 400

        if rango_meses not in ["AGOSTO_DICIEMBRE", "ENERO_JULIO"]:
            return jsonify({"error": "rango_meses inválido"}), 400

        if modulo not in ["emitidos", "recibidos"]:
            return jsonify({"error": "modulo inválido"}), 400

        # Actualizar estado
        estado_ejecucion["en_ejecucion"] = True
        estado_ejecucion["modulo"] = modulo
        estado_ejecucion["rango"] = rango_meses
        estado_ejecucion["progreso"] = f"Iniciando {modulo}..."
        estado_ejecucion["error"] = None

        # Ejecutar en un thread separado para no bloquear el servidor
        thread = threading.Thread(
            target=_ejecutar_modulo, args=(rango_meses, modulo)
        )
        thread.daemon = True
        thread.start()

        return jsonify(
            {
                "estado": "iniciado",
                "modulo": modulo,
                "rango": rango_meses,
                "mensaje": f"Iniciando descarga para {modulo} ({rango_meses})",
            }
        )

    except Exception as e:
        estado_ejecucion["en_ejecucion"] = False
        estado_ejecucion["error"] = str(e)
        return jsonify({"error": str(e)}), 500


def _ejecutar_modulo(rango_meses, modulo):
    """
    Ejecuta el módulo especificado con configuración dinámica
    
    Args:
        rango_meses: "AGOSTO_DICIEMBRE" o "ENERO_JULIO"
        modulo: "emitidos" o "recibidos"
    """
    global estado_ejecucion

    try:
        # 1. Actualizar rango de meses globalmente
        actualizar_rango_meses(rango_meses)
        print(f"[CONFIG] Rango de meses actualizado a: {rango_meses}")

        # 2. Calcular fechas automáticamente según el rango
        fechas = calcular_fechas_automaticas(rango_meses, año=2021)
        print(f"[CONFIG] Fechas calculadas: {fechas}")

        # 3. Actualizar fechas para el módulo
        actualizar_fechas_modulo(
            modulo, fechas["fecha_inicial"], fechas["fecha_final"]
        )
        print(
            f"[CONFIG] Fechas del módulo '{modulo}' actualizadas:"
        )
        print(f"         Inicio: {fechas['fecha_inicial']}")
        print(f"         Final:  {fechas['fecha_final']}")

        # 4. Actualizar estado
        estado_ejecucion["progreso"] = f"Ejecutando {modulo}..."
        print(f"[EXEC] Iniciando main.py de {modulo}")

        # 5. Ejecutar main.py del módulo
        ruta_main = os.path.join(
            os.path.dirname(__file__), modulo, "main.py"
        )
        
        # Ejecutar el script Python
        env = os.environ.copy()
        env["CEN_RANGO_MESES"] = rango_meses
        env["CEN_MODULO"] = modulo

        resultado = subprocess.run(
            [sys.executable, ruta_main],
            cwd=os.path.join(os.path.dirname(__file__), modulo),
            env=env,
            capture_output=True,
            text=True,
            timeout=3600,  # Timeout de 1 hora
        )

        if resultado.returncode == 0:
            estado_ejecucion["progreso"] = f"✅ {modulo} completado exitosamente"
            print(f"[SUCCESS] {modulo} ejecutado correctamente")
        else:
            error_msg = resultado.stderr or resultado.stdout
            estado_ejecucion["progreso"] = f"❌ Error en {modulo}"
            estado_ejecucion["error"] = error_msg
            print(f"[ERROR] {error_msg}")

    except subprocess.TimeoutExpired:
        estado_ejecucion["progreso"] = "❌ Timeout - ejecución tardó demasiado"
        estado_ejecucion["error"] = "Timeout después de 1 hora"
        print("[TIMEOUT] La ejecución tardó demasiado")

    except Exception as e:
        estado_ejecucion["progreso"] = f"❌ Error: {str(e)}"
        estado_ejecucion["error"] = str(e)
        print(f"[ERROR] {str(e)}")

    finally:
        estado_ejecucion["en_ejecucion"] = False
        print("[DONE] Ejecución finalizada")


@app.route("/api/config", methods=["GET"])
def obtener_config():
    """Obtener configuración actual"""
    try:
        return jsonify(
            {
                "modulos": list(obtener_config_modulo("emitidos").keys()),
                "rangos": ["AGOSTO_DICIEMBRE", "ENERO_JULIO"],
            }
        )
    except Exception as e:
        return jsonify({"error": str(e)}), 500


if __name__ == "__main__":
    print("=" * 80)
    print("🚀 Servidor Flask - Automatización CEN Financiero")
    print("=" * 80)
    print("📍 Abre tu navegador en: http://localhost:5000")
    print("=" * 80)
    
    # Ejecutar en modo debug (cambiar a False en producción)
    app.run(debug=True, host="localhost", port=5000)
