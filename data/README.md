# Data contract · VerduNexo Distribución

The generator in [src/simulate.py](../src/simulate.py) is the dataset source. It creates no person, customer, carrier or real shipment records. All identifiers, target temperatures, prices, routes and rejection labels are fictitious. Temperatures are simulation inputs, **not** handling instructions. No food-safety or regulatory conclusions follow from these scores.

## Rebuild and query

With the dependencies installed, run `python -m src.run --database nexofrio.sqlite` from the repository root. Pick a fresh path; the command refuses to overwrite a database. The default run uses SQLite in memory. The schema lives in [sql/schema.sql](../sql/schema.sql) and the pre-decision view in [sql/features.sql](../sql/features.sql). Example read-only audit:

```sql
SELECT p.hub, COUNT(*) AS lots, SUM(o.rejected) AS rejected,
       ROUND(AVG(p.delay_min), 1) AS mean_delay_min
FROM predictors AS p JOIN outcomes AS o USING(lot)
WHERE p.day BETWEEN '2025-10-14' AND '2025-12-31'
GROUP BY p.hub ORDER BY p.hub;
```

## Simulation clock and keys

One batch of 100 arrivals is available every day at 08:00 Costa Rica time. All members of a batch can compete for the same 12 pooled slots. Observations and label timestamps are defined relative to that fixed decision time. The data cover all 365 arrival days in 2025, plus three days to observe the last labels. The 36,500 lots each join 12 sensor observations and exactly one outcome. No missing sensor rows, unknown labels, repeated IDs or post-decision observations are accepted.

| Relation | Name | Type, meaning and use |
|---|---|---|
| lots | lot | Integer synthetic primary key. Tie-break only, never fitted. |
| lots | day | Local decision date, ISO YYYY-MM-DD. Splitting and grouping only. |
| lots | hub | Heredia, Alajuela or Cartago. Categorical predictor. |
| lots | commodity | berries, greens or stonefruit. Categorical predictor. |
| lots | target_c | Simulated commodity set point (°C). Used to derive deviations. |
| lots | travel_min | Integer total elapsed travel minutes, inclusive of delay. Predictor. |
| lots | delay_min | Integer minutes of lateness known at arrival, ≥0. Predictor. |
| lots | damaged | Visible packaging flag at intake, 0/1. Predictor. |
| lots | value_crc | Lot financial exposure in Costa Rican colones. Used for prioritization and cost, not prediction. |
| telemetry | lot, offset_min | Composite key. Lot foreign key and minutes from decision, −60, −55, …, −5. |
| telemetry | temp_c | Temperature reading in °C to two decimal places. |
| outcomes | lot | Primary key and foreign key to lots. |
| outcomes | label_day | Date at which the simulated downstream outcome is available, 72 hours after decision. |
| outcomes | rejected | 1 for a later commercial rejection, 0 otherwise. Observed for all, irrespective of selection. |

The simulation combines shared day shocks, varying arrival delays, package condition, transient measurement pulses and a gradual late-year shift. The Bernoulli outcome depends on several predictors, interactions and latent day effects. The noise and drift are chosen for the demonstration. They are not inferred from a company. The exact coefficients are in `generate()`; neither the latent shocks nor the true probabilities are model inputs.

### Additional predictors from SQL

All six variables below are supplied to both learned classifiers in addition to hub, commodity, travel time, delay and packaging condition. The peak rule uses only the first. Let *d* denote a reading minus the lot-specific set point.

| Name | Calculation |
|---|---|
| peak | Maximum *d*, °C. Signed; can be negative. |
| avg_delta | Average *d*, °C. |
| span | Maximum minus minimum temperature, °C. |
| elevated | Count of readings where *d* > 1.5 °C, from 0 to 12. |
| trend | Mean of five observations from −25 to −5 minus mean of seven from −60 to −30, °C. |
| burden | Sum of the positive parts of *d* times five minutes, °C·min. |

### Temporal isolation

| Window (inclusive, 2025 arrivals) | Lots | Purpose |
|---|---:|---|
| Jan 1 to Aug 8 | 22,000 | Fit transformation and classifiers. |
| Aug 9 to 11 | 300 | Embargo. All earlier labels mature before calibration. |
| Aug 12 to Oct 10 | 6,000 | Fit sigmoid mappings from decision scores to probabilities. |
| Oct 11 to 13 | 300 | Embargo. No calibration label crosses the holdout boundary. |
| Oct 14 to Dec 31 | 7,900 | Frozen evaluation. No tuning or threshold fitting. |

The split excludes 600 embargo lots from modeling and evaluation, not from the full simulated dataset. Preprocessing uses training means and standard deviations, plus one-hot encoding that omits the first category. The label table is joined only after feature aggregation. The scoring test removes all holdout outcomes, their dates and the exposure from its inputs and checks that scores do not change.

## Output dictionary

All paths below are under [outputs](../outputs/). Monetary amounts are CRC; rates and probabilities use 0–1. Costs are modeled residual exposure plus review fees and applicable analytics overhead, not realized cash flows.

| File | Grain and interpretation |
|---|---|
| results.json | Simulation, partition summaries, strategy metrics, operating assumptions, sensitivity, shift, ablation, calibration and limitations. |
| dashboard.json | Dashboard subset plus daily series, 151 sampled PR points and the final-day top 30. The figure and AP use all thresholds. |
| audit.csv | One row per holdout lot. Each *_rank is a daily rank from 1. The rule score is peak deviation in °C; ML scores are calibrated probabilities. caught and rule_caught mark a selected rejection under boosting and rule. cost_crc and rule_cost_crc include allocated costs; savings_crc is rule minus boosting. Lot overhead can be fractional. |
| models.csv | One row per strategy. ap = average precision; auc = ROC area; brier = mean squared probability error (not applicable to the rule). recall = caught / all rejections, precision = caught / all inspected. These last two reflect the economic queue, not a probability threshold. |
| daily.csv, slices.csv | Holdout lot counts, catches, costs and differences by date or hub. Each day the analytics overhead is allocated equally to hubs, then uniformly to their lots. |
| queue.csv | Highest 30 expected benefits on the last test day, no outcomes. risk = estimated probability. benefit_crc = expected recovered value minus one inspection fee, before fixed overhead. selected marks ranks 1–12. The lot code adds VN- and zero padding. |
| capacity.csv | Paired comparison at each equal daily quota k from 1 to 30. Descriptive, not a search for fitted capacity. |
| sensitivity.csv | Recovery and inspection cost scenarios under identical staffing. The common fee cancels in paired savings, not in absolute cost. |
| shift.csv | Window means and test-minus-train difference divided by training population standard deviation. Rejection and value rows are diagnostics, not predictors. |
| calibration.csv | Ten equal-count probability bins per learned model. Compare predicted mean with observed rejection rate. |
| ablation.csv | Same scores, same quota and overhead. Rank by probability alone (risk) or by expected net recovery (value). |

**Accounting identity.** For lot exposure V, outcome y, selection z, recovery fraction r and fee c, modeled cost is yV(1 − rz) + cz before overhead. Add ₡12,000 per day to each learned policy, none to the rule. Base r = 0.65 and c = ₡4,000. Exactly 12 slots are filled each day even if a marginal benefit were negative. Equal effort, constant effects and a shared quota make sorting by estimated probability × V × r − c optimal for this stated objective only. Equal scores use ascending lot ID. A future pilot should estimate whether inspection actually changes losses and account for site constraints and selectively observed outcomes.

**Uncertainty.** Bootstrap intervals resample paired daily cost differences with replacement in circular blocks of seven consecutive days. Each replicate draws 12 blocks and truncates to 79 days. The 2.5th and 97.5th percentiles of 2,000 totals are rounded to whole colones. The generator and bootstrap use separate seeds, 731 and 732. Intervals condition on this simulated year, model fit and cost assumptions; they do not include training uncertainty or real-world transfer risk.

## Contrato adicional de la versión 2.0

Todos los campos siguen siendo ficticios. No se requieren datos de empresas ni se adjuntan las mediciones externas citadas en el manuscrito.

| Archivo | Grano | Para qué sirve |
| --- | --- | --- |
| `outputs/v2.json` | Un resumen con dos escenarios de prueba y un ejemplo de calidad separado | Fuente para el tablero autónomo. Incluye supuestos en CRC, resultados, sensibilidad al cupo, cola del último día y excepciones. |
| `outputs/v2_audit.csv` | Un lote por período de evaluación | Auditar costos y rankings de cuatro políticas. Contiene el rechazo simulado; no es una cola para decidir. |
| `outputs/v2_manifest.csv` | Un lote | Manifiesto de demostración de la ingesta del 24 de marzo. |
| `outputs/v2_telemetry.csv` | Una observación | Lecturas de esa demostración, con defectos controlados para probar el enrutamiento. |
| `outputs/v2_eligible.csv` | Un lote con entradas válidas | Predictores, probabilidad y rango histórico calculados; la validez de los campos no equivale a la aptitud comercial o sanitaria. |
| `outputs/v2_manual.csv` | Una excepción por lote | Motivo principal determinista después de validar las lecturas; lista separada para atención humana. |

El nivel predicho es una estimación calibrada sobre un conjunto de desarrollo, no un certificado. La salida compara cuatro maneras de usar el mismo cupo: pico térmico, exposición acumulada por valor, riesgo de regresión por valor y riesgo de árboles por valor. Los resultados del caso de calidad de datos no se incluyen en el denominador de las pruebas de costo.

Para reproducir solo el filtro de ingesta en un directorio nuevo:

```bash
python -m src.intake --lots outputs/v2_manifest.csv --telemetry outputs/v2_telemetry.csv --out mi_prueba_de_ingesta
```

Comprobación esperada: 97 lotes en `predictors.csv` y 3 en `manual.csv`. El comando valida y agrega; para reconstruir también las puntuaciones y el tablero se usa `python -m src.v2` y luego `python web/build.py`.
