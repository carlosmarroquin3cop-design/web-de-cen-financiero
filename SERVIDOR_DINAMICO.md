╔════════════════════════════════════════════════════════════════════════════════╗
║        ✅ SERVIDOR DINÁMICO COMPLETADO - GUÍA DE USO RÁPIDO                    ║
╚════════════════════════════════════════════════════════════════════════════════╝


🚀 ¿QUÉ CAMBIÓ?
════════════════════════════════════════════════════════════════════════════════

Antes: Cambiar config_global.py manualmente cada vez que quería ejecutar algo

Ahora: 
1. Ejecutas el servidor Flask
2. Abres en el navegador
3. Seleccionas Enero-Julio O Agosto-Diciembre
4. Seleccionas Emitidos O Recibidos
5. Presionas "Iniciar descarga"
6. ¡TODO FUNCIONA AUTOMÁTICAMENTE!


════════════════════════════════════════════════════════════════════════════════

📋 CÓMO EJECUTAR (PASO A PASO)
════════════════════════════════════════════════════════════════════════════════

PASO 1: Abre Terminal (PowerShell o CMD)

PASO 2: Navega a la carpeta del proyecto
  cd "C:\Users\cmarroquin\Documents\ensayo pagina web para cen financiero"

PASO 3: Instala Flask (si no lo tienes)
  pip install flask

PASO 4: Ejecuta el servidor
  python app.py

  Verás algo como:
  ┌─────────────────────────────────────────────────────────────┐
  │ 🚀 Servidor Flask - Automatización CEN Financiero           │
  │ ================================================             │
  │ 📍 Abre tu navegador en: http://localhost:5000             │
  │ ================================================             │
  └─────────────────────────────────────────────────────────────┘

PASO 5: Abre tu navegador
  👉 http://localhost:5000

  ¡Listo! Ya ves la interfaz.


════════════════════════════════════════════════════════════════════════════════

🎯 FLUJO DE USO DESDE EL NAVEGADOR
════════════════════════════════════════════════════════════════════════════════

1. Selecciona el rango de fechas:
   ○ Enero a Julio
   ○ Agosto a Diciembre

2. Selecciona el módulo:
   ○ Recibidos
   ○ Emitidos

3. Presiona "Iniciar descarga"

4. El servidor:
   ✓ Calcula automáticamente las fechas (01/01/2021 - 31/07/2021 ó 01/08/2021 - 31/12/2021)
   ✓ Actualiza la configuración dinámicamente
   ✓ Ejecuta el main.py del módulo seleccionado
   ✓ Muestra el progreso en pantalla
   ✓ Notifica cuando termina ✅ o si hay error ❌


════════════════════════════════════════════════════════════════════════════════

🔧 ¿QUÉ HACE CADA ARCHIVO?
════════════════════════════════════════════════════════════════════════════════

app.py (NUEVO)
  ├─ Servidor Flask que recibe solicitudes del navegador
  ├─ Calcula fechas automáticamente
  ├─ Actualiza config_global dinámicamente
  └─ Ejecuta main.py del módulo seleccionado

config_global.py (ACTUALIZADO)
  ├─ Nuevas funciones: calcular_fechas_automaticas()
  ├─ Nueva función: actualizar_rango_meses()
  ├─ Nueva función: actualizar_fechas_modulo()
  └─ Calcula fechas según el rango (sin hardcodear)

index.html (ACTUALIZADO)
  ├─ Nuevo JavaScript para enviar datos al servidor
  ├─ Monitorea el progreso en tiempo real
  ├─ Muestra notificaciones de estado
  └─ CSS sin cambios ✅

emitidos/ y recibidos/
  └─ Sin cambios, funcionan igual que antes ✅


════════════════════════════════════════════════════════════════════════════════

💡 EJEMPLOS DE CÁLCULO AUTOMÁTICO DE FECHAS
════════════════════════════════════════════════════════════════════════════════

Cuando el usuario selecciona "Enero a Julio":
  ENERO_JULIO → fecha_inicial: 01/01/2021, fecha_final: 31/07/2021

Cuando el usuario selecciona "Agosto a Diciembre":
  AGOSTO_DICIEMBRE → fecha_inicial: 01/08/2021, fecha_final: 31/12/2021

Las fechas se calculan AUTOMÁTICAMENTE, sin tocar config_global.py manualmente ✅


════════════════════════════════════════════════════════════════════════════════

⚡ VENTAJAS DEL NUEVO SISTEMA
════════════════════════════════════════════════════════════════════════════════

✅ DINÁMICO: Selecciona desde el navegador, sin editar código
✅ AUTOMÁTICO: Las fechas se calculan según el rango
✅ SIN CAMBIOS: Emitidos y recibidos funcionan igual
✅ FÁCIL: Todo se controla desde una interfaz web
✅ SEGURO: No necesitas tocar código Python


════════════════════════════════════════════════════════════════════════════════

🐛 SOLUCIÓN DE PROBLEMAS
════════════════════════════════════════════════════════════════════════════════

P: "No puedo conectar a http://localhost:5000"
R: Asegúrate de que:
   ✓ El servidor está ejecutándose (ves la salida en terminal)
   ✓ Flask está instalado: pip install flask
   ✓ No hay otro programa usando el puerto 5000

P: "Recibo error 'Módulo no encontrado' o similar"
R: Verifica que:
   ✓ Estás en la carpeta correcta del proyecto
   ✓ Las carpetas emitidos/ y recibidos/ existen
   ✓ El archivo app.py está en la raíz

P: "El servidor se detiene después de ejecutar"
R: Eso es normal si hay un error en main.py. Revisa:
   ✓ Los logs en la terminal para ver qué falló
   ✓ Que emitidos/main.py y recibidos/main.py estén correctos

P: "¿Cómo detengo el servidor?"
R: En la terminal donde está ejecutándose:
   Presiona: Ctrl + C


════════════════════════════════════════════════════════════════════════════════

📌 CONFIGURACIÓN AVANZADA (opcional)
════════════════════════════════════════════════════════════════════════════════

Si necesitas cambiar el puerto del servidor:
  En app.py, línea final, cambia:
    app.run(debug=True, host="localhost", port=5000)
  
  A por ejemplo:
    app.run(debug=True, host="localhost", port=8080)
  
  Luego abre: http://localhost:8080

Si necesitas ejecutar en modo producción:
  Cambia en app.py:
    debug=True → debug=False
  
  Y considera usar gunicorn:
    pip install gunicorn
    gunicorn -w 4 app:app


════════════════════════════════════════════════════════════════════════════════

✨ RESUMEN
════════════════════════════════════════════════════════════════════════════════

1. pip install flask              (si no lo tienes)
2. python app.py                  (ejecutar servidor)
3. http://localhost:5000          (abrir en navegador)
4. Seleccionar rangos y módulos   (desde el navegador)
5. Presionar "Iniciar descarga"   (sin tocar código)
6. ¡Listo!                        (todo funciona automático)

════════════════════════════════════════════════════════════════════════════════
