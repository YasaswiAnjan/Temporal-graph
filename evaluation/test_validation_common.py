"""Unit tests for the shared hit definitions and statistics.

Run: /opt/anaconda3/bin/python3 -m unittest evaluation/test_validation_common.py -v
"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from evaluation.validation_common import (  # noqa: E402
    build_paper_entity_index, build_paper_relation_index, build_paper_token_index,
    build_surface_map, lenient_hit, mcnemar, strict_hit, strict_rel_hit,
    wilson_ci,
)


class TestHitDefinitions(unittest.TestCase):
    def setUp(self):
        # One post-cutoff paper mentions both names in its abstract but only
        # one of the two concepts was actually extracted from it.
        self.extracted = [{
            "paper_id": "p2022-1", "title": "A study of contrastive learning",
            "abstract": "Exemplar-wise contrastive learning improves transfer.",
        }]
        self.entities = [
            {"entity_id": "e1", "canonical_id": "A", "surface_form": "contrastive learning",
             "paper_id": "p2022-1", "mapped_in_train": True},
            {"entity_id": "e2", "canonical_id": "B", "surface_form": "contrastive transfer",
             "paper_id": "p2021-old", "mapped_in_train": True},
            {"entity_id": "e3", "canonical_id": None, "surface_form": "not mapped",
             "paper_id": "p2022-1", "mapped_in_train": False},
        ]
        self.relations = [
            {"paper_id": "p2022-1", "source_entity_id": "e1", "target_entity_id": "e3",
             "relation_type": "USED_FOR"},
            {"paper_id": "p2022-1", "source_entity_id": "e1", "target_entity_id": "e1",
             "relation_type": "no_relation"},
        ]
        self.ptok = build_paper_token_index(self.extracted)
        self.pent = build_paper_entity_index(self.entities)
        self.prel = build_paper_relation_index(self.relations, self.entities)
        self.surf = build_surface_map(self.entities)

    def test_acceptance_lenient_one_strict_zero(self):
        # "contrastive"/"learning" match the abstract for both surface forms,
        # but canonical B was never extracted from the later paper.
        self.assertTrue(lenient_hit("A", "B", self.ptok, self.surf))
        self.assertFalse(strict_hit("A", "B", self.pent))

    def test_strict_requires_both_extracted_ids(self):
        self.assertTrue(strict_hit("A", "A", self.pent))  # single entity present
        self.assertFalse(strict_hit("A", "C", self.pent))

    def test_strict_rel_ignores_no_relation_and_unmapped_entities(self):
        self.assertFalse(strict_rel_hit("A", "B", self.prel))
        self.assertFalse(strict_rel_hit("A", "A", self.prel))  # no_relation only

    def test_strict_rel_detects_either_direction(self):
        rel = {"p": {("X", "Y")}}
        self.assertTrue(strict_rel_hit("X", "Y", rel))
        self.assertTrue(strict_rel_hit("Y", "X", rel))

    def test_unmapped_entity_not_indexed(self):
        self.assertNotIn("not mapped", str(self.pent))


class TestStatistics(unittest.TestCase):
    def test_wilson_ci_bounds_and_extremes(self):
        lo, hi = wilson_ci(43, 75)
        self.assertLess(lo, 43 / 75)
        self.assertGreater(hi, 43 / 75)
        self.assertAlmostEqual(wilson_ci(0, 75)[0], 0.0)
        self.assertAlmostEqual(wilson_ci(75, 75)[1], 1.0)
        self.assertEqual(wilson_ci(0, 0), (0.0, 0.0))

    def test_mcnemar_known_value(self):
        chi2, p = mcnemar(10, 0)
        self.assertAlmostEqual(chi2, 8.1, places=6)
        self.assertLess(p, 0.01)
        self.assertEqual(mcnemar(0, 0), (0.0, 1.0))


if __name__ == "__main__":
    unittest.main()
