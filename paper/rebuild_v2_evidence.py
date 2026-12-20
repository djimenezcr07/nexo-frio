"""Generate an IEEEtran table from verified version 2 scenario results."""
from pathlib import Path
import json
import csv
from statistics import mean

ROOT = Path(__file__).resolve().parents[1]
data = json.loads((ROOT / 'outputs/v2.json').read_text(encoding='utf-8'))
by_id = {s['id']: s for s in data['scenarios']}
assert set(by_id) == {'reference', 'shift'}


def cells(scene, policy_id):
    row = next(row for row in scene['policies'] if row['id'] == policy_id)
    assert row.get('inspections', scene['inspections']) == scene['inspections']
    return f"{row['caught']:,} & {row['cost_crc'] / 1e6:.2f}"


def diff(scene):
    d = scene['savings_vs_challenger_crc']
    sign = 'below' if d >= 0 else 'above'
    return f"CRC {abs(d) / 1e6:.2f} million {sign}"


reference, shift = by_id['reference'], by_id['shift']
header = r'''\begin{table}[!t]
\caption{Two Synthetic Periods, Equal Daily Capacity}
\label{tab:v2}
\centering
\begin{tabular*}{\columnwidth}{@{\extracolsep{\fill}}lrrrr@{}}
\toprule
& \multicolumn{2}{c}{Reference period} & \multicolumn{2}{c}{Shifted period} \\
\cmidrule(lr){2-3}\cmidrule(l){4-5}
Policy & Hits & Cost & Hits & Cost \\
\midrule
'''
body = ''
for k, lbl in [
    ('peak', 'Peak deviation'), ('thermal_value', 'Exposure and value'),
    ('logistic', 'Logistic by value'), ('boost', 'Boosted by value'),
]:
    body += f"{lbl} & {cells(reference, k)} & {cells(shift, k)}" + r" \\" + "\n"
tail = (
    r'''\bottomrule
\end{tabular*}
\par\smallskip
\begin{minipage}{\columnwidth}\footnotesize
'''
    + f"Hits are eventual rejections selected for inspection. Each policy uses "
    f"{reference['inspections']:,} reviews in the reference period and "
    f"{shift['inspections']:,} in the shifted period. "
    f"There are {reference['rejections']:,} and {shift['rejections']:,} total rejections, respectively. "
    "Costs in millions of CRC are simulated.\n"
    + r'''\end{minipage}
\end{table}
'''
)
claim = (
    f"Boosted value ranking costs {diff(reference)} the stronger hand rule "
    f"in the reference period and {diff(shift)} it in the shifted period. "
    "This comparison uses the same accounting assumptions. Since both environments "
    "are generated and may share modeling choices, neither result estimates out-of-sample "
    "performance on a real cold chain. "
)
by_period = {key: [] for key in by_id}
pred = {key: [] for key in by_id}
with (ROOT / 'outputs/v2_audit.csv').open(encoding='utf-8', newline='') as f:
    for row in csv.DictReader(f):
        by_period[row['scenario']].append(int(row['rejected']))
        pred[row['scenario']].append(float(row['boost_score']))
ra, sa = (100*mean(by_period[k]) for k in ('reference', 'shift'))
rp, sp = (100*mean(pred[k]) for k in ('reference', 'shift'))
claim += (
    f"Mean predicted risk is {rp:.2f}\\% versus {ra:.2f}\\% observed in the reference period, "
    f"and {sp:.2f}\\% versus {sa:.2f}\\% in the shifted period. "
    "Useful prioritization does not guarantee accurate absolute probabilities. "
)
q = data['quality']
claim += (
    f"In the separate intake demonstration, {q['eligible_lots']:,} of {q['total_lots']:,} "
    f"lots remain eligible and {q['manual_review_lots']:,} are routed for manual review.\n"
)
(ROOT / 'paper' / 'v2-results.tex').write_text(header + body + tail + '\n' + claim, encoding='utf-8')
