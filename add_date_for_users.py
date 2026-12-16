"""
add_date_for_users.py — Incrementally assign first-seen dates to user records.
"""

import glob
import os
import re

import pandas as pd

from constants import load_config


def _extract_date_from_filename(filepath: str) -> str | None:
    """Extract YYYY-MM-DD date string from a filename containing YYYY_MM_DD."""
    match = re.search(r"\d{4}_\d{2}_\d{2}", os.path.basename(filepath))
    return match.group().replace("_", "-") if match else None


def update_users_with_date(users_csv_dir: str, dumped_file_dir: str) -> pd.DataFrame:
    """Incrementally append newly seen user UUIDs with their first-seen date."""
    os.makedirs(dumped_file_dir, exist_ok=True)
    users_csv_files = sorted(glob.glob(os.path.join(users_csv_dir, "*.csv")))
    out_path = os.path.join(dumped_file_dir, "users_with_date.csv")

    if not users_csv_files:
        if os.path.exists(out_path):
            return pd.read_csv(out_path)
        return pd.DataFrame()

    if not os.path.exists(out_path):
        first_file = users_csv_files[0]
        first_date = _extract_date_from_filename(first_file)
        users_with_date = pd.read_csv(first_file).drop_duplicates(subset=["uuid"]).copy()
        users_with_date["date"] = first_date
        start_idx = 1
        dirty = True
    else:
        users_with_date = pd.read_csv(out_path)
        start_idx = 0
        dirty = False

    the_last_date = (
        str(users_with_date["date"].iloc[-1]).replace(" 00:00:00", "")
        if not users_with_date.empty
        else ""
    )
    seen_uuids = set(users_with_date["uuid"]) if "uuid" in users_with_date.columns else set()

    new_frames: list[pd.DataFrame] = []
    for filepath in users_csv_files[start_idx:]:
        file_date = _extract_date_from_filename(filepath)
        if not file_date or (the_last_date and file_date <= the_last_date):
            continue

        df = pd.read_csv(filepath)
        new_records = (
            df.loc[~df["uuid"].isin(seen_uuids)]
            .drop_duplicates(subset=["uuid"])
            .copy()
        )
        if not new_records.empty:
            new_records["date"] = file_date
            seen_uuids.update(new_records["uuid"])
            new_frames.append(new_records)
            dirty = True

    if new_frames:
        users_with_date = pd.concat(
            [users_with_date, *new_frames], ignore_index=True
        )

    if dirty:
        users_with_date.to_csv(out_path, index=False)

    return users_with_date


if __name__ == "__main__":
    cfg = load_config()
    update_users_with_date(
        cfg.get("PATH", "users_csv_dir"),
        cfg.get("PATH", "dumped_file_dir"),
    )
