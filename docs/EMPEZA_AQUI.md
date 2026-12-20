# Nexo Frío 2.0 | Empezá aquí

**La pregunta:** ¿qué lotes debería revisar primero una distribuidora ficticia si solo puede inspeccionar 12 por día? El tablero es una simulación de calidad comercial. No decide si un lote se puede liberar.

## Recorrido de 90 segundos

1. **Abrí `web/index.html` sin instalar nada.** Empezá por la diferencia entre ordenar por un pico de temperatura, ordenar por el exceso de temperatura acumulado y el valor, y usar un modelo que combina varias señales.
2. **Cambiá de escenario.** Compará el período original con la prueba sintética posterior. Las cuatro políticas tienen el mismo cupo. El modelo queda congelado; la operación simulada cambia. Una cifra a favor del modelo no equivale a un ahorro real.
3. **Entrá a la cola.** Buscá un lote o filtrá por sede. Elegí un lote para ver qué cambió en la recomendación; separar prioridad, riesgo y monto evita tratar el puntaje como una orden. La cola es histórica y simulada.
4. **Buscá Calidad de datos.** Un lote con lecturas incompletas, duplicadas o fuera del corte requiere revisión manual. Eso no suspende por sí solo el cálculo para los lotes con datos válidos. Este ejemplo se evalúa por separado del comparativo de costos.
5. **Si vas a explicarlo en entrevista**, empezá con la decisión de las 12 inspecciones y usá el [resumen ejecutivo](Nexo_Frio_Resumen_Ejecutivo.pdf). Dejá las fórmulas y los límites para las preguntas; el [manuscrito en inglés](../paper/nexo-frio.pdf) contiene el detalle.

## Cómo está hecho y por qué

| Capa | Elección | Qué resuelve |
| --- | --- | --- |
| Datos | SQLite y SQL | Claves, ventanas de observación, vista de predictores sin acceso a resultados futuros. Se puede inspeccionar sin servidor. |
| Modelo y evaluación | Python y scikit-learn | Simulación reproducible, ajuste y calibración separados por fecha, comparación con y sin entrenamiento. |
| Vista | HTML semántico, CSS y JavaScript nativo | Una descarga; funciona sin conexión ni cuenta. La lógica interactiva no necesita un framework ni volver a ajustar el modelo. |
| Documentación | Markdown, diagramas SVG y LaTeX/IEEEtran | Entrada rápida en español y metodología detallada en inglés con figuras y tablas reproducibles. |

La interfaz muestra datos producidos por el motor. Las fotografías generadas con IA ilustran la empresa ficticia. No se usaron fotografías como evidencia, ni datos de proveedores reales, y el artículo no fue publicado por IEEE.
