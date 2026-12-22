# Nexo Frío 2.0 | Priorizar inspecciones de cadena de frío

[English](README.md)

> **Caso de portafolio para VerduNexo Distribución**, una empresa ficticia. Los datos son sintéticos y las diferencias de costo son resultados simulados, sin ahorros reales asociados. Las fotografías generadas con IA ilustran el contexto. La herramienta solo prioriza inspecciones de calidad comercial.

![Muelle refrigerado ficticio; ilustración generada con IA](web/assets/cold-chain.jpg)

**Pregunta de decisión:** si se pueden inspeccionar 12 lotes al día, ¿cuáles conviene revisar primero para detectar más problemas de calidad y reducir el costo esperado, sin aumentar el cupo?

## Abrir y revisar en este orden

**[Seguí el recorrido de 90 segundos](docs/EMPEZA_AQUI.md).** Para explorar el caso no hace falta instalar software ni conectarse a Internet.

1. Desde [el archivo del tablero en GitHub](web/index.html), elegí **Download raw file** y abrí el `index.html` descargado en tu navegador. El HTML incluye todos sus recursos y funciona sin conexión. Probá Resumen, Escenarios, Cola y Modelos.
2. **[Resumen ejecutivo](docs/Nexo_Frio_Resumen_Ejecutivo.pdf)**: problema, costos, comparación y siguiente decisión en una página.
3. **[Documentación técnica IEEE en inglés](paper/nexo-frio.pdf)**: manuscrito, fuentes y figuras. Los [archivos para recompilarlo](paper/) también están incluidos. Sigue el formato de conferencia IEEE; es un trabajo de portafolio, no un artículo aceptado ni enviado.
4. **[Operación y gobierno](docs/OPERACION_Y_GOBIERNO.md)** y **[guía para entrevista](docs/GUIA_DE_ENTREVISTA.md)**: límites, piloto y cómo defender el análisis.

## Qué incorpora 2.0

[Ver cambios respecto a la versión original](CHANGELOG.md).

- **Una comparación más exigente.** Además de la regla de pico, calculamos una regla que multiplica el exceso de temperatura acumulado por el valor del lote. El [resumen ejecutivo](docs/Nexo_Frio_Resumen_Ejecutivo.pdf) contrasta su costo con el de las políticas ajustadas, con idéntica capacidad.
- **Un segundo período sintético.** Mantenemos congelados los modelos al cambiar los supuestos de tráfico, telemetría y etiqueta. Ambas comparaciones siguen siendo simuladas.
- **Los datos incompletos no frenan todo el lote de trabajo.** Un ejemplo separado lleva las excepciones a revisión manual y conserva los lotes válidos para priorizar. Consultá [operación y gobierno](docs/OPERACION_Y_GOBIERNO.md).
- **Una demo para tomar la decisión.** Abrí el tablero, elegí escenario, probá otro cupo y filtrá o exportá la cola. La documentación técnica explica supuestos, controles y límites.

## Resultados simulados de la versión 2.0

El modelo de árboles ordena los lotes por beneficio esperado. Con 12 inspecciones por día, la comparación con la regla de **exceso térmico acumulado × valor del lote** dio estos resultados en los dos períodos sintéticos.

| Período | Inspecciones por política | Rechazos priorizados por la regla | Rechazos priorizados por el modelo | Menor costo simulado con el modelo |
| --- | ---: | ---: | ---: | ---: |
| Referencia | 948 | 227 | 406 | ₡18.634.290 |
| Cambio operativo | 948 | 328 | 496 | ₡17.073.445 |

Las cifras se pueden auditar en los [resultados 2.0](outputs/v2.json) y el [CSV por lote](outputs/v2_audit.csv). El segundo período mantiene fijo el modelo y cambia los supuestos de la simulación.

## Resultado original reproducible (regla de pico)

| Política en 79 días de prueba | Inspecciones | Rechazos priorizados (de 910) | Cobertura | AP del puntaje | Costo modelado |
| --- | ---: | ---: | ---: | ---: | ---: |
| Regla de desviación máxima | 948 | 207 | 22,7 % | 0,213 | ₡149.654.680 |
| Regresión logística | 948 | 373 | 41,0 % | 0,449 | ₡121.518.755 |
| Gradient boosting de histogramas | 948 | 406 | 44,6 % | 0,476 | ₡118.977.710 |

El escenario usa **36.500 lotes y 438.000 lecturas**. En la prueba con fechas posteriores a la calibración, la última política priorizó **199 casos adicionales** frente a la regla, con el mismo cupo. La diferencia de costo modelada fue **₡30.676.970**, con intervalo por remuestreo de bloques diarios de **₡25.984.626 a ₡35.724.093**. La regresión logística por sí sola obtuvo una parte importante de la diferencia. El modelo de boosting obtuvo ₡2.541.045 de diferencia adicional frente a la regresión en este escenario (intervalo de ₡504.093 a ₡4.581.436, condicionado a la misma simulación). En un piloto convendría comparar si eso justifica mantener un modelo menos simple.

**El objetivo cambia la cola.** El mismo boosting, ordenado solo por riesgo, identificó 434 rechazos en lugar de 406, pero tuvo un costo modelado ₡4.609.020 mayor. La política por valor prioriza impacto financiero, no el máximo número de rechazos. Los controles obligatorios no se flexibilizan. El [desglose de decisiones](outputs/ablation.csv) permite revisar ambos resultados.

Se simula recuperar parte del valor de un rechazo inspeccionado y se descuentan el costo por inspección y, para modelos, el costo diario del sistema. A cupo fijo común las tarifas iguales por inspección se cancelan en la **diferencia**, no en los costos totales. El tablero permite inspeccionar esa sensibilidad. Los costos y la recuperación son supuestos demostrativos, no estimaciones operativas auditadas.

![Arquitectura con separación temporal de predicción y resultado](docs/architecture.svg)

## Por qué esta combinación técnica

- **Python:** genera datos con semilla fija y ejecuta limpieza, separación temporal, calibración, evaluación y gráficos con NumPy, pandas, scikit-learn y Matplotlib. El análisis queda versionado y comprobable, en vez de repartirse entre hojas manuales.
- **SQL sobre SQLite:** define claves, restricciones de integridad y agregaciones de las lecturas por lote. Es portable y permite revisar las consultas y abrir una base local sin servidor.
- **JavaScript, HTML y CSS:** permiten un tablero operativo autónomo y utilizable en móvil. Los valores vienen del motor, no se digitó una segunda versión de los resultados.
- **LaTeX y BibTeX:** conservan numeración y referencias en una fuente editable para el manuscrito IEEE.
- **Punto de partida simple:** una regla térmica explícita y una regresión interpretable. El boosting es una comparación justificada por interacciones, no una excusa para ocultar el criterio. No se necesita un modelo de lenguaje para puntuar lotes.

## Reproducir

Desde el directorio raíz, con Python 3.12:

```bash
python -m venv .venv
# Linux/macOS: source .venv/bin/activate
# Windows PowerShell: .venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m src.run
python -m src.v2
python web/build.py
```

## Ejecutar las pruebas

Desde la raíz y con el mismo entorno activado:

```bash
python -m unittest discover -s tests -v
python qa/verify_release.py
python qa/verify_v2.py
```

Para verificar el tablero en Chromium con la red desactivada:

```bash
python -m pip install -r requirements-review.txt
python -m playwright install chromium
python tests_web/check.py
```

La base se puede generar con `python -m src.run --database nexofrio.sqlite`; elegí un nombre nuevo. Por defecto el motor usa una base en memoria. Los CSV/JSON de `outputs/` son evidencia auditable de la corrida; `outputs/audit.csv` contiene rangos, resultados simulados y costos por lote de **prueba**, no registros externos. La simulación genera los 438.000 registros de telemetría al ejecutar, en vez de guardar datos redundantes. Las imágenes y el PDF están incluidos.

La [revisión independiente](qa/README.md) incluye conciliación desde CSV y tres semillas alternativas. Las [instrucciones del manuscrito](paper/README.md) detallan cómo generar las tablas y recompilar el PDF.

| Carpeta | Contenido |
| --- | --- |
| `src/` y `sql/` | Simulador reproducible, validación relacional, evaluación temporal y políticas. |
| `data/` y `outputs/` | Diccionario, métricas, JSON, CSV de auditoría y figuras verificables. |
| `web/` y `tests_web/` | Tablero sin servidor y sus pruebas. |
| `paper/` y `docs/` | Manuscrito en inglés, diagramas, resumen ejecutivo, operación y guía de entrevista. |

## Fuentes de contexto y formato

- [FAO y UNEP: Sustainable Food Cold Chains](https://wedocs.unep.org/items/c53a122d-d424-48a3-8cd6-9fddc3cf0dc2) para contexto; no aporta registros a esta simulación.
- [scikit-learn: Precision–Recall](https://scikit-learn.org/stable/auto_examples/model_selection/plot_precision_recall.html) para interpretación de clasificación con clases desbalanceadas.
- [IEEE: Authoring Tools and Templates](https://conferences.ieeeauthorcenter.ieee.org/write-your-paper/authoring-tools-and-templates/) para el formato de conferencia. El manuscrito amplía fuentes y referencias.
- [Créditos de fotografías y diagramas](docs/MEDIOS.md) y [límites operativos](docs/OPERACION_Y_GOBIERNO.md).
