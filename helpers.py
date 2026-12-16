"""
helpers.py — Reusable utility functions for the CARTA telemetry dashboard.
"""

from __future__ import annotations

import calendar
from datetime import datetime, timedelta
from typing import TYPE_CHECKING

import numpy as np
import pandas as pd

if TYPE_CHECKING:
    from dash import Patch


# ---------------------------------------------------------------------------
# Theme
# ---------------------------------------------------------------------------

def get_theme(toggle: bool) -> str:
    """Return the Plotly template name based on the theme toggle value."""
    return "cosmo" if toggle else "cyborg"


# ---------------------------------------------------------------------------
# Period / time-series helpers (used by Users-tab callbacks)
# ---------------------------------------------------------------------------

def get_period_params(period_value: str) -> tuple:
    """Convert a period radio-button value into resample params.

    Returns
    -------
    period : str
        Pandas resample frequency string.
    fontsize : int
        Annotation font size for this period granularity.
    anno_y : int | float
        Y-position for "incomplete data" annotations.
    day_shift : timedelta
        Bar offset so bars are centred on the period.
    """
    if period_value == "monthly":
        return "MS", 12, 50, timedelta(days=14)
    elif period_value == "weekly":
        return "W", 8, 10, timedelta(days=3)
    else:  # daily
        return "d", 5, 5, timedelta(days=0)


def compute_end_date(end_date: str) -> str:
    """Extend end_date to the last day of its month for x-axis clipping."""
    dd_end = datetime.strptime(str(end_date)[:10], "%Y-%m-%d")
    last_day = calendar.monthrange(dd_end.year, dd_end.month)[1]
    return f"{dd_end.year}-{dd_end.month}-{last_day}"


# ---------------------------------------------------------------------------
# DataFrame slicing
# ---------------------------------------------------------------------------

def slice_by_date_and_country(
    df: pd.DataFrame,
    start_date,
    end_date,
    country_value: str = "",
) -> pd.DataFrame:
    """Slice a date-sorted daily DataFrame using O(log N) searchsorted and optional country filter."""
    dates = df["date"].to_numpy()
    lo = (
        int(np.searchsorted(dates, pd.Timestamp(str(start_date)[:10]).to_datetime64(), side="left"))
        if start_date
        else 0
    )
    hi = (
        int(np.searchsorted(dates, pd.Timestamp(str(end_date)[:10]).to_datetime64(), side="right"))
        if end_date
        else len(df)
    )
    sliced = df.iloc[lo:hi]
    if country_value:
        return sliced[sliced["countryCode"] == country_value]
    return sliced


# ---------------------------------------------------------------------------
# Figure layout & Dash Patch helpers
# ---------------------------------------------------------------------------

def apply_date_xaxis(fig, start_date: str, new_end_date: str) -> None:
    """Apply the standard date x-axis with range clipping and no slider."""
    fig.update_layout(
        xaxis=dict(
            autorangeoptions=dict(
                clipmin=start_date,
                clipmax=new_end_date,
            ),
            rangeslider=dict(visible=False),
            type="date",
        )
    )


def apply_standard_legend(fig, legend_fontsize: int) -> None:
    """Pin the legend above the chart area (bottom-left anchor)."""
    fig.update_layout(
        legend=dict(
            yanchor="bottom",
            y=1.00,
            xanchor="left",
            x=0.9,
            font=dict(size=legend_fontsize),
        )
    )


def add_incomplete_data_annotations(fig, anno_dates, day_shift, anno_y, fontsize) -> None:
    """Add vertical 'incomplete data' text annotations for each flagged date."""
    for dd in anno_dates:
        fig.add_annotation(
            x=dd + day_shift,
            y=anno_y,
            text="incomplete data",
            showarrow=False,
            xanchor="center",
            yanchor="bottom",
            textangle=-90,
            font=dict(size=fontsize),
        )


def build_users_layout_patch(
    triggered_id: str | None,
    start_date: str,
    new_end_date: str,
    label_fontsize: int,
    legend_fontsize: int,
    x_tick_fontsize: int,
    y_tick_fontsize: int,
    has_secondary_y: bool = False,
) -> Patch | None:
    """Return a partial Dash Patch for UI-only Users-tab updates, or None for full rebuild."""
    if triggered_id == "date-picker":
        from dash import Patch

        patch = Patch()
        patch["layout"]["xaxis"]["autorangeoptions"]["clipmin"] = start_date
        patch["layout"]["xaxis"]["autorangeoptions"]["clipmax"] = new_end_date
        return patch

    if triggered_id in (
        "label-fontsize",
        "legend-fontsize",
        "x-tick-fontsize",
        "y-tick-fontsize",
    ):
        from dash import Patch

        patch = Patch()
        patch["layout"]["xaxis"]["title"]["font"]["size"] = label_fontsize
        patch["layout"]["xaxis"]["tickfont"]["size"] = x_tick_fontsize
        patch["layout"]["yaxis"]["title"]["font"]["size"] = label_fontsize
        patch["layout"]["yaxis"]["tickfont"]["size"] = y_tick_fontsize
        if has_secondary_y:
            patch["layout"]["yaxis2"]["title"]["font"]["size"] = label_fontsize
            patch["layout"]["yaxis2"]["tickfont"]["size"] = y_tick_fontsize
        patch["layout"]["legend"]["font"]["size"] = legend_fontsize
        return patch

    return None
