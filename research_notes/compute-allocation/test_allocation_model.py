"""Fast checks for the compute-allocation (VCAD) model. No network; standard library only.

    python3 research_notes/compute-allocation/test_allocation_model.py      (run by make check)

These check that the replicated arithmetic matches the published figures to the
report's rounding, that the extensions match their closed forms, and that the committed
results match a fresh build. They say nothing about whether the report's per-attack
estimates or the assumed inputs are realistic.
"""
from __future__ import annotations

import json
import math
import pathlib
import sys
import unittest

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import allocation_model as M  # noqa: E402


class Replication(unittest.TestCase):
    def test_aggregates_match_published_to_rounding(self):
        # The report rounds to whole points; its baseline scenario-1 sum is 15.4 printed as 15.
        for row in M.replicate_aggregates():
            self.assertLessEqual(row['max_abs_diff_pp'], 0.5, row)

    def test_p2_norm_by_hand(self):
        # baseline scenario 2: sqrt(100+64+324+4+2025+36+25+400) = sqrt(2978)
        agg = M.aggregate(M.PUBLISHED_ERRORS[('baseline', 'scenario 2')])
        self.assertAlmostEqual(agg['p2'], math.sqrt(2978))
        self.assertEqual(agg['top2'], 65)

    def test_chip_aggregation_matches_published(self):
        ca = M.replicate_chip_aggregation()
        self.assertAlmostEqual(ca['total_h100e_hours'] / 1e6, 596, delta=0.5)
        self.assertLess(ca['max_share_diff_pp'], 0.5)
        self.assertAlmostEqual(sum(ca['shares_pct'].values()), 100)

    def test_attack_5a_formulas(self):
        self.assertAlmostEqual(M.attack_5a(0.40, 0.05, 9), 0.05)
        self.assertAlmostEqual(M.attack_5a(0.20, 0.05, 3), 0.25 / 3)


class Extensions(unittest.TestCase):
    def test_relative_excess_doubles_when_cap_halves(self):
        self.assertAlmostEqual(M.relative_excess(0.10, 0.02), 2 * M.relative_excess(0.20, 0.02))
        self.assertAlmostEqual(M.smallest_enforceable_cap(0.06, 0.25), 0.24)

    def test_share_cap_tracks_total_and_absolute_cap_does_not(self):
        share = M.capped_compute_path(0.2, 1.0, 2.0, 3, 'share')
        absolute = M.capped_compute_path(0.2, 1.0, 2.0, 3, 'absolute')
        self.assertAlmostEqual(share[-1], 0.2 * 8)
        self.assertEqual(len(set(absolute)), 1)

    def test_residual_contains_truth_and_is_exact_with_known_utilization(self):
        r = M.RESIDUAL
        for h in r['utilization_half_widths']:
            lo, hi = M.residual_interval(r['serving_share'], r['other_verified_share'], r['true_utilization'], h)
            self.assertLessEqual(lo, r['true_capabilities_share'] + 1e-12)
            self.assertGreaterEqual(hi, r['true_capabilities_share'] - 1e-12)
        lo, hi = M.residual_interval(r['serving_share'], r['other_verified_share'], r['true_utilization'], 0.0)
        self.assertAlmostEqual(lo, 0.20)
        self.assertAlmostEqual(hi, 0.20)

    def test_residual_width_closed_form(self):
        # width = S * (1/(1-h) - 1/(1+h)) = S * 2h / (1 - h^2)
        S, h = 0.65, 0.05
        lo, hi = M.residual_interval(S, 0.15, 0.4, h)
        self.assertAlmostEqual(hi - lo, S * 2 * h / (1 - h * h))

    def test_first_order_utilization_requirement(self):
        S, target = 0.65, 0.02
        h = M.utilization_half_width_for(target, S)
        lo, hi = M.residual_interval(S, 0.15, 0.4, h)
        self.assertAlmostEqual((hi - lo) / 2, target, delta=0.001)

    def test_routable_share(self):
        self.assertAlmostEqual(M.routable_share(0.5, 0.3), 0.35)


class CommittedResults(unittest.TestCase):
    def test_committed_results_match_a_fresh_build(self):
        committed = json.loads(M.RESULTS.read_text(encoding='utf-8'))
        self.assertEqual(M._round(M.build()), committed)


if __name__ == '__main__':
    unittest.main(verbosity=1)
