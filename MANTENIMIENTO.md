📋 GUÍA DE MANTENIMIENTO - CONFIGURACIÓN CENTRALIZADA
====================================================

✅ Lo que cambió:

Toda la configuración compartida entre "emitidos" y "recibidos" ahora está 
CENTRALIZADA en UN SOLO ARCHIVO: `config_global.py`

Esto significa:
- Cambias UNA línea → afecta AMBOS módulos automáticamente
- No hay que mantener código duplicado
- La lógica de cada módulo sigue igual (no se rompió nada)


📌 ¿CÓMO CAMBIAR LOS MESES?
===========================

1. Abre: config_global.py (en la raíz del proyecto)
2. Busca esta línea (alrededor de línea 7):
   
   RANGO_MESES = "AGOSTO_DICIEMBRE"

3. Cámbiala a:
   
   RANGO_MESES = "ENERO_JULIO"

4. ¡LISTO! Tanto emitidos como recibidos usan los nuevos meses automáticamente.


📌 ¿CÓMO CAMBIAR FECHAS DE EJECUCIÓN?
====================================

1. Abre: config_global.py
2. Busca la sección FECHAS_DEFECTO (alrededor de línea 48)
3. Cambia las fechas según necesites:

   FECHAS_DEFECTO = {
       "emitidos": {
           "fecha_inicial": "31/08/2021",    ← Cambia aquí
           "fecha_final": "01/09/2021",       ← O aquí
       },
       "recibidos": {
           "fecha_inicial": "31/08/2021",    ← O aquí
           "fecha_final": "01/09/2021",       ← O aquí
       },
   }


📌 ¿CÓMO CAMBIAR FILTROS (EMISION/RECEPCION)?
============================================

Si en el futuro necesitas cambiar qué tipo de filtro usa cada módulo:

1. Abre: config_global.py
2. Busca: MODULOS_CONFIG (alrededor de línea 33)
3. Cambia los valores:

   MODULOS_CONFIG = {
       "emitidos": {
           "tipo_servicio": "EMISION",      ← Cambiar aquí si es necesario
           "id_box": "box-EMISION",         ← Cambiar aquí si es necesario
       },
       "recibidos": {
           "tipo_servicio": "RECEPCION",    ← Cambiar aquí si es necesario
           "id_box": "box-RECEPCION",       ← Cambiar aquí si es necesario
       },
   }


⚙️ CÓMO FUNCIONA INTERNAMENTE
=============================

Antes (con duplicación):
├── emitidos/
│   ├── core/filtros.py      (MESES_DESCARGA hardcodeado)
│   └── main.py              (fechas hardcodeadas)
└── recibidos/
    ├── core/filtros.py      (MESES_DESCARGA hardcodeado)
    └── main.py              (fechas hardcodeadas)

Ahora (centralizado):
├── config_global.py         ← FUENTE DE VERDAD ✅
├── emitidos/
│   ├── core/filtros.py      (lee de config_global)
│   └── main.py              (lee de config_global)
└── recibidos/
    ├── core/filtros.py      (lee de config_global)
    └── main.py              (lee de config_global)


✨ VENTAJAS
===========

✓ Una sola fuente de verdad
✓ Cambios en un solo lugar
✓ Sin código duplicado
✓ Ambos módulos siempre sincronizados
✓ Lógica de cada módulo NO se modificó (nada se rompió)


🔧 PRUEBA RÁPIDA
================

Para verificar que todo funciona, corre esto en terminal:

python config_global.py

Debería mostrar la configuración actual cargada correctamente.


❓ PREGUNTAS FRECUENTES
======================

P: ¿Se rompió algo del código original?
R: No. La lógica de emitidos y recibidos sigue exactamente igual.
   Solo leen configuración de un lugar centralizado.

P: ¿Puedo ejecutar emitidos y recibidos independientemente?
R: Sí. Cada uno sigue siendo independiente, pero usan la misma
   configuración (meses, fechas, tipos de filtro).

P: ¿Qué pasa si cambio RANGO_MESES?
R: Automáticamente ambos módulos usarán los nuevos meses.
   Las rutas, credenciales y lógica de cada uno se mantiene igual.

P: ¿Los paths y credenciales de cada módulo se mantienen igual?
R: Sí. Cada carpeta (emitidos/recibidos) sigue teniendo sus
   archivos de configuración específicos (settings.py, credenciales, etc).
   Config_global solo controla lo COMPARTIDO.
