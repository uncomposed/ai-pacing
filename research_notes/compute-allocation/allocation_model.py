"""Compute allocation disclosure (VCAD): replicated arithmetic and pacing-side extensions.

Dean and Larsen, "Pacing AI via Compute Reallocation" (pacing-ai.com, 2026-11-17),
propose Verified Compute Allocation Disclosures: a lab reports how its compute is split
between capabilities and non-capabilities uses, a third-party auditor verifies it, and a
cap on the capabilities share paces AI progress. This file does four things:

1. Replication of published arithmetic (section 1 of the README). It recomputes the
   report's aggregate error estimates (sum, p=2 norm, top-2, top-1) from its per-attack
   figures, its chip-aggregation example (596M H100e-hours, 64/2/19/4/4/7 per cent), and
   the attack 5a formulas. This shows the report's numbers follow from its own inputs.
   It does not test those inputs, which are the authors' judgments.
2. Enforceable cap (section 2). The audit error is in percentage points of total
   compute, so its size relative to the cap grows as the cap tightens. A cap needs an
   audit error well below it. A share cap also grows with total compute.
3. Residual bound from routed inference (section 3). Capabilities compute is bounded
   above by: total, minus serving inferred from router token counts, minus other
   verified uses. Turning tokens into GPU-hours needs the serving efficiency, which the
   lab controls; this is the report's hidden-efficiency attack. The bound is only as
   tight as that efficiency is pinned down.
4. Two routers (section 4). Internal inference sent through a second, auditor-held
   router is covered by a hash check of which model served it. Training and experiment
   jobs are not. The routable share of capabilities compute grows as AI R&D becomes
   mostly agent inference.

The inputs in sections 2 to 4 (CAP, RESIDUAL, ROUTERS) are illustrative assumptions,
anchored to the report's example disclosure where one exists. The outputs are arithmetic
on those inputs, checked against closed forms in test_allocation_model.py. Nothing is
empirically validated, and the report's own figures are expert estimates, not measurements.

    python3 research_notes/compute-allocation/allocation_model.py           # print the tables
    python3 research_notes/compute-allocation/allocation_model.py --write   # rewrite results/scenarios.json
    python3 research_notes/compute-allocation/allocation_model.py --check   # compare with the committed results

Standard library only.
"""
from __future__ import annotations

import argparse
import json
import math
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
RESULTS = HERE / 'results' / 'scenarios.json'

# --------------------------------------------------------------------------
# 1. Replication of the report's arithmetic
# --------------------------------------------------------------------------

ATTACKS = ['1 hidden compute', '2 fake idle compute', '3 hidden efficiency',
           '4 launder internal inference', '5a external AI R&D via third parties',
           '5b external data generation via third parties',
           '6 train on normal external inference', '7 exploit the capabilities classification']

# Per-attack capabilities-equivalent error, percentage points of total compute, against a
# 20% capabilities cap (Supplement A tables and Supplement B tables). The report writes
# "<0.1%" for several robust-auditing cells; they are entered here as 0.1, an upper bound.
PUBLISHED_ERRORS = {
    ('baseline', 'scenario 1'): [1, 3, 2, 0.2, 5, 2, 0.2, 2],
    ('baseline', 'scenario 2'): [10, 8, 18, 2, 45, 6, 5, 20],
    ('robust', 'scenario 1'): [1, 0.1, 1, 0.1, 1, 0.1, 0.1, 0.5],
    ('robust', 'scenario 2'): [1, 1, 2, 0.1, 2, 0.1, 0.1, 5],
}

# The aggregates the report prints for each table, in percentage points. The robust
# tables print only the p=2 norm and top-2.
PUBLISHED_AGGREGATES = {
    ('baseline', 'scenario 1'): {'sum': 15, 'p2': 7, 'top2': 8, 'top1': 5},
    ('baseline', 'scenario 2'): {'sum': 114, 'p2': 55, 'top2': 65, 'top1': 45},
    ('robust', 'scenario 1'): {'p2': 2, 'top2': 2},
    ('robust', 'scenario 2'): {'p2': 6, 'top2': 7},
}

# Appendix "Aggregating heterogeneous chip data": logged chip-hours by job, with the
# report's H100-equivalence weights, over a 240-hour period.
CHIP_JOBS = [
    # (job, category, chips, chip type, H100e weight)
    ('frontier training run', 'capabilities R&D', 129_000, 'GB200', 2.5),
    ('experiments', 'capabilities R&D', 543_000, 'TPU v7', 2.33),
    ('serving, trained on', 'trained on', 70_000, 'Trainium2', 0.66),
    ('serving customers', 'serving customers', 720_000, 'Trainium2', 0.66),
    ('safeguard classifiers', 'safeguard classifiers', 100_000, 'H100', 1.0),
    ('non-capabilities R&D', 'non-capabilities R&D', 100_000, 'H100', 1.0),
    ('idle', 'idle', 174_000, 'H100', 1.0),
]
CHIP_HOURS = 240
PUBLISHED_CHIP_TOTAL_H100E_HOURS = 596e6
PUBLISHED_CHIP_SHARES = {'capabilities R&D': 64, 'trained on': 2, 'serving customers': 19,
                         'safeguard classifiers': 4, 'non-capabilities R&D': 4, 'idle': 7}


def aggregate(errors: list[float]) -> dict:
    """The report's four ways of combining per-attack errors."""
    s = sorted(errors, reverse=True)
    return {'sum': sum(errors),
            'p2': math.sqrt(sum(e * e for e in errors)),
            'top2': s[0] + s[1],
            'top1': s[0]}


def replicate_aggregates() -> list[dict]:
    rows = []
    for key, errs in PUBLISHED_ERRORS.items():
        agg = aggregate(errs)
        pub = PUBLISHED_AGGREGATES[key]
        rows.append({'auditing': key[0], 'scenario': key[1], 'computed': agg, 'published': pub,
                     'max_abs_diff_pp': max(abs(agg[k] - v) for k, v in pub.items())})
    return rows


def replicate_chip_aggregation() -> dict:
    by_cat: dict[str, float] = {}
    for _job, cat, chips, _type, w in CHIP_JOBS:
        by_cat[cat] = by_cat.get(cat, 0.0) + chips * CHIP_HOURS * w
    total = sum(by_cat.values())
    shares = {c: 100 * v / total for c, v in by_cat.items()}
    return {'total_h100e_hours': total,
            'published_total_h100e_hours': PUBLISHED_CHIP_TOTAL_H100E_HOURS,
            'shares_pct': shares,
            'published_shares_pct': PUBLISHED_CHIP_SHARES,
            'max_share_diff_pp': max(abs(shares[c] - p) for c, p in PUBLISHED_CHIP_SHARES.items())}


def attack_5a(cap: float, partner_inference_share: float, penalty: float) -> float:
    """Attack 5a as the report computes it: (partner experiment share + partner inference share) / penalty.

    Baseline scenario 1 uses the partner's 40% experiment share and a 9x penalty (3x for
    working at the classifier margin, 3x for external models): (40% + 5%) / 9 = 5%.
    Robust auditing subjects large external users to the same 20% cap:
    (20% + 5%) / 9 = 2.8% (scenario 1) and (20% + 5%) / 3 = 8.3% (scenario 2), which the
    report then reduces with financial auditing to its 1% and 2% table entries.
    """
    return (cap + partner_inference_share) / penalty


# --------------------------------------------------------------------------
# 2. Enforceable cap
# --------------------------------------------------------------------------

CAP = {
    'caps': [0.30, 0.20, 0.10, 0.05],
    # audit errors in share of total compute: the report's robust p=2 figures, rounded
    'errors': {'robust, scenario 1': 0.02, 'robust, scenario 2': 0.06,
               'baseline, scenario 1': 0.07},
    'max_relative_excess': 0.25,  # tolerate realised capabilities compute up to 1.25x the cap
    'total_growth_per_year': 2.0,  # illustrative: total compute doubles yearly
    'years': 3,
}


def relative_excess(cap: float, error: float) -> float:
    """Realised capabilities compute above the cap, as a share of the cap."""
    return error / cap


def smallest_enforceable_cap(error: float, max_relative_excess: float) -> float:
    """Smallest cap whose undetected excess stays within max_relative_excess of it."""
    return error / max_relative_excess


def capped_compute_path(cap: float, total0: float, growth: float, years: int, rule: str) -> list[float]:
    """Permitted capabilities compute by year under a share cap or an absolute cap fixed at year 0."""
    if rule == 'share':
        return [cap * total0 * growth ** t for t in range(years + 1)]
    if rule == 'absolute':
        return [cap * total0 for _ in range(years + 1)]
    raise ValueError(rule)


# --------------------------------------------------------------------------
# 3. Residual bound from routed inference
# --------------------------------------------------------------------------

RESIDUAL = {
    # Shares of total compute under a 20% cap, from the report's assumed capped
    # allocation (65% inference, 20% capabilities, 15% safety and other uncapped).
    'serving_share': 0.65,
    'other_verified_share': 0.15,
    'true_capabilities_share': 0.20,
    # Serving efficiency: delivered FLOPs over peak FLOPs. The router sees model identity
    # and token counts, so it knows FLOPs; GPU-hours = FLOPs / (peak * utilization).
    'true_utilization': 0.40,
    # How well the auditor knows utilization, as a relative half-width.
    'utilization_half_widths': [0.25, 0.10, 0.05, 0.02],
    # Relative uncertainty of the independently measured total (contracts, chip
    # registry, power metering).
    'total_rel_sd': [0.0, 0.02, 0.05],
}


def residual_interval(serving_share: float, other_verified_share: float, true_utilization: float,
                      utilization_half_width: float) -> tuple[float, float]:
    """Interval for capabilities share = 1 - serving - other, when serving GPU-hours are
    inferred from routed FLOPs and utilization is known only within +/- half-width (relative).

    Routed FLOPs fix serving_share * true_utilization. Dividing by the highest plausible
    utilization gives the smallest serving share and the largest residual.
    """
    flops_share = serving_share * true_utilization
    u_lo = true_utilization * (1 - utilization_half_width)
    u_hi = true_utilization * (1 + utilization_half_width)
    serving_lo, serving_hi = flops_share / u_hi, flops_share / u_lo
    return (1 - other_verified_share - serving_hi, 1 - other_verified_share - serving_lo)


def residual_sd_from_total(total_rel_sd: float) -> float:
    """SD of the residual share contributed by the total alone.

    The parts are measured in absolute GPU-hours. A relative error d in the total moves
    the residual by d * total, which is d as a share of the true total.
    """
    return total_rel_sd


def utilization_half_width_for(target_half_width: float, serving_share: float) -> float:
    """Relative utilization half-width that keeps the residual's half-width at the target (first order)."""
    return target_half_width / serving_share


# --------------------------------------------------------------------------
# 4. Two routers
# --------------------------------------------------------------------------

ROUTERS = {
    # Share of capabilities compute that is agent or rollout inference rather than
    # training steps or non-inference experiments. Today R&D is mostly training and
    # experiments; with automated AI R&D, agent inference grows.
    'inference_share_of_capabilities': [0.05, 0.25, 0.50, 0.75],
    'capabilities_share': 0.20,
    # Inference inside registered training jobs (RL rollouts) is attributed to the
    # job, not routed; the report's attack 8 treats it separately.
    'rollout_share_of_inference': 0.30,
}


def routable_share(inference_share: float, rollout_share: float) -> float:
    """Share of capabilities compute an internal router covers: inference not inside a training job."""
    return inference_share * (1 - rollout_share)


# --------------------------------------------------------------------------
# Build, compare, report
# --------------------------------------------------------------------------


def build() -> dict:
    cap_rows = []
    for name, err in CAP['errors'].items():
        cap_rows.append({'audit_error': name, 'error_share': err,
                         'relative_excess_by_cap': {f'{c:.2f}': relative_excess(c, err) for c in CAP['caps']},
                         'smallest_enforceable_cap': smallest_enforceable_cap(err, CAP['max_relative_excess'])})
    paths = {rule: capped_compute_path(0.20, 1.0, CAP['total_growth_per_year'], CAP['years'], rule)
             for rule in ('share', 'absolute')}
    resid = []
    for h in RESIDUAL['utilization_half_widths']:
        lo, hi = residual_interval(RESIDUAL['serving_share'], RESIDUAL['other_verified_share'],
                                   RESIDUAL['true_utilization'], h)
        resid.append({'utilization_half_width': h, 'capabilities_lo': lo, 'capabilities_hi': hi,
                      'width': hi - lo})
    totals = [{'total_rel_sd': d, 'residual_sd_share': residual_sd_from_total(d)} for d in RESIDUAL['total_rel_sd']]
    routers = [{'inference_share_of_capabilities': f,
                'routable_share_of_capabilities': routable_share(f, ROUTERS['rollout_share_of_inference']),
                'routable_share_of_total': routable_share(f, ROUTERS['rollout_share_of_inference']) * ROUTERS['capabilities_share']}
               for f in ROUTERS['inference_share_of_capabilities']]
    return {
        'status': ('section 1 replicates the published arithmetic from its own inputs; sections 2-4 are '
                   'illustrative arithmetic on assumed inputs; numerically checked, not empirically validated'),
        'replication': {
            'aggregates': replicate_aggregates(),
            'chip_aggregation': replicate_chip_aggregation(),
            'attack_5a': {'baseline_s1': attack_5a(0.40, 0.05, 9), 'robust_s1': attack_5a(0.20, 0.05, 9),
                          'robust_s2': attack_5a(0.20, 0.05, 3)},
        },
        'inputs': {'cap': CAP, 'residual': RESIDUAL, 'routers': ROUTERS},
        'enforceable_cap': cap_rows,
        'cap_paths': paths,
        'residual_bound': resid,
        'residual_from_total': totals,
        'utilization_half_width_for_2pp': utilization_half_width_for(0.02, RESIDUAL['serving_share']),
        'two_routers': routers,
    }


def _round(x):
    if isinstance(x, float):
        return float(f'{x:.6g}')
    if isinstance(x, dict):
        return {str(k): _round(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [_round(v) for v in x]
    return x


def compare(fresh: dict, committed: dict) -> None:
    if _round(fresh) != _round(committed):
        raise SystemExit('results/scenarios.json differs from a fresh build; find the cause before rewriting it')


def report(res: dict) -> str:
    out = ['1. Replication: aggregate error, percentage points of total compute (computed / published)']
    for r in res['replication']['aggregates']:
        cells = ', '.join(f"{k} {r['computed'][k]:.1f}/{v}" for k, v in r['published'].items())
        out.append(f"  {r['auditing']:<8} {r['scenario']}: {cells}")
    ca = res['replication']['chip_aggregation']
    out.append(f"  chip aggregation: {ca['total_h100e_hours'] / 1e6:.1f}M H100e-hours (published 596M); "
               + ', '.join(f"{c} {s:.1f}%" for c, s in ca['shares_pct'].items()))
    a5 = res['replication']['attack_5a']
    out.append(f"  attack 5a: baseline s1 {a5['baseline_s1']:.1%}, robust s1 before financial auditing {a5['robust_s1']:.1%}, "
               f"robust s2 {a5['robust_s2']:.1%}")
    out += ['', '2. Undetected excess as a share of the cap']
    caps = CAP['caps']
    out.append(f"  {'audit error':<28}" + ''.join(f"{'cap ' + format(c, '.0%'):>10}" for c in caps)
               + f"{'smallest cap at 1.25x':>24}")
    for r in res['enforceable_cap']:
        out.append(f"  {r['audit_error'] + ' (' + format(r['error_share'], '.0%') + ')':<28}"
                   + ''.join(f"{r['relative_excess_by_cap'][f'{c:.2f}']:>10.0%}" for c in caps)
                   + f"{r['smallest_enforceable_cap']:>24.0%}")
    p = res['cap_paths']
    out.append('  permitted capabilities compute, multiples of year-0 total, total doubling yearly: '
               f"share cap {', '.join(f'{v:.2f}' for v in p['share'])}; absolute cap {', '.join(f'{v:.2f}' for v in p['absolute'])}")
    out += ['', '3. Residual bound on the capabilities share (true 20%), serving inferred from routed tokens']
    for r in res['residual_bound']:
        out.append(f"  utilization known to +/-{r['utilization_half_width']:.0%}: "
                   f"capabilities in [{r['capabilities_lo']:.1%}, {r['capabilities_hi']:.1%}], width {r['width']:.1%} of total")
    out.append(f"  total known to 2% or 5% adds a residual SD of 2 or 5 points of total")
    out.append(f"  utilization must be known to +/-{res['utilization_half_width_for_2pp']:.1%} for a +/-2 point residual")
    out += ['', '4. Share of capabilities compute an internal router covers (30% of inference is rollouts in training)']
    for r in res['two_routers']:
        out.append(f"  inference {r['inference_share_of_capabilities']:.0%} of capabilities compute -> routable "
                   f"{r['routable_share_of_capabilities']:.1%} ({r['routable_share_of_total']:.1%} of total)")
    return '\n'.join(out)


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument('--write', action='store_true', help='rewrite results/scenarios.json')
    ap.add_argument('--check', action='store_true', help='compare a fresh build with results/scenarios.json')
    args = ap.parse_args(argv)
    res = build()
    if args.write:
        RESULTS.parent.mkdir(exist_ok=True)
        RESULTS.write_text(json.dumps(_round(res), indent=2) + '\n', encoding='utf-8')
    if args.check:
        compare(res, json.loads(RESULTS.read_text(encoding='utf-8')))
        print('results/scenarios.json matches a fresh build')
    print(report(res))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
