#!/usr/bin/env python3
"""A/B test statistics from aggregated daily experiment data (stdlib only).

Reads data/experiment_daily.csv (grain: date x group x device x user_type, with
sufficient statistics: users, converters, revenue and revenue_sq_sum per cell).
Computes: two-proportion z-test + 95% CI for conversion, revenue-per-user test,
segment tests, SRM check, guardrail comparisons. Writes output/results.json.
"""
import csv, json, math
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent
rows = list(csv.DictReader(open(ROOT / 'data' / 'experiment_daily.csv', encoding='utf-8')))
for r in rows:
    for k in ['users', 'converters', 'orders', 'revenue_inr', 'revenue_sq_sum', 'sessions', 'load_time_sum', 'refunds']:
        r[k] = float(r[k]) if '.' in str(r[k]) else int(r[k])

def agg(sel):
    out = defaultdict(float)
    for r in rows:
        if sel(r):
            for k in ['users', 'converters', 'orders', 'revenue_inr', 'revenue_sq_sum', 'sessions', 'load_time_sum', 'refunds']:
                out[k] += r[k]
    return dict(out)

def ztest_prop(c1, n1, c2, n2):
    p1, p2 = c1 / n1, c2 / n2
    pooled = (c1 + c2) / (n1 + n2)
    se_pooled = math.sqrt(pooled * (1 - pooled) * (1 / n1 + 1 / n2))
    z = (p2 - p1) / se_pooled if se_pooled else 0.0
    p_value = math.erfc(abs(z) / math.sqrt(2))
    se_ci = math.sqrt(p1 * (1 - p1) / n1 + p2 * (1 - p2) / n2)
    diff = p2 - p1
    return {'control_rate': round(p1, 5), 'variant_rate': round(p2, 5),
            'diff_pp': round(100 * diff, 3), 'relative_lift_pct': round(100 * diff / p1, 2) if p1 else 0,
            'z': round(z, 3), 'p_value': p_value,
            'ci95_diff_pp': [round(100 * (diff - 1.96 * se_ci), 3), round(100 * (diff + 1.96 * se_ci), 3)]}

def mean_test(sumsq1, sum1, n1, sumsq2, sum2, n2):
    m1, m2 = sum1 / n1, sum2 / n2
    v1 = (sumsq1 - n1 * m1 * m1) / (n1 - 1); v2 = (sumsq2 - n2 * m2 * m2) / (n2 - 1)
    se = math.sqrt(v1 / n1 + v2 / n2)
    z = (m2 - m1) / se if se else 0.0
    return {'control_mean': round(m1, 2), 'variant_mean': round(m2, 2),
            'diff': round(m2 - m1, 2), 'relative_lift_pct': round(100 * (m2 - m1) / m1, 2) if m1 else 0,
            'z': round(z, 3), 'p_value': math.erfc(abs(z) / math.sqrt(2))}

ctrl = agg(lambda r: r['experiment_group'] == 'control')
var = agg(lambda r: r['experiment_group'] == 'variant')

# SRM (sample ratio mismatch): expect 50/50 chi-square, df=1
total = ctrl['users'] + var['users']; exp = total / 2
chi2 = (ctrl['users'] - exp) ** 2 / exp + (var['users'] - exp) ** 2 / exp
srm = {'control_users': int(ctrl['users']), 'variant_users': int(var['users']),
       'chi2': round(chi2, 4), 'p_value': math.erfc(math.sqrt(chi2 / 2))}

conversion = ztest_prop(ctrl['converters'], ctrl['users'], var['converters'], var['users'])
revenue = mean_test(ctrl['revenue_sq_sum'], ctrl['revenue_inr'], ctrl['users'], var['revenue_sq_sum'], var['revenue_inr'], var['users'])

segments = {}
for dim in ['device', 'user_type']:
    segments[dim] = {}
    vals = sorted(set(r[dim] for r in rows))
    for v in vals:
        c = agg(lambda r, v=v, dim=dim: r['experiment_group'] == 'control' and r[dim] == v)
        t = agg(lambda r, v=v, dim=dim: r['experiment_group'] == 'variant' and r[dim] == v)
        segments[dim][v] = ztest_prop(c['converters'], c['users'], t['converters'], t['users'])

guardrails = {
    'avg_load_sec': mean_test(0, ctrl['load_time_sum'], ctrl['users'], 0, var['load_time_sum'], var['users']) if False else {
        'control_mean': round(ctrl['load_time_sum'] / ctrl['users'], 3),
        'variant_mean': round(var['load_time_sum'] / var['users'], 3),
        'diff': round(var['load_time_sum'] / var['users'] - ctrl['load_time_sum'] / ctrl['users'], 3)},
    'refund_rate_pct': {
        'control': round(100 * ctrl['refunds'] / ctrl['converters'], 2) if ctrl['converters'] else 0,
        'variant': round(100 * var['refunds'] / var['converters'], 2) if var['converters'] else 0},
}

daily = []
for d in sorted(set(r['date'] for r in rows)):
    c = agg(lambda r, d=d: r['experiment_group'] == 'control' and r['date'] == d)
    t = agg(lambda r, d=d: r['experiment_group'] == 'variant' and r['date'] == d)
    daily.append({'date': d, 'control_cvr': round(100 * c['converters'] / c['users'], 2),
                  'variant_cvr': round(100 * t['converters'] / t['users'], 2)})

results = {'users_total': int(total), 'srm': srm, 'conversion': conversion,
           'revenue_per_user': revenue, 'segments': segments, 'guardrails': guardrails, 'daily': daily}
(ROOT / 'output').mkdir(exist_ok=True)
(ROOT / 'output' / 'results.json').write_text(json.dumps(results, indent=2), encoding='utf-8')
print(json.dumps({'conversion': conversion, 'revenue_per_user': revenue, 'srm': srm}, indent=2))
