# Nexo Frío 2.0

[Español](README.es.md) · [90-second walkthrough](docs/EMPEZA_AQUI.md) · [Offline dashboard](web/index.html) · [Research paper](paper/nexo-frio.pdf)

**Which 12 lots should a cold-chain team inspect each day?** This simulation compares ways to prioritize commercial quality inspections at VerduNexo, a fictional distributor. All records and cost differences are simulated. The results describe a portfolio exercise, with no measured business savings or food safety decisions.

![Illustration of a fictional refrigerated loading dock, generated with AI](web/assets/cold-chain.jpg)

## Same inspection budget, different decisions

Each scenario covers 7,900 lots across 79 days. Both policies inspect 948 lots. The baseline multiplies accumulated thermal exposure by lot value. The boosted tree policy ranks lots by expected benefit.

| Synthetic scenario | Rejected lots identified by baseline | Identified by model | Extra detections | Simulated cost difference |
|---|---:|---:|---:|---:|
| Reference | 227 | 406 | 179 | ₡18,634,290 |
| Operational shift | 328 | 496 | 168 | ₡17,073,445 |

In the second scenario, traffic, telemetry and label assumptions change while the fitted models stay fixed. The comparison tests sensitivity to those assumptions. Real deployment would require local costs and independent validation. [Model results](outputs/v2.json) · [Lot-level audit](outputs/v2_audit.csv)

## Explore the decision

Download the raw [single-file dashboard](web/index.html), open it locally, then switch scenarios and change the daily capacity. Inspect the queue and export the selected lots. The dashboard works offline. The [intake example](src/intake.py) separates invalid records for manual review.

![Prediction and outcome timeline](docs/architecture.svg)

Python generates seeded data and evaluates policies on later dates. SQLite aggregates telemetry, scikit-learn fits and calibrates the models, and JavaScript presents the results. The [paper](paper/README.md) includes the analysis in English.

## Reproduce with Python 3.12

Create and activate a virtual environment in the project root. Run the two QA scripts alone to check the existing release, or rebuild before testing.

```sh
python -m pip install -r requirements.txt
python -m src.run
python -m src.v2
python web/build.py
python -m unittest discover -s tests -v
python qa/verify_release.py
python qa/verify_v2.py
```

[Independent review](qa/README.md) · [Operating assumptions](docs/OPERACION_Y_GOBIERNO.md) · [Illustration credits](docs/MEDIOS.md) · [Technical guide in Spanish](README.es.md)
