"""
charts.py — Pure Plotly figure builders for the CARTA telemetry dashboard.

All functions take pre-aggregated DataFrames/arrays and return `go.Figure`
instances without depending on Dash callbacks or global app state.
"""

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from constants import (
    PLOT_ACTION_NAMES,
    SHAPE_BIN_CENTERS,
    SHAPE_NUM_BINS,
    SHOWED_COUNTRY_NUM,
    SIZE_LABELS,
    USERS_CHART_SPECS,
)
from helpers import (
    add_incomplete_data_annotations,
    apply_date_xaxis,
    apply_standard_legend,
    get_period_params,
    slice_by_date_and_country,
)

_FONT_FAMILY = (
    'Inter, -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif'
)


def _is_dark_theme(theme: str) -> bool:
    return theme == "cyborg"


def _apply_transparent_surface(fig: go.Figure, theme: str) -> go.Figure:
    """Apply transparent chart canvas and clean typography matching the app theme."""
    dark = _is_dark_theme(theme)
    fig.update_layout(
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(
            family=_FONT_FAMILY,
            color="#e2e8f0" if dark else "#0f172a",
        ),
    )
    return fig


def top_n_with_others(
    counts: pd.Series,
    top_n: int,
    label_col: str,
    others_label: str = "Others",
) -> pd.DataFrame:
    """Keep top-N positive entries in a count Series and collapse the rest into one row."""
    positive = counts[counts > 0].sort_values(ascending=False)
    top = positive.iloc[:top_n]
    rest_sum = int(positive.iloc[top_n:].sum())

    df = top.reset_index()
    df.columns = [label_col, "count"]
    if rest_sum > 0:
        df = pd.concat(
            [df, pd.DataFrame({label_col: [others_label], "count": [rest_sum]})],
            ignore_index=True,
        )
    return df


def _style_donut_pie(
    fig: go.Figure,
    title: str,
    theme: str,
    textinfo: str = "percent",
    pie_domain_x: tuple[float, float] = (0.0, 0.66),
    legend_x: float = 0.70,
) -> go.Figure:
    """Apply consistent fixed-domain inside-label donut styling with a side legend."""
    fig.update_traces(
        insidetextorientation="horizontal",
        textposition="inside",
        textinfo=textinfo,
        automargin=False,
        domain=dict(x=list(pie_domain_x), y=[0.0, 1.0]),
    )
    fig.update_layout(
        title_text=title,
        template=theme,
        showlegend=True,
        legend=dict(
            orientation="v",
            yanchor="middle",
            y=0.5,
            xanchor="left",
            x=legend_x,
            font=dict(size=12),
        ),
        uniformtext=dict(minsize=11, mode="hide"),
        margin={"r": 16, "t": 52, "l": 16, "b": 16},
    )
    return _apply_transparent_surface(fig, theme)


# ---------------------------------------------------------------------------
# Country tab figures
# ---------------------------------------------------------------------------


def build_country_map_figure(
    country_daily_df: pd.DataFrame, start_date, end_date, theme: str
) -> go.Figure:
    """Build the scatter_geo map of user counts by country."""
    dark = _is_dark_theme(theme)
    sliced = slice_by_date_and_country(country_daily_df, start_date, end_date)
    countries = (
        sliced.groupby(["country", "iso_alpha"], observed=True)["count"]
        .sum()
        .reset_index()
    )
    countries = countries[countries["count"] > 0]
    fig = px.scatter_geo(
        countries,
        locations="iso_alpha",
        hover_name="country",
        size="count",
        projection="natural earth",
        size_max=20,
        template=theme,
        color_discrete_sequence=["#38bdf8" if dark else "#2563eb"],
    )
    fig.update_geos(
        showcountries=True,
        bgcolor="rgba(0,0,0,0)",
        showframe=False,
        landcolor="#1e293b" if dark else "#f1f5f9",
        countrycolor="rgba(148, 163, 184, 0.35)",
        coastlinecolor="rgba(148, 163, 184, 0.45)",
    )
    fig.update_layout(
        title_text="Geographic distribution",
        margin={"r": 8, "t": 52, "l": 8, "b": 8},
    )
    return _apply_transparent_surface(fig, theme)


def build_country_pie_figure(
    country_daily_df: pd.DataFrame, start_date, end_date, theme: str
) -> go.Figure:
    """Build the top-N country donut pie chart."""
    sliced = slice_by_date_and_country(country_daily_df, start_date, end_date)
    counts = sliced.groupby("country", observed=True)["count"].sum()
    countries = top_n_with_others(counts, SHOWED_COUNTRY_NUM, "country")

    fig = px.pie(
        countries,
        values="count",
        names="country",
        hole=0.4,
        hover_data=["country"],
        template=theme,
    )
    return _style_donut_pie(
        fig,
        "Top 10 countries",
        theme,
        textinfo="percent",
        pie_domain_x=(0.14, 0.64),
        legend_x=0.68,
    )


def build_other_country_figure(
    country_daily_df: pd.DataFrame, start_date, end_date, theme: str
) -> go.Figure:
    """Build a treemap detailing countries outside the top-N."""
    dark = _is_dark_theme(theme)
    sliced = slice_by_date_and_country(country_daily_df, start_date, end_date)
    counts = (
        sliced.groupby("country", observed=True)["count"]
        .sum()
        .sort_values(ascending=False)
    )
    counts = counts[counts > 0]
    total = counts.sum()
    other_countries = counts.iloc[SHOWED_COUNTRY_NUM:].reset_index()
    other_countries.columns = ["country", "count"]

    if other_countries.empty or total <= 0:
        fig = go.Figure()
        fig.update_layout(
            title_text="Details of others",
            template=theme,
            margin={"r": 12, "t": 52, "l": 12, "b": 12},
        )
        return _apply_transparent_surface(fig, theme)

    other_countries["pct"] = other_countries["count"] / total * 100
    fig = px.treemap(
        other_countries,
        path=["country"],
        values="count",
        custom_data=["pct"],
        template=theme,
    )
    fig.update_traces(
        root_color="rgba(0,0,0,0)",
        texttemplate="<b>%{label}</b><br>%{value:,} (%{customdata[0]:.2f}%)",
        hovertemplate=(
            "<b>%{label}</b><br>"
            "Computers: %{value:,}<br>"
            "Share of total: %{customdata[0]:.2f}%<extra></extra>"
        ),
        marker=dict(
            line=dict(
                width=1,
                color="#0b1120" if dark else "#ffffff",
            )
        ),
    )
    fig.update_layout(
        title_text=f"Details of others ({len(other_countries)} countries)",
        uniformtext=dict(minsize=10, mode="hide"),
        margin={"r": 12, "t": 52, "l": 12, "b": 12},
    )
    return _apply_transparent_surface(fig, theme)


# ---------------------------------------------------------------------------
# Users tab figure (unified builder for all 4 metrics)
# ---------------------------------------------------------------------------


def build_users_timeseries_figure(
    metric: str,
    dates: pd.DatetimeIndex,
    counts: np.ndarray,
    cum_counts: np.ndarray,
    start_date: str,
    new_end_date: str,
    period_value: str,
    anno_dates: pd.DatetimeIndex,
    label_fontsize: int,
    legend_fontsize: int,
    x_tick_fontsize: int,
    y_tick_fontsize: int,
    theme: str,
) -> go.Figure:
    """Build a Users-tab time-series bar chart (with optional cumulative secondary line)."""
    dark = _is_dark_theme(theme)
    spec = USERS_CHART_SPECS[metric]
    _, fontsize, anno_y, day_shift = get_period_params(period_value)
    x_vals = dates + day_shift
    has_secondary_y = spec["secondary_y_title"] is not None

    bar_color = "#38bdf8" if dark else "#2563eb"
    line_color = "#fb7185" if dark else "#e11d48"

    if has_secondary_y:
        fig = make_subplots(specs=[[{"secondary_y": True}]])
        fig.add_trace(
            go.Bar(
                x=x_vals,
                y=counts,
                name=spec["bar_name"],
                marker_color=bar_color,
            ),
            secondary_y=False,
        )
        fig.add_trace(
            go.Scatter(
                x=x_vals,
                y=cum_counts,
                mode="lines",
                name="cumulative",
                line=dict(color=line_color, width=2.5),
            ),
            secondary_y=True,
        )
    else:
        fig = go.Figure()
        fig.add_trace(
            go.Bar(
                x=x_vals,
                y=counts,
                name=spec["bar_name"],
                marker_color=bar_color,
            )
        )

    fig.update_layout(
        title_text=spec["title"],
        template=theme,
        hovermode="x unified",
        margin={"r": 24, "t": 64, "l": 64, "b": 48},
    )
    apply_date_xaxis(fig, start_date, new_end_date)

    primary_y_kwargs = dict(
        title_text=spec["y_title"],
        gridcolor="rgba(148, 163, 184, 0.22)",
        title_font=dict(size=label_fontsize),
        tickfont=dict(size=y_tick_fontsize),
    )
    if has_secondary_y:
        fig.update_yaxes(secondary_y=False, **primary_y_kwargs)
        fig.update_yaxes(
            title_text=spec["secondary_y_title"],
            color=line_color,
            secondary_y=True,
            gridcolor="rgba(244, 63, 94, 0.18)",
            title_font=dict(size=label_fontsize),
            tickfont=dict(size=y_tick_fontsize),
        )
    else:
        fig.update_yaxes(**primary_y_kwargs)

    fig.update_xaxes(
        rangeselector_y=1.0,
        rangeselector_x=0.5,
        gridcolor="rgba(148, 163, 184, 0.14)",
        title_font=dict(size=label_fontsize),
        tickfont=dict(size=x_tick_fontsize),
    )
    apply_standard_legend(fig, legend_fontsize)
    add_incomplete_data_annotations(fig, anno_dates, day_shift, anno_y, fontsize)
    return _apply_transparent_surface(fig, theme)


# ---------------------------------------------------------------------------
# Versions and OS tab figures
# ---------------------------------------------------------------------------


def build_version_pie_figure(
    sessions_daily_df: pd.DataFrame,
    start_date,
    end_date,
    country_value: str,
    theme: str,
) -> go.Figure:
    """Build the CARTA version distribution donut chart (top 5 + Others)."""
    sliced = slice_by_date_and_country(
        sessions_daily_df, start_date, end_date, country_value
    )
    counts = sliced.groupby("version", observed=True)["count"].sum()
    versions = top_n_with_others(counts, 5, "version")

    fig = px.pie(
        versions,
        values="count",
        names="version",
        hole=0.4,
        template=theme,
    )
    return _style_donut_pie(fig, "Version distribution", theme)


def build_os_pie_figure(
    sessions_daily_df: pd.DataFrame,
    start_date,
    end_date,
    country_value: str,
    theme: str,
) -> go.Figure:
    """Build the backend platform distribution donut chart."""
    sliced = slice_by_date_and_country(
        sessions_daily_df, start_date, end_date, country_value
    )
    platform_counts = (
        sliced.groupby("backendPlatform", observed=True)["count"]
        .sum()
        .reset_index()
    )
    platform_counts = platform_counts[platform_counts["count"] > 0]

    fig = px.pie(
        platform_counts,
        values="count",
        names="backendPlatform",
        hole=0.4,
        template=theme,
    )
    return _style_donut_pie(fig, "Platform distribution", theme)


def build_os_detail_sunburst_figure(
    sessions_daily_df: pd.DataFrame,
    start_date,
    end_date,
    country_value: str,
    theme: str,
) -> go.Figure:
    """Build the Linux/macOS OS and OS-version sunburst chart."""
    sliced = slice_by_date_and_country(
        sessions_daily_df, start_date, end_date, country_value
    )
    valid = sliced[
        sliced["version"].notna()
        & sliced["backendPlatform"].isin(["Linux", "macOS"])
    ]
    grouped = valid.groupby(
        ["backendPlatform", "OS", "OS_version"], observed=True
    )["count"].sum()
    grouped = grouped[grouped > 0]

    version_labels, version_values, os_array, platform_array = [], [], [], []
    platforms = grouped.index.get_level_values("backendPlatform")

    if "Linux" in platforms:
        linux_counts = grouped.xs("Linux", level="backendPlatform")
        linux_os_totals = (
            linux_counts.groupby(level="OS", observed=True)
            .sum()
            .sort_values(ascending=False)
        )
        showed_linux_num = min(len(linux_os_totals), 3)

        for i in range(showed_linux_num):
            os_key = linux_os_totals.index[i]
            ver_counts = linux_counts.xs(os_key, level="OS").sort_values(
                ascending=False
            )
            showed_num = min(len(ver_counts), 3)

            version_labels += ver_counts.index[:showed_num].tolist() + ["others"]
            version_values += ver_counts.iloc[:showed_num].tolist() + [
                int(ver_counts.iloc[showed_num:].sum())
            ]
            os_array += [os_key] * (showed_num + 1)
            platform_array += ["Linux"] * (showed_num + 1)

        version_labels += [None]
        os_array += ["others"]
        version_values += [int(linux_os_totals.iloc[showed_linux_num:].sum())]
        platform_array += ["Linux"]

    if "macOS" in platforms:
        mac_counts = grouped.xs("macOS", level="backendPlatform")
        if "macOS" in mac_counts.index.get_level_values("OS"):
            ver_counts = mac_counts.xs("macOS", level="OS").sort_values(
                ascending=False
            )
            showed_num = min(len(ver_counts), 3)

            version_labels += ver_counts.index[:showed_num].tolist() + ["others"]
            version_values += ver_counts.iloc[:showed_num].tolist() + [
                int(ver_counts.iloc[showed_num:].sum())
            ]
            os_array += ["macOS"] * (showed_num + 1)
            platform_array += ["macOS"] * (showed_num + 1)

    if not version_values:
        fig = go.Figure()
        fig.update_layout(
            template=theme,
            showlegend=False,
            height=580,
            margin={"t": 24, "b": 20, "l": 16, "r": 16},
        )
        return _apply_transparent_surface(fig, theme)

    df = pd.DataFrame(
        dict(
            os=os_array,
            version=version_labels,
            count=version_values,
            platform=platform_array,
        )
    )
    fig = px.sunburst(
        df, path=["platform", "os", "version"], values="count", template=theme
    )
    fig.update_layout(
        showlegend=False,
        height=580,
        margin={"t": 24, "b": 20, "l": 16, "r": 16},
    )
    return _apply_transparent_surface(fig, theme)


# ---------------------------------------------------------------------------
# Files and Actions tab figures
# ---------------------------------------------------------------------------


def build_file_type_pie_figure(
    files_daily_df: pd.DataFrame,
    start_date,
    end_date,
    country_value: str,
    theme: str,
) -> go.Figure:
    """Build the file-type distribution donut chart."""
    sliced = slice_by_date_and_country(
        files_daily_df, start_date, end_date, country_value
    )
    file_types = (
        sliced.groupby("file_type", observed=True)["count"].sum().reset_index()
    )
    file_types = file_types[file_types["count"] > 0]

    fig = go.Figure(
        go.Pie(
            name="",
            values=file_types["count"],
            labels=file_types["file_type"],
            text=file_types["file_type"],
            hole=0.4,
        )
    )
    return _style_donut_pie(fig, "File types distribution", theme)


def build_file_size_pie_figure(
    files_daily_df: pd.DataFrame,
    start_date,
    end_date,
    country_value: str,
    theme: str,
) -> go.Figure:
    """Build the file-size distribution donut chart."""
    sliced = slice_by_date_and_country(
        files_daily_df, start_date, end_date, country_value
    )
    size_counts = (
        sliced.groupby("size_label", observed=True)["count"]
        .sum()
        .reindex(SIZE_LABELS)
        .dropna()
    )
    size_counts = size_counts[size_counts > 0]
    labels = size_counts.index.astype(str)

    fig = go.Figure(
        go.Pie(
            name="",
            values=size_counts.to_numpy(),
            labels=labels,
            text=labels,
            hole=0.4,
        )
    )
    return _style_donut_pie(fig, "File size distribution", theme)


def build_file_size_bar_figure(
    files_daily_df: pd.DataFrame,
    start_date,
    end_date,
    country_value: str,
    theme: str,
) -> go.Figure:
    """Build the stacked percentage bar chart of file size by file type."""
    sliced = slice_by_date_and_country(
        files_daily_df, start_date, end_date, country_value
    )
    ct = (
        sliced.groupby(["file_type", "size_label"], observed=True)["count"]
        .sum()
        .unstack(fill_value=0)
    )

    fig = go.Figure()
    for sl in SIZE_LABELS:
        if sl in ct.columns:
            series = ct[sl][ct[sl] > 0]
            y_vals = series.index.astype(str)
            x_vals = series.to_numpy()
        else:
            y_vals = []
            x_vals = []
        fig.add_trace(
            go.Bar(
                y=y_vals,
                x=x_vals,
                name=sl,
                orientation="h",
                text=sl,
            )
        )
    fig.update_layout(
        barmode="stack",
        barnorm="percent",
        template=theme,
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        margin={"r": 16, "t": 56, "l": 80, "b": 44},
    )
    fig.update_xaxes(title_text="%", gridcolor="rgba(148, 163, 184, 0.2)")
    return _apply_transparent_surface(fig, theme)


def build_file_shape_figure(
    file_shape_daily_df: pd.DataFrame,
    start_date,
    end_date,
    country_value: str,
    theme: str,
) -> go.Figure:
    """Build the dual 25x25 heatmap of 3D cube spatial & channel dimensions."""
    sliced = slice_by_date_and_country(
        file_shape_daily_df, start_date, end_date, country_value
    )

    h_xy = np.zeros((SHAPE_NUM_BINS, SHAPE_NUM_BINS), dtype=np.int64)
    h_xz = np.zeros((SHAPE_NUM_BINS, SHAPE_NUM_BINS), dtype=np.int64)

    xy = sliced[sliced["plane"] == "xy"]
    if not xy.empty:
        np.add.at(
            h_xy,
            (xy["y_bin"].to_numpy(), xy["x_bin"].to_numpy()),
            xy["count"].to_numpy(),
        )

    xz = sliced[sliced["plane"] == "xz"]
    if not xz.empty:
        np.add.at(
            h_xz,
            (xz["y_bin"].to_numpy(), xz["x_bin"].to_numpy()),
            xz["count"].to_numpy(),
        )

    fig = make_subplots(rows=1, cols=2, horizontal_spacing=0.22)
    fig.add_trace(
        go.Heatmap(
            x=SHAPE_BIN_CENTERS,
            y=SHAPE_BIN_CENTERS,
            z=h_xy,
            colorscale="dense",
            zmin=0,
            colorbar=dict(len=0.95, thickness=14, x=0.405),
        ),
        row=1,
        col=1,
    )
    fig.add_trace(
        go.Scatter(x=[0, 5], y=[0, 5], showlegend=False),
        row=1,
        col=1,
    )
    fig.update_xaxes(title_text="Spatial X pixels [log]", range=[0, 5], row=1, col=1)
    fig.update_yaxes(title_text="Spatial Y pixels [log]", range=[0, 5], row=1, col=1)

    fig.add_trace(
        go.Heatmap(
            x=SHAPE_BIN_CENTERS,
            y=SHAPE_BIN_CENTERS,
            z=h_xz,
            colorscale="dense",
            zmin=0,
            colorbar=dict(len=0.95, thickness=14, x=1.01),
        ),
        row=1,
        col=2,
    )
    fig.update_xaxes(title_text="Spatial X pixels [log]", range=[0, 5], row=1, col=2)
    fig.update_yaxes(title_text="Channels [log]", range=[0, 5], row=1, col=2)

    fig.update_layout(
        template=theme,
        margin={"r": 40, "t": 36, "l": 56, "b": 48},
    )
    return _apply_transparent_surface(fig, theme)


def build_action_bar_figure(
    actions_daily_df: pd.DataFrame,
    start_date,
    end_date,
    country_value: str,
    theme: str,
) -> go.Figure:
    """Build the normalized horizontal stacked bar of telemetry action ratios."""
    sliced = slice_by_date_and_country(
        actions_daily_df, start_date, end_date, country_value
    )
    actions = sliced.groupby("action", observed=True)["count"].sum()

    fig = go.Figure()
    end_session_count = int(actions.get("endSession", 0))
    for action_name in PLOT_ACTION_NAMES:
        action_count = int(actions.get(action_name, 0))
        ratio = action_count / end_session_count if end_session_count > 0 else 0
        fig.add_trace(
            go.Bar(
                y=["action"],
                x=[ratio],
                name=action_name,
                orientation="h",
                text=[action_name],
            )
        )
    fig.update_layout(
        barmode="stack",
        barnorm="percent",
        template=theme,
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        margin={"r": 16, "t": 56, "l": 64, "b": 44},
    )
    fig.update_xaxes(title_text="%", gridcolor="rgba(148, 163, 184, 0.2)")
    return _apply_transparent_surface(fig, theme)
