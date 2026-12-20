# Operación y límites del caso

**Escenario ficticio:** VerduNexo Distribución recibe lotes de productos frescos y tiene un equipo de control de calidad con un número limitado de inspecciones por día. La tarea del modelo es recomendar orden de revisión, no diagnosticar inocuidad ni autorizar una entrega.

## Decisión modelada

1. **Antes de recibir:** se consolida la información disponible sobre el lote, la ruta y sus lecturas de frío. Las mediciones posteriores no alimentan el ranking.
2. **Al recibir:** el sistema calcula una probabilidad estimada de rechazo de calidad. El ranking pondera riesgo y la pérdida que podría evitar una inspección a tiempo, dada la capacidad y los costos supuestos.
3. **Durante la revisión:** control de calidad prioriza incidentes obligatorios, confirma el orden o lo cambia y registra la causa. Un caso de bajo riesgo puede requerir inspección por norma o criterio profesional.
4. **Después del turno:** se reconcilian las acciones con resultados de inspección y costos. Se vigila si dejaron de llegar lecturas, cambió la tasa de rechazo o cambió la distribución de casos por sede. Las etiquetas tardías se incorporan por fecha de disponibilidad, no por fecha de creación del lote.

![Secuencia de decisión y revisión humana](decision.svg)

## Indicadores que puede usar un jefe de operaciones

| Indicador | Qué pregunta responde | Qué no demuestra |
| --- | --- | --- |
| Rechazos capturados al mismo cupo | ¿Cuántos casos con problemas prioriza la cola? | Que el rechazo se habría evitado en el mundo real. |
| Precisión de la inspección | ¿Qué proporción de los lotes priorizados tenía problemas? | Que los no priorizados sean seguros o aptos. |
| Costo estimado frente a la regla | ¿Cómo cambian los costos de este escenario al reasignar capacidad? | Un ahorro contable o una mejora causal observada. |
| Sensibilidad a costo y recuperación | ¿Cambia la decisión si inspeccionar cuesta más o rescatar valor es más difícil? | Que los supuestos de recuperación representen esta empresa hipotética en la realidad. |
| Diferencias por sede | ¿Dónde le cuesta más al modelo priorizar? | Equivalencia de desempeño con muestras pequeñas o fuera del período medido. |

## Piloto recomendado (no ejecutado)

- **Modo sombra:** guardar recomendaciones sin intervenir. Conciliar las alertas con resultados reales y registrar todas las inspecciones obligatorias; conservar una muestra aleatoria de lotes no priorizados para estimar falsos negativos y mitigar sesgo de selección.
- **Diseño evaluable:** comparar ventanas y días de operación similares con la capacidad de inspección fija; separar cuarentenas obligatorias de la capacidad electiva. Acordar con Calidad umbrales, excepciones y condiciones de pausa antes de un ensayo operativo.
- **Criterio de éxito:** menor costo por día sin aumentar rechazos no detectados de alto impacto ni demoras inaceptables en ninguna sede. Medir carga, tiempos de revisión, rechazos tardíos y costo real. Evitar convertir una señal media de desempeño en un compromiso de ahorro.
- **Criterio de pausa:** lecturas ausentes o desfasadas, caída de cobertura, cambio importante de mix o un fallo en la reconciliación. Usar el proceso vigente y la regla de respaldo. La capacidad, los costos y la fracción recuperable se revisan con responsables de operación.
- **Datos:** registrar quién cambió una decisión, qué versión de modelo la produjo, el corte de datos y cuándo llegó el resultado. Para producción hacen falta controles de acceso, conservación limitada, eliminación de identificadores personales y revisión de cambios.

## Qué se entregó y qué falta

Se entregan un simulador, consultas y validaciones, evaluación temporal, gráficos y tablero de un caso sintético. No hay integración de sensores reales, base con datos personales, servicio en nube, experimento en producción, certificación sanitaria ni estimación externa de ROI. La capacidad de generalizar a otra distribución se tiene que medir.

## Procesamiento de datos en 2.0

![Dos salidas para cada lote: revisión manual o cola priorizada](decision-v2.svg)

En el flujo demostrativo nuevo, la validación ocurre por lote. Si una lectura falta, se repite o cae fuera de la ventana, ese lote no recibe puntaje: va a la lista de revisión manual con motivo trazable. El resto sigue al cálculo. No se imputan datos ni se baja la prioridad cuando no hay evidencia. La revisión manual del ejemplo no se agrega al conteo de 948 inspecciones de los experimentos: son demostraciones separadas.

En producción haría falta acordar quién recibe las excepciones, tiempos de respuesta, cupo independiente para revisarlas y qué proporción de datos defectuosos obliga a volver por completo al proceso habitual. Cualquier revisión obligatoria sigue el proceso vigente, sin depender del tablero.
