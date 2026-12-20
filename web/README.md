# Nexo Frío · explorador sin conexión

Abrí **index.html** en un navegador con JavaScript. No necesitás servidor, cuenta ni conexión. La página contiene los datos de prueba y dos imágenes ilustrativas generadas con IA. Si un visor de archivos no ejecuta JavaScript, descargá el HTML y abrilo en el navegador.

## Recorrido para una entrevista

1. **Resumen**. El modelo ordena por beneficio esperado. Se compara con la regla que multiplica exposición térmica acumulada por valor. Usá el selector superior para contrastar el período base y la prueba de estrés. El selector de referencia dentro de la tarjeta cambia solo esa comparación, no el titular. En el gráfico, usá las flechas o Inicio y Fin. Los centros y el contraste con el orden solo por riesgo corresponden al período base.
2. **Lotes**. Abrí «Ver lotes prioritarios» para ver los doce seleccionados o limpiá los filtros para explorar los cien lotes del último día. Abrí un código para entender su posición. El CSV incluye todas las páginas filtradas sin reasignar cupos. `risk` es una probabilidad; `value_crc` y `benefit_crc` son colones. El beneficio esperado es riesgo × valor × recuperación menos el costo unitario, antes del costo fijo diario.
3. **Escenarios**. Compará 12 y 13 cupos. El motor precalcula para cada cupo el valor de los rechazos detectados por ambos métodos. El tablero calcula el costo total como pérdida sin revisar menos valor detectado × recuperación, más las revisiones y el gasto fijo que corresponda. Variar el precio de una revisión cambia ambos costos por igual y no altera su diferencia. Los supuestos solo afectan esta vista.
4. **Calidad**. La prueba del 24 de marzo de 2026 es independiente de ambos períodos. Exportá los lotes sin puntaje y el motivo de cada excepción. Estos registros no se mezclan con la cola ni con las métricas del modelo.
5. **Modelos**. Compará cuatro métodos con el mismo cupo. La tabla y su CSV usan el período seleccionado. La curva del período base muestra la precisión frente a la detección al ordenar por riesgo, no por beneficio. Para dibujarla se usa una muestra de puntos; las métricas se calculan con todas las observaciones.

Las tres descargas usan UTF-8 con BOM, separador de coma y punto decimal. Incluyen escenario y fecha o intervalo. El cambio de período limpia los filtros de lotes. La impresión captura la vista actual, no todas las páginas filtradas.

Todo es sintético. El modelo intenta anticipar rechazos comerciales. No autoriza la liberación de lotes, no reemplaza inspecciones obligatorias y no mide la inocuidad.

## Reconstrucción y verificación

Desde la raíz del repositorio, una vez generado el archivo de resultados del motor:

    python web/build.py

El exportador usa la biblioteca estándar. Combina template.html, styles.css, app.js, las imágenes y las fuentes DM Sans de assets (licencia OFL incluida), y los archivos dashboard.json, v2.json y results.json de outputs. Editá esos originales, no el archivo generado. La exportación no vuelve a entrenar los modelos.

Pruebas opcionales en Chromium con Playwright para Python:

    python -m pip install playwright
    python -m playwright install chromium
    python tests_web/check.py --screenshots

Con Chromium ya instalado, podés indicar su ruta mediante la opción --browser. Las pruebas abren el HTML local sin conexión, contrastan el conjunto incrustado con JSON y prueban controles, descarga CSV, restauración, navegación y desbordes en cuatro anchos. Las capturas se generan en tests_web/previews.
