import unittest
from datetime import timedelta

import numpy as np
import pandas as pd

import constants
import helpers


class TestConstants(unittest.TestCase):
    def test_country_options_and_tracked_countries(self):
        codes = [code for _, code in constants.COUNTRY_OPTIONS if code]
        self.assertEqual(constants.TRACKED_COUNTRIES, codes)
        self.assertEqual(constants.TRACKED_COUNTRIES, ["AU", "CA", "ZA", "TW", "US"])

    def test_size_labels_and_ranges(self):
        self.assertEqual(len(constants.SIZE_RANGES), len(constants.SIZE_LABELS) + 1)
        for i, label in enumerate(constants.SIZE_LABELS):
            self.assertEqual(constants.SIZE_LABEL_INDEX[label], i)

    def test_shape_bin_centers(self):
        self.assertEqual(len(constants.SHAPE_BIN_CENTERS), constants.SHAPE_NUM_BINS)
        self.assertAlmostEqual(float(constants.SHAPE_BIN_CENTERS[0]), 0.1)
        self.assertAlmostEqual(float(constants.SHAPE_BIN_CENTERS[-1]), 4.9)

    def test_users_chart_specs(self):
        self.assertEqual(
            set(constants.USERS_CHART_SPECS.keys()),
            {"unique_ip", "uuid", "active_ip", "session"},
        )
        self.assertIsNotNone(constants.USERS_CHART_SPECS["unique_ip"]["secondary_y_title"])
        self.assertIsNone(constants.USERS_CHART_SPECS["active_ip"]["secondary_y_title"])

    def test_load_config(self):
        cfg = constants.load_config()
        self.assertTrue(cfg.has_section("PATH"))
        self.assertTrue(cfg.has_section("SERVER"))


class TestHelpers(unittest.TestCase):
    def test_get_theme(self):
        self.assertEqual(helpers.get_theme(True), "cosmo")
        self.assertEqual(helpers.get_theme(False), "cyborg")

    def test_get_period_params(self):
        self.assertEqual(helpers.get_period_params("monthly"), ("MS", 12, 50, timedelta(days=14)))
        self.assertEqual(helpers.get_period_params("weekly"), ("W", 8, 10, timedelta(days=3)))
        self.assertEqual(helpers.get_period_params("daily"), ("d", 5, 5, timedelta(days=0)))

    def test_compute_end_date(self):
        self.assertEqual(helpers.compute_end_date("2024-02-10"), "2024-2-29")
        self.assertEqual(helpers.compute_end_date("2025-02-10"), "2025-2-28")
        self.assertEqual(helpers.compute_end_date("2024-06-15T00:00:00"), "2024-6-30")

    def test_slice_by_date_and_country(self):
        df = pd.DataFrame(
            {
                "date": pd.to_datetime(["2024-01-01", "2024-01-15", "2024-01-15", "2024-02-01"]),
                "countryCode": pd.Series(["TW", "US", "TW", "ZA"], dtype="category"),
                "count": [1, 2, 3, 4],
            }
        )
        self.assertEqual(helpers.slice_by_date_and_country(df, "2024-01-01", "2024-02-01")["count"].sum(), 10)
        self.assertEqual(helpers.slice_by_date_and_country(df, "2024-01-15", "2024-01-15")["count"].sum(), 5)
        self.assertEqual(helpers.slice_by_date_and_country(df, "2024-01-15", "2024-01-15", "TW")["count"].sum(), 3)
        self.assertEqual(len(helpers.slice_by_date_and_country(df, "2025-01-01", "2025-01-31")), 0)
        self.assertEqual(helpers.slice_by_date_and_country(df, None, None, "ZA")["count"].sum(), 4)


if __name__ == "__main__":
    unittest.main()
