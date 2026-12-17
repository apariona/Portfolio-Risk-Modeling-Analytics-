import unittest

import numpy as np
import pandas as pd

from blackswan.risk import diversification, portfolio_loss


class PortfolioTests(unittest.TestCase):
    def setUp(self):
        self.panel = pd.DataFrame({"A": [.04, -.03, .01], "B": [-.01, .02, .02],
                                   "Unused": [np.nan, np.nan, np.nan]})

    def test_holding_names_and_loss_sign(self):
        result = portfolio_loss(self.panel, {"B": .2, "A": .8, "Unused": 0})
        np.testing.assert_allclose(result, [-.03, .02, -.012])

    def test_equal_allocations_match_baseline(self):
        panel = self.panel[["A", "B"]]
        weights = {"A": .5, "B": .5}
        np.testing.assert_allclose(portfolio_loss(panel), portfolio_loss(panel, weights))
        self.assertEqual(diversification(panel), diversification(panel, weights))

    def test_invalid_allocations(self):
        for weights in [{}, {"A": -1, "B": 2}, {"A": .5}, {"Unknown": 1},
                        {"A": np.inf}, {"A": np.nan}, {"Unused": 1}]:
            with self.subTest(weights=weights), self.assertRaises(ValueError):
                portfolio_loss(self.panel, weights)

    def test_single_industry(self):
        metrics = diversification(self.panel, {"B": 1})
        self.assertTrue(np.isnan(metrics["mean_pair_correlation"]))
        self.assertAlmostEqual(metrics["diversification_ratio"], 1)

    def test_weighted_diversification(self):
        p = self.panel
        expected = (.8 * p.A.std() + .2 * p.B.std()) / (.8 * p.A + .2 * p.B).std()
        self.assertAlmostEqual(diversification(p, {"A": .8, "B": .2})["diversification_ratio"], expected)
