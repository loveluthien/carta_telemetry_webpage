import json
import os
import sys
import tempfile
import types
import unittest
from datetime import date

import numpy as np
import pandas as pd

import add_date_for_users


class TestAddDateForUsers(unittest.TestCase):
    def test_bootstrap_and_incremental_dedup(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            users_dir = os.path.join(tmpdir, "users_csv")
            dumped_dir = os.path.join(tmpdir, "dumped_csv")
            os.makedirs(users_dir)

            pd.DataFrame({"uuid": ["u1", "u2", "u1"], "countryCode": ["TW", "US", "TW"]}).to_csv(
                os.path.join(users_dir, "users_2025_01_01.csv"), index=False
            )
            pd.DataFrame({"uuid": ["u2", "u3"], "countryCode": ["US", "ZA"]}).to_csv(
                os.path.join(users_dir, "users_2025_01_02.csv"), index=False
            )

            res = add_date_for_users.update_users_with_date(users_dir, dumped_dir)
            self.assertEqual(list(res["uuid"]), ["u1", "u2", "u3"])
            self.assertEqual(list(res["date"]), ["2025-01-01", "2025-01-01", "2025-01-02"])

            # Older file should be ignored; newer file should only add unseen UUIDs
            pd.DataFrame({"uuid": ["u0"], "countryCode": ["TW"]}).to_csv(
                os.path.join(users_dir, "users_2024_12_31.csv"), index=False
            )
            pd.DataFrame({"uuid": ["u3", "u4"], "countryCode": ["ZA", "TW"]}).to_csv(
                os.path.join(users_dir, "users_2025_01_03.csv"), index=False
            )

            res2 = add_date_for_users.update_users_with_date(users_dir, dumped_dir)
            self.assertEqual(list(res2["uuid"]), ["u1", "u2", "u3", "u4"])
            self.assertEqual(
                list(res2["date"]),
                ["2025-01-01", "2025-01-01", "2025-01-02", "2025-01-03"],
            )


class TestPreprocessPipeline(unittest.TestCase):
    _injected_mock = False

    @classmethod
    def setUpClass(cls):
        if "pycountry_convert" not in sys.modules:
            try:
                import pycountry_convert  # noqa: F401
            except ImportError:
                mock_mod = types.ModuleType("pycountry_convert")
                mock_mod.country_alpha2_to_country_name = lambda c: {
                    "TW": "Taiwan",
                    "US": "United States",
                    "ZA": "South Africa",
                    "DE": "Germany",
                }[c]
                mock_mod.country_name_to_country_alpha3 = lambda n: {
                    "Taiwan": "TWN",
                    "United States": "USA",
                    "South Africa": "ZAF",
                    "Germany": "DEU",
                }[n]
                sys.modules["pycountry_convert"] = mock_mod
                cls._injected_mock = True

        global preprocess_df
        import preprocess_df

    @classmethod
    def tearDownClass(cls):
        if cls._injected_mock:
            sys.modules.pop("pycountry_convert", None)
            sys.modules.pop("preprocess_df", None)

    def test_process_raw_and_build_aggregations(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            dumped_dir = os.path.join(tmpdir, "dumped")
            out_dir = os.path.join(tmpdir, "processed")
            os.makedirs(dumped_dir)

            pd.DataFrame(
                {
                    "uuid": ["u1", "u2", "u3", "u4"],
                    "countryCode": ["TW", "US", "ZA", "XX"],  # XX tests safe fallback
                    "date": ["2024-01-10", "2024-01-10", "2024-02-05", "2024-02-05"],
                }
            ).to_csv(os.path.join(dumped_dir, "users_with_date.csv"), index=False)

            t1 = int(pd.Timestamp("2024-01-10 10:00:00").timestamp() * 1000)
            t2 = int(pd.Timestamp("2024-01-10 12:00:00").timestamp() * 1000)
            t3 = int(pd.Timestamp("2024-02-05 09:00:00").timestamp() * 1000)

            pd.DataFrame(
                {
                    "id": ["s1", "s2", "s3"],
                    "version": ["4.0.0", "4.1.0", "4.1.0"],
                    "startTime": [t1, t2, t3],
                    "backendPlatform": ["macOS", "Linux", "Linux"],
                    "backendPlatformInfo.distro": [np.nan, "Ubuntu", np.nan],
                    "backendPlatformInfo.variant": [np.nan, np.nan, np.nan],
                    "backendPlatformInfo.version": ["14.2.1", "22.04", "9"],
                }
            ).to_csv(os.path.join(dumped_dir, "sessions.csv"), index=False)

            pd.DataFrame(
                {
                    "timestamp": [t1, t2, t3, t3],
                    "sessionId": ["s1", "s2", "s3", "s3"],
                    "action": ["optIn", "optOut", "endSession", "spectralProfileGeneration"],
                    "countryCode": ["TW", "US", "ZA", "ZA"],
                    "ipHash": ["ip1", "ip2", "ip1", "ip3"],
                }
            ).to_csv(os.path.join(dumped_dir, "entries.csv"), index=False)

            pd.DataFrame(
                {
                    "timestamp": [t1, t3],
                    "countryCode": ["TW", "ZA"],
                    "details.width": [100, 1000],
                    "details.height": [100, 1000],
                    "details.depth": [1, 100],
                    "details.stokes": [1, 1],
                }
            ).to_csv(os.path.join(dumped_dir, "file_details.csv"), index=False)

            pd.DataFrame(
                {
                    "timestamp": [t3],
                    "countryCode": ["ZA"],
                    "details.profileLength": [100],
                    "details.regionId": [1],
                    "details.width": [10],
                    "details.height": [10],
                    "details.depth": [100],
                }
            ).to_csv(os.path.join(dumped_dir, "spectralProfileGeneration.csv"), index=False)

            u, s, e, f, _, mdd = preprocess_df.process_raw_data(
                dumped_dir, date(2024, 2, 10), date(2024, 1, 1)
            )
            self.assertEqual(s.loc[0, "OS"], "macOS")
            self.assertEqual(s.loc[0, "OS_version"], "14")
            self.assertEqual(s.loc[1, "OS"], "Ubuntu")
            self.assertTrue(pd.isna(s.loc[2, "OS"]))
            self.assertTrue(pd.isna(u.loc[3, "country"]))
            self.assertGreaterEqual(len(mdd), 1)

            preprocess_df.build_aggregations(u, s, e, f, out_dir)

            with open(os.path.join(out_dir, "agg_summary.json"), "r", encoding="utf-8") as fp:
                summary = json.load(fp)
            self.assertEqual(summary["total_users"], 4)
            self.assertAlmostEqual(summary["opt_in_frac"], 0.5)
            self.assertEqual(summary["users_min_date"], "2024-01-10")
            self.assertEqual(summary["users_max_date"], "2024-02-05")

            ts = pd.read_csv(os.path.join(out_dir, "agg_users_timeseries.csv"), keep_default_na=False)
            all_uip_m = ts[(ts["metric"] == "unique_ip") & (ts["country"] == "ALL") & (ts["period"] == "monthly")]
            self.assertEqual(list(all_uip_m["count"]), [2, 1])  # ip1 first seen Jan, ip3 first seen Feb
            self.assertEqual(list(all_uip_m["cumulative"]), [2, 3])

            shape_df = pd.read_csv(os.path.join(out_dir, "agg_file_shape_daily.csv"))
            self.assertEqual(len(shape_df), 2)  # 1 xy + 1 xz for the 3D cube (1000x1000x100 -> bin 15,15 and 15,10)
            xy_row = shape_df[shape_df["plane"] == "xy"].iloc[0]
            self.assertEqual((xy_row["x_bin"], xy_row["y_bin"], xy_row["count"]), (15, 15, 1))
            xz_row = shape_df[shape_df["plane"] == "xz"].iloc[0]
            self.assertEqual((xz_row["x_bin"], xz_row["y_bin"], xz_row["count"]), (15, 10, 1))


if __name__ == "__main__":
    unittest.main()
