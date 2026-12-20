# Revisión independiente

```bash
python qa/verify_release.py
python -m qa.stress_seeds
```

La primera comprobación no llama el código que calculó las métricas: vuelve a contar inspecciones y rechazos, reconstruye costos con el CSV por lote y coteja JSON y tablero. Comprueba también que los cortes estén separados por tres días antes de que la siguiente etapa pueda ver etiquetas.

La segunda reentrena sobre otros tres años simulados con la misma estructura. En esas tres corridas se conserva la dirección de la diferencia frente a la regla, no su magnitud exacta. Los [resultados alternativos](alternate_seeds.json) no son validación externa y no sustituyen un piloto: usan supuestos y un generador compartidos.

La interfaz también tiene sus [pruebas reales en navegador](../tests_web/README.md).

## Verificaciones de la versión entregada

- 15 pruebas de lógica, integridad relacional, reproducibilidad, ausencia de fuga de etiquetas, capacidad y costos.
- Conciliación independiente de los 7.900 lotes de prueba, los 79 días y las tres políticas publicadas. Se verificaron JSON, CSV y tablero.
- Pruebas en Chromium de 1440, 768, 390 y 320 píxeles de ancho, sin red. Incluyeron navegación, áreas vacías, controles de sensibilidad, filtros, exportación reproducible y ajuste al ancho.
- Tres corridas sintéticas alternativas para probar la dirección del resultado.
- Diagramas SVG verificados en navegador y resumen ejecutivo renderizado y revisado visualmente.

Instalá las herramientas de revisión con `python -m pip install -r requirements-review.txt`. Para regenerar el resumen ejecutivo, ejecutá `python docs/build_brief.py` con Liberation Sans en Linux o Arial en Windows. Regenerá los diagramas con `python docs/build_diagrams.py`.

## Auditar 2.0 en forma independiente

`make all` reconstruye ambas comparaciones y el tablero; ejecuta las pruebas de Python y los dos conciliadores. `qa/verify_v2.py` no importa el motor. A partir de los CSV verifica orden de los cuatro métodos, mismo cupo, costos reconstruidos por lote, series diarias, respuesta a cambios de capacidad, la cola en cada escenario, y las tres excepciones del ejemplo. También coteja el JSON que quedó dentro del HTML.

`python tests_web/check.py` verifica el tablero compilado en Chromium; usá `--browser` si preferís un binario local. Los resultados son controles de calidad de una simulación, no una aceptación de la herramienta para uso operativo.
