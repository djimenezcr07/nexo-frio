# Cómo presentar Nexo Frío 2.0

## En 45 segundos

> Armé un caso de portafolio para una distribuidora ficticia de productos frescos. La pregunta era qué lotes conviene inspeccionar primero cuando el equipo no puede revisarlos todos. Organicé los datos de lotes y telemetría en SQL, entrené modelos en Python y separé los días de entrenamiento, validación y prueba. Comparé cuatro formas de usar el mismo cupo. La regla más exigente combina exposición térmica y valor; el modelo mantuvo una ventaja en un segundo período simulado sin volver a aprender. Si faltan datos, el caso va a revisión manual mientras siguen los demás. Son datos sintéticos: el siguiente paso sería un piloto en modo sombra.

## Tres cosas para enseñar en el tablero

1. **La decisión:** qué se ordena, con cuántas inspecciones y contra qué regla. Mostrá un día o sede concreta.
2. **La comparación justa:** mismo período y capacidad. En la simulación de 2026, 496 rechazos priorizados frente a 328, con 948 revisiones en ambos métodos. Mostrá el costo por separado; el ranking pierde ventaja algunos días.
3. **La limitación:** abrí el ejemplo de calidad para mostrar cómo se separan tres lotes con datos defectuosos. Después, explicá qué necesitarías de una empresa real para medir costo y detección.

## Preguntas que podrían hacerte

- **¿Cómo evitaste fuga?** El momento de predicción es anterior a la etiqueta y al resultado de la inspección; el corte es por fecha. El período de estrés corre con el modelo congelado. La regla reforzada se exploró por primera vez con la prueba histórica; el segundo período está separado, aunque usa supuestos del mismo simulador.
- **¿Por qué no alcanza una precisión global?** Si hay pocos lotes con problema, decir “todo está bien” puede acertar muchas veces. Interesan la calidad del ranking, cuántos casos detecta con el cupo real y sus costos.
- **¿Cómo se cuantificó el dinero?** Con una función de costo transparente: las inspecciones consumen capacidad y un caso capturado puede recuperar una fracción del valor. Es un escenario sintético con sensibilidad, no un resultado contable.
- **¿Lo usarías para liberar lotes?** No. Se propone ayuda para ordenar trabajo y monitoreo, con controles obligatorios y revisión humana.
- **¿Qué cambiarías en una empresa real?** Validaría la calidad de lecturas y de etiquetas, registraría también una muestra no priorizada, y mediría el efecto operativo antes de hacer cambios.

## Para adaptar al CV, después de revisar el proyecto

**Nexo Frío | Python, SQL y análisis predictivo.** Caso de portafolio con datos sintéticos para priorizar inspecciones de cadena de frío. Comparación temporal de modelos al mismo cupo, análisis de costos y tablero ejecutivo con sensibilidad. Separa simulación y resultados reales al explicarlo.
