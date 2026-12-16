import unittest

import numpy as np
import pandas as pd

try:
    import charts
    HAS_PLOTLY = True
except ImportError:
    HAS_PLOTLY = False


@unittest.skipUnless(HAS_PLOTLY, "plotly is not installed")
class TestCharts(unittest.TestCase):
    def setUp(self):
        self.country_df = pd.DataFrame(
            {
                "date": pd.to_datetime(["2024-01-10", "2024-01-11"]),
                "country": pd.Series(["Taiwan", "United States"], dtype="category"),
                "iso_alpha": pd.Series(["TWN", "USA"], dtype="category"),
                "count": [10, 5],
            }
        )
        self.sessions_df = pd.DataFrame(
            {
                "date": pd.to_datetime(["2024-01-10", "2024-01-11"]),
                "countryCode": pd.Series(["TW", "US"], dtype="category"),
                "version": pd.Series(["4.1.0", "4.0.0"], dtype="category"),
                "backendPlatform": pd.Series(["macOS", "Linux"], dtype="category"),
                "OS": pd.Series(["macOS", "Ubuntu"], dtype="category"),
                "OS_version": pd.Series(["14", "22.04"], dtype="category"),
                "count": [8, 4],
            }
        )
        self.files_df = pd.DataFrame(
            {
                "date": pd.to_datetime(["2024-01-10"]),
                "countryCode": pd.Series(["TW"], dtype="category"),
                "file_type": pd.Series(["3D"], dtype="category"),
                "size_label": pd.Series(["100MB-1GB"], dtype="category"),
                "count": [3],
            }
        )
        self.shape_df = pd.DataFrame(
            {
                "date": pd.to_datetime(["2024-01-10", "2024-01-10"]),
                "countryCode": pd.Series(["TW", "TW"], dtype="category"),
                "plane": pd.Series(["xy", "xz"], dtype="category"),
                "x_bin": np.array([15, 15], dtype=np.int16),
                "y_bin": np.array([15, 10], dtype=np.int16),
                "count": np.array([3, 3], dtype=np.int64),
            }
        )
        self.actions_df = pd.DataFrame(
            {
                "date": pd.to_datetime(["2024-01-10", "2024-01-10"]),
                "countryCode": pd.Series(["TW", "TW"], dtype="category"),
                "action": pd.Series(["endSession", "spectralProfileGeneration"], dtype="category"),
                "count": [10, 5],
            }
        )

    def test_top_n_with_others(self):
        s = pd.Series([10, 8, 6, 4, 2, 1], index=["a", "b", "c", "d", "e", "f"])
        df = charts.top_n_with_others(s, 3, "label")
        self.assertEqual(list(df["label"]), ["a", "b", "c", "Others"])
        self.assertEqual(list(df["count"]), [10, 8, 6, 7])

    def test_all_figure_builders_populated_and_empty(self):
        dates = pd.DatetimeIndex(["2024-01-01", "2024-02-01"])
        counts = np.array([5, 7], dtype=np.int64)
        cum = np.array([5, 12], dtype=np.int64)
        annos = pd.DatetimeIndex(["2024-01-01"])

        for metric in ("unique_ip", "uuid", "active_ip", "session"):
            fig = charts.build_users_timeseries_figure(
                metric, dates, counts, cum, "2024-01-01", "2024-2-29", "monthly", annos, 16, 14, 12, 12, "plotly"
            )
            self.assertGreaterEqual(len(fig.data), 1)

        for sd, ed in (("2024-01-01", "2024-01-31"), ("2030-01-01", "2030-01-31")):
            charts.build_country_map_figure(self.country_df, sd, ed, "plotly")
            charts.build_country_pie_figure(self.country_df, sd, ed, "plotly")
            charts.build_other_country_figure(self.country_df, sd, ed, "plotly")
            charts.build_version_pie_figure(self.sessions_df, sd, ed, "", "plotly")
            charts.build_os_pie_figure(self.sessions_df, sd, ed, "", "plotly")
            charts.build_os_detail_sunburst_figure(self.sessions_df, sd, ed, "", "plotly")
            charts.build_file_type_pie_figure(self.files_df, sd, ed, "", "plotly")
            charts.build_file_size_pie_figure(self.files_df, sd, ed, "", "plotly")
            charts.build_file_size_bar_figure(self.files_df, sd, ed, "", "plotly")
            charts.build_file_shape_figure(self.shape_df, sd, ed, "", "plotly")
            charts.build_action_bar_figure(self.actions_df, sd, ed, "", "plotly")


if __name__ == "__main__":
    unittest.main()
