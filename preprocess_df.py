"""
preprocess_df.py — Preprocess dumped MongoDB CSVs and build compact daily/series rollups.
"""

import argparse
import json
import os
from datetime import date, datetime, timedelta

import numpy as np
import pandas as pd
from pycountry_convert import (
    country_alpha2_to_country_name,
    country_name_to_country_alpha3,
)

from constants import (
    INIT_DATE,
    PERIOD_MAP,
    SHAPE_BIN_END,
    SHAPE_BIN_SIZE,
    SHAPE_BIN_START,
    SHAPE_NUM_BINS,
    SIZE_LABELS,
    SIZE_RANGES,
    TRACKED_COUNTRIES,
    load_config,
)

_OS_NAME_MAP = {
    "Debian": "Debian GNU",
    "Red": "Red Hat",
    "RHEL": "Red Hat",
    "Trisquel": "Trisquel GNU",
    "Linux": "Linux Mint",
}

_COUNTRY_CODE_NAME_OVERRIDES = {
    "TW": "Taiwan",
    "KR": "Republic of Korea",
}

_COUNTRY_DISPLAY_RENAMES = {
    "Korea, Republic of": "Republic of Korea",
}

_COUNTRY_ALPHA3_OVERRIDES = {
    "Republic of Korea": "KOR",
}


def _safe_alpha3(country_name: str):
    """Convert country name to ISO-3 code, returning None if unmapped."""
    if country_name in _COUNTRY_ALPHA3_OVERRIDES:
        return _COUNTRY_ALPHA3_OVERRIDES[country_name]
    try:
        return country_name_to_country_alpha3(country_name)
    except Exception:
        return None


def _safe_alpha2_to_name(code: str):
    """Convert ISO-2 code to country name, returning None if unmapped."""
    try:
        return country_alpha2_to_country_name(code)
    except Exception:
        return None


def _map_country_names(df: pd.DataFrame) -> pd.Series:
    """Map ISO-2 countryCode column to country names with display overrides."""
    codes = df["countryCode"]
    non_null = codes.notna()
    unique_codes = codes[non_null].unique()
    code_map = {
        c: _COUNTRY_CODE_NAME_OVERRIDES.get(c, _safe_alpha2_to_name(c))
        for c in unique_codes
    }
    return codes.map(code_map)


def filter_valid_timestamps(
    df: pd.DataFrame,
    min_date: date = INIT_DATE,
    max_date: date | None = None,
) -> pd.DataFrame:
    """Drop rows with corrupt client-clock timestamps outside [min_date, max_date]."""
    if df.empty:
        return df
    end_day = max_date or datetime.today().date()
    lower = pd.Timestamp(min_date)
    upper = pd.Timestamp(end_day) + pd.Timedelta(days=1)
    mask = (df["datetime"] >= lower) & (df["datetime"] < upper)
    return df.loc[mask].copy()


def process_raw_data(dumped_file_dir: str, today: date, init_date: date = INIT_DATE):
    """Load dumped CSVs and produce cleaned DataFrames matching the legacy schema."""
    users_df = pd.read_csv(os.path.join(dumped_file_dir, "users_with_date.csv"))
    sessions_df = pd.read_csv(os.path.join(dumped_file_dir, "sessions.csv"))
    entries_df = pd.read_csv(os.path.join(dumped_file_dir, "entries.csv"))
    files_df = pd.read_csv(os.path.join(dumped_file_dir, "file_details.csv"))
    spectral_df = pd.read_csv(
        os.path.join(dumped_file_dir, "spectralProfileGeneration.csv")
    )

    # Parse datetime columns
    users_df["datetime"] = pd.to_datetime(users_df["date"], format="mixed")
    sessions_df["datetime"] = pd.to_datetime(sessions_df["startTime"], unit="ms")
    entries_df["datetime"] = pd.to_datetime(entries_df["timestamp"], unit="ms")
    files_df["datetime"] = pd.to_datetime(files_df["timestamp"], unit="ms")
    spectral_df["datetime"] = pd.to_datetime(spectral_df["timestamp"], unit="ms")

    users_df.drop(columns=["date"], inplace=True)
    sessions_df.drop(columns=["startTime"], inplace=True)
    entries_df.drop(columns=["timestamp"], inplace=True)
    files_df.drop(columns=["timestamp"], inplace=True)
    spectral_df.drop(columns=["timestamp"], inplace=True)

    # Drop rows with corrupt client-clock timestamps (e.g. 1970 or far future)
    users_df = filter_valid_timestamps(users_df, min_date=init_date, max_date=today)
    sessions_df = filter_valid_timestamps(sessions_df, min_date=init_date, max_date=today)
    entries_df = filter_valid_timestamps(entries_df, min_date=init_date, max_date=today)
    files_df = filter_valid_timestamps(files_df, min_date=init_date, max_date=today)
    spectral_df = filter_valid_timestamps(spectral_df, min_date=init_date, max_date=today)

    # Process file type
    r_width = files_df["details.width"] > 1
    r_height = files_df["details.height"] > 1
    r_depth = files_df["details.depth"] > 1
    r_stokes = files_df["details.stokes"] > 1

    stokes_4d = r_width & r_height & r_depth & r_stokes
    stokes_3d = r_width & r_height & r_stokes & ~stokes_4d
    three_dim = r_width & r_height & r_depth & ~stokes_4d & ~stokes_3d
    two_dim = r_width & r_height & ~stokes_4d & ~stokes_3d & ~three_dim

    files_df.loc[two_dim, "file_type"] = "2D"
    files_df.loc[three_dim, "file_type"] = "3D"
    files_df.loc[stokes_3d, "file_type"] = "2D+Stokes"
    files_df.loc[stokes_4d, "file_type"] = "3D+Stokes"

    files_df["fileSize"] = (
        files_df["details.width"]
        * files_df["details.height"]
        * files_df["details.depth"]
        * files_df["details.stokes"]
        * 4
        / 1024**2
    )  # in MB

    for i in range(len(SIZE_RANGES) - 1):
        mask = (files_df["fileSize"] > SIZE_RANGES[i]) & (
            files_df["fileSize"] <= SIZE_RANGES[i + 1]
        )
        files_df.loc[mask, "size_label"] = SIZE_LABELS[i]

    # Vectorized OS & OS_version extraction
    is_mac = sessions_df["backendPlatform"] == "macOS"
    raw_ver = sessions_df["backendPlatformInfo.version"].fillna("").astype(str)
    mac_major = raw_ver.str.split(".").str[0]
    sessions_df["OS_version"] = np.where(
        is_mac, mac_major, sessions_df["backendPlatformInfo.version"]
    )

    distro = sessions_df["backendPlatformInfo.distro"]
    linux_os = distro.where(
        distro.isna(),
        distro.astype(str).str.split(" ").str[0].replace(_OS_NAME_MAP),
    )
    sessions_df["OS"] = np.where(is_mac, sessions_df["backendPlatform"], linux_os)

    sessions_df.drop(
        columns=[
            "backendPlatformInfo.version",
            "backendPlatformInfo.distro",
            "backendPlatformInfo.variant",
        ],
        inplace=True,
    )

    # Country mapping
    users_df["country"] = _map_country_names(users_df)

    session_countries = entries_df[["sessionId", "countryCode"]].drop_duplicates(
        subset=["sessionId"]
    )
    sessions_df = sessions_df.merge(
        session_countries, left_on="id", right_on="sessionId", how="left"
    )
    sessions_df["country"] = _map_country_names(sessions_df)

    missing_data_dates = extract_missing_data_dates(entries_df, init_date, today)
    return users_df, sessions_df, entries_df, files_df, spectral_df, missing_data_dates


def extract_missing_data_dates(
    entries_df: pd.DataFrame, init_date: date, today: date
) -> pd.DataFrame:
    """Find dates whose unique active-IP count fell below expected thresholds."""
    selected_index = (entries_df["datetime"] > init_date.strftime("%Y-%m-%d")) & (
        entries_df["datetime"] <= today.strftime("%Y-%m-%d")
    )
    date_counts = (
        entries_df.loc[selected_index]
        .resample("d", on="datetime")["ipHash"]
        .nunique(dropna=False)
    )

    xmas_newyear_holidays = {
        "12-24",
        "12-25",
        "12-26",
        "12-27",
        "12-28",
        "12-29",
        "12-30",
        "12-31",
        "01-01",
        "01-02",
        "01-03",
        "01-04",
        "01-05",
    }
    unusual_threshold = {
        "2021": {"workday": 0, "holiday": 0},
        "2022": {"workday": 0, "holiday": 0},
        "2023": {"workday": 60, "holiday": 20},
        "2024": {"workday": 80, "holiday": 30},
        "2025": {"workday": 100, "holiday": 40},
    }
    for year in range(2026, today.year + 1):
        unusual_threshold[f"{year}"] = unusual_threshold[f"{year - 1}"]

    missing_data = []
    for i in range((today - init_date).days):
        current_date = init_date + timedelta(days=i)
        formatted_date = (
            f"{current_date.year}-{current_date.month:02d}-{current_date.day:02d}"
        )
        if formatted_date not in date_counts.index:
            continue

        day_count = date_counts[formatted_date]
        mm_dd = f"{current_date.month:02d}-{current_date.day:02d}"
        year_key = f"{current_date.year}"
        if mm_dd in xmas_newyear_holidays or current_date.weekday() in (5, 6):
            if day_count < unusual_threshold[year_key]["holiday"]:
                missing_data.append(formatted_date)
        else:
            if day_count < unusual_threshold[year_key]["workday"]:
                missing_data.append(formatted_date)

    df = pd.DataFrame(
        pd.to_datetime(missing_data, format="%Y-%m-%d"), columns=["datetime"]
    )
    df["datetime"] = pd.to_datetime(df["datetime"])
    return df


def _safe_resample_size(df: pd.DataFrame, freq: str) -> pd.Series:
    """Resample row counts while guarding against pandas empty-frame AttributeError."""
    if df.empty:
        return pd.Series(
            dtype="int64", index=pd.DatetimeIndex([], dtype="datetime64[ns]")
        )
    return df.resample(freq, on="datetime").size()


def _safe_resample_nunique(df: pd.DataFrame, freq: str, col: str) -> pd.Series:
    """Resample nunique counts while guarding against empty DataFrames."""
    if df.empty:
        return pd.Series(
            dtype="int64", index=pd.DatetimeIndex([], dtype="datetime64[ns]")
        )
    return df.resample(freq, on="datetime")[col].nunique(dropna=False)


def build_aggregations(
    users_df: pd.DataFrame,
    sessions_df: pd.DataFrame,
    entries_df: pd.DataFrame,
    files_df: pd.DataFrame,
    output_dir: str,
    min_date: date = INIT_DATE,
    max_date: date | None = None,
) -> None:
    """Build compact pre-aggregated rollups for fast dashboard loading and callbacks."""
    os.makedirs(output_dir, exist_ok=True)

    # Clamp out-of-range timestamps so corrupt client clocks (e.g. 1970 / future)
    # do not explode resampled daily series.
    users_df = filter_valid_timestamps(users_df, min_date=min_date, max_date=max_date)
    sessions_df = filter_valid_timestamps(sessions_df, min_date=min_date, max_date=max_date)
    entries_df = filter_valid_timestamps(entries_df, min_date=min_date, max_date=max_date)
    files_df = filter_valid_timestamps(files_df, min_date=min_date, max_date=max_date)

    # 1. Country daily rollup
    valid_users = users_df.loc[users_df["country"].notna(), ["datetime", "country"]].copy()
    valid_users["country"] = valid_users["country"].replace(_COUNTRY_DISPLAY_RENAMES)
    valid_users["date"] = valid_users["datetime"].dt.strftime("%Y-%m-%d")
    country_daily = (
        valid_users.groupby(["date", "country"], dropna=False)
        .size()
        .reset_index(name="count")
    )
    alpha_map = {
        name: _safe_alpha3(name) for name in country_daily["country"].unique()
    }
    country_daily["iso_alpha"] = country_daily["country"].map(alpha_map)
    country_daily = country_daily[["date", "country", "iso_alpha", "count"]].sort_values(
        "date", kind="mergesort"
    )
    country_daily.to_csv(os.path.join(output_dir, "agg_country_daily.csv"), index=False)

    # 2. Users-tab precomputed time series (4 countries x 3 periods x 4 metrics)
    ts_frames = []
    for country_key in ["ALL", *TRACKED_COUNTRIES]:
        if country_key == "ALL":
            entries_sub = entries_df
            users_sub = users_df
        else:
            entries_sub = entries_df[entries_df["countryCode"] == country_key]
            users_sub = users_df[users_df["countryCode"] == country_key]

        # Match original groupby("ipHash")["index"].min() behavior on unsorted entries
        first_ip_dt = entries_sub.drop_duplicates("ipHash", keep="first")[["datetime"]]

        for period_name, freq in PERIOD_MAP.items():
            s_uip = _safe_resample_size(first_ip_dt, freq)
            s_uuid = _safe_resample_size(users_sub, freq)
            s_aip = _safe_resample_nunique(entries_sub, freq, "ipHash")
            s_ses = _safe_resample_nunique(entries_sub, freq, "sessionId")

            for metric_name, series, has_cum in (
                ("unique_ip", s_uip, True),
                ("uuid", s_uuid, True),
                ("active_ip", s_aip, False),
                ("session", s_ses, False),
            ):
                vals = series.to_numpy()
                cum_vals = (
                    np.cumsum(vals)
                    if has_cum
                    else np.zeros(len(vals), dtype=np.int64)
                )
                ts_frames.append(
                    pd.DataFrame(
                        {
                            "metric": metric_name,
                            "country": country_key,
                            "period": period_name,
                            "datetime": series.index.strftime("%Y-%m-%d"),
                            "count": vals,
                            "cumulative": cum_vals,
                        }
                    )
                )

    users_ts = pd.concat(ts_frames, ignore_index=True)
    users_ts.to_csv(os.path.join(output_dir, "agg_users_timeseries.csv"), index=False)

    # 3. Sessions daily rollup
    s_tmp = sessions_df[
        ["datetime", "countryCode", "version", "backendPlatform", "OS", "OS_version"]
    ].copy()
    s_tmp["date"] = s_tmp["datetime"].dt.strftime("%Y-%m-%d")
    sessions_daily = (
        s_tmp.groupby(
            ["date", "countryCode", "version", "backendPlatform", "OS", "OS_version"],
            dropna=False,
        )
        .size()
        .reset_index(name="count")
        .sort_values("date", kind="mergesort")
    )
    sessions_daily.to_csv(os.path.join(output_dir, "agg_sessions_daily.csv"), index=False)

    # 4. Files daily rollup
    f_tmp = files_df[["datetime", "countryCode", "file_type", "size_label"]].copy()
    f_tmp["date"] = f_tmp["datetime"].dt.strftime("%Y-%m-%d")
    files_daily = (
        f_tmp.groupby(["date", "countryCode", "file_type", "size_label"], dropna=False)
        .size()
        .reset_index(name="count")
        .sort_values("date", kind="mergesort")
    )
    files_daily.to_csv(os.path.join(output_dir, "agg_files_daily.csv"), index=False)

    # 5. File shape daily 25x25 bin rollup (for 3D and 3D+Stokes cubes)
    cubes = files_df.loc[
        files_df["file_type"].isin(["3D", "3D+Stokes"])
        & (files_df["details.width"] > 0)
        & (files_df["details.height"] > 0)
        & (files_df["details.depth"] > 0),
        ["datetime", "countryCode", "details.width", "details.height", "details.depth"],
    ].copy()
    cubes["date"] = cubes["datetime"].dt.strftime("%Y-%m-%d")
    cubes["x_bin"] = np.floor(
        (np.log10(cubes["details.width"]) - SHAPE_BIN_START) / SHAPE_BIN_SIZE
    ).astype(int)
    cubes["y_bin"] = np.floor(
        (np.log10(cubes["details.height"]) - SHAPE_BIN_START) / SHAPE_BIN_SIZE
    ).astype(int)
    cubes["z_bin"] = np.floor(
        (np.log10(cubes["details.depth"]) - SHAPE_BIN_START) / SHAPE_BIN_SIZE
    ).astype(int)

    max_bin = SHAPE_NUM_BINS - 1
    xy = (
        cubes.loc[cubes["x_bin"].between(0, max_bin) & cubes["y_bin"].between(0, max_bin)]
        .groupby(["date", "countryCode", "x_bin", "y_bin"], dropna=False)
        .size()
        .reset_index(name="count")
    )
    xy["plane"] = "xy"

    xz = (
        cubes.loc[cubes["x_bin"].between(0, max_bin) & cubes["z_bin"].between(0, max_bin)]
        .groupby(["date", "countryCode", "x_bin", "z_bin"], dropna=False)
        .size()
        .reset_index(name="count")
        .rename(columns={"z_bin": "y_bin"})
    )
    xz["plane"] = "xz"

    file_shape_daily = pd.concat([xy, xz], ignore_index=True)[
        ["date", "countryCode", "plane", "x_bin", "y_bin", "count"]
    ].sort_values("date", kind="mergesort")
    file_shape_daily.to_csv(
        os.path.join(output_dir, "agg_file_shape_daily.csv"), index=False
    )

    # 6. Actions daily rollup
    a_tmp = entries_df[["datetime", "countryCode", "action"]].copy()
    a_tmp["date"] = a_tmp["datetime"].dt.strftime("%Y-%m-%d")
    actions_daily = (
        a_tmp.groupby(["date", "countryCode", "action"], dropna=False)
        .size()
        .reset_index(name="count")
        .sort_values("date", kind="mergesort")
    )
    actions_daily.to_csv(os.path.join(output_dir, "agg_actions_daily.csv"), index=False)

    # 7. Summary metadata (written LAST so gunicorn reload triggers once all files exist)
    entry_counts = entries_df["action"].value_counts()
    opt_in = int(entry_counts.get("optIn", 0))
    opt_out = int(entry_counts.get("optOut", 0))
    opt_in_frac = opt_in / (opt_in + opt_out) if (opt_in + opt_out) > 0 else 0.0

    summary = {
        "total_users": int(len(users_df)),
        "total_entries": int(len(entries_df)),
        "total_sessions": int(len(sessions_df)),
        "opt_in_frac": float(opt_in_frac),
        "users_min_date": users_df["datetime"].min().strftime("%Y-%m-%d"),
        "users_max_date": users_df["datetime"].max().strftime("%Y-%m-%d"),
    }
    with open(os.path.join(output_dir, "agg_summary.json"), "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)


def _load_processed_data(output_dir: str):
    """Load existing processed_*.csv files for --agg-only regeneration."""
    users_df = pd.read_csv(os.path.join(output_dir, "processed_users.csv"))
    sessions_df = pd.read_csv(
        os.path.join(output_dir, "processed_sessions.csv"), dtype={"OS_version": str}
    )
    entries_df = pd.read_csv(os.path.join(output_dir, "processed_entries.csv"))
    files_df = pd.read_csv(os.path.join(output_dir, "processed_files.csv"))

    for df in (users_df, sessions_df, entries_df, files_df):
        df["datetime"] = pd.to_datetime(df["datetime"], format="mixed")

    return users_df, sessions_df, entries_df, files_df


def main():
    config_parser = load_config()
    default_dumped_dir = config_parser.get("PATH", "dumped_file_dir")
    default_output_dir = config_parser.get("PATH", "df_dir")

    parser = argparse.ArgumentParser(
        description="Preprocess telemetry CSVs and generate pre-aggregated rollups."
    )
    parser.add_argument(
        "--dumped-dir",
        default=default_dumped_dir,
        help="Directory containing dumped CSV files (default from config)",
    )
    parser.add_argument(
        "--output-dir",
        default=default_output_dir,
        help="Directory for processed and aggregated outputs (default from config)",
    )
    parser.add_argument(
        "--agg-only",
        action="store_true",
        help="Skip raw CSV processing and regenerate agg_* files from processed_*.csv",
    )
    args = parser.parse_args()

    os.makedirs(args.output_dir, exist_ok=True)

    today = datetime.today().date()
    if args.agg_only:
        users_df, sessions_df, entries_df, files_df = _load_processed_data(
            args.output_dir
        )
    else:
        (
            users_df,
            sessions_df,
            entries_df,
            files_df,
            spectral_df,
            missing_data_dates,
        ) = process_raw_data(args.dumped_dir, today, INIT_DATE)

        missing_data_dates.to_csv(
            os.path.join(args.output_dir, "missing_data_dates.csv"), index=False
        )
        files_df.to_csv(
            os.path.join(args.output_dir, "processed_files.csv"), index=False
        )
        spectral_df.to_csv(
            os.path.join(args.output_dir, "processed_spectral.csv"), index=False
        )
        users_df.to_csv(
            os.path.join(args.output_dir, "processed_users.csv"), index=False
        )
        sessions_df.to_csv(
            os.path.join(args.output_dir, "processed_sessions.csv"), index=False
        )
        entries_df.to_csv(
            os.path.join(args.output_dir, "processed_entries.csv"), index=False
        )

    build_aggregations(
        users_df,
        sessions_df,
        entries_df,
        files_df,
        args.output_dir,
        min_date=INIT_DATE,
        max_date=today,
    )


if __name__ == "__main__":
    main()
