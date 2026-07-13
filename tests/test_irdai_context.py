"""IRDAI context facts loader."""

from __future__ import annotations

import unittest

from app.services.irdai_context import (
    REGULATOR_DISCLAIMER,
    facts_for_insurers,
    load_regulator_facts,
)


class IrdaiContextTests(unittest.TestCase):
    def test_loads_five_insurers(self):
        facts = load_regulator_facts()
        insurers = {f.project_insurer for f in facts}
        self.assertEqual(len(insurers), 5)
        self.assertIn("Niva Bupa Health", insurers)

    def test_disclaimer_mentions_not_ranking(self):
        self.assertIn("not used in ranking", REGULATOR_DISCLAIMER.lower())

    def test_facts_for_insurers_subset(self):
        rows = facts_for_insurers({"Care Health Insurance", "Star Health"})
        self.assertEqual(len(rows), 2)


if __name__ == "__main__":
    unittest.main()
