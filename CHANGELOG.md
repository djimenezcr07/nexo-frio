# Cambios de Nexo Frío

## 2.0

- Rediseño del tablero en cinco vistas: resumen, lotes, escenarios, calidad de datos y modelos. Se mantiene la apertura sin conexión, con fuentes, imágenes y datos incrustados.
- Criterio de comparación adicional sin entrenamiento: exceso de temperatura integrado por tiempo, multiplicado por el valor comercial del lote. Usa exactamente los mismos cupos diarios.
- Evaluación del mismo modelo congelado en un segundo período sintético. Los datos se generan con otros supuestos de tráfico, temperatura y rechazo. No corresponde a un piloto externo.
- Validación de telemetría por lote. Las lecturas equivocadas se apartan con motivo, no se imputan ni se convierten en una autorización. El ejemplo contempla 97 elegibles y 3 excepciones sobre 100.
- Auditoría independiente de dos períodos, nuevas pruebas de unidad e ingesta, documentación en inglés y guía rápida en español.
- La referencia histórica de costo contra pico de temperatura se conserva. La cifra de portada de 2.0 usa la regla reforzada: no es una caída del desempeño entre versiones ni un ahorro contable.

## 1.0

- Generador sintético, SQLite, comparación temporal de dos modelos de probabilidad y una regla de pico.
- Política de valor esperado con presupuesto fijo, validación de capacidad y costos, tablero autónomo y manuscrito técnico.
