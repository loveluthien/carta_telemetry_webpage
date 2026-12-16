"""
layout.py — Dash layout components for the CARTA telemetry dashboard.
"""

from datetime import datetime

import dash_bootstrap_components as dbc
from dash import dcc, html

from app import URL_BASE_PATHNAME
from constants import COUNTRY_OPTIONS
from data import (
    opt_in_frac,
    total_countries,
    total_users,
    users_max_date,
    users_min_date,
)

# ---------------------------------------------------------------------------
# Shared graph configuration & disclaimer text
# ---------------------------------------------------------------------------

GRAPH_CONFIG = {"displaylogo": False, "responsive": True}
COUNTRY_MAP_CONFIG = {**GRAPH_CONFIG, "topojsonURL": f"{URL_BASE_PATHNAME}_themes/"}

OPT_IN_PCT = f"{opt_in_frac * 100:.1f}%"
OPT_IN_DISCLAIMER = f"{OPT_IN_PCT} users who allowed to share the telemetry data"

# ---------------------------------------------------------------------------
# Tab content components
# ---------------------------------------------------------------------------

home_tab = html.Div(
    [
        html.Div(
            [
                html.Span(
                    "TELEMETRY OVERVIEW · SINCE DEC. 2021",
                    className="hero-eyebrow",
                ),
                html.H1("CARTA", className="hero-title"),
                html.H2(
                    f"has been opened on {total_users:,} computers",
                    className="hero-subtitle",
                ),
                html.P(
                    "Anonymous usage telemetry across desktop installations, "
                    "geographic distribution, platform adoption, and cube workloads.",
                    className="hero-description",
                ),
            ],
            className="hero-card",
        ),
        html.Div(
            [
                html.Div(
                    [
                        html.Span("Total Computers", className="kpi-label"),
                        html.Div(f"{total_users:,}", className="kpi-value"),
                        html.Span(
                            "Unique installations since Dec. 2021",
                            className="kpi-meta",
                        ),
                    ],
                    className="kpi-card",
                ),
                html.Div(
                    [
                        html.Span("Telemetry Opt-In", className="kpi-label"),
                        html.Div(OPT_IN_PCT, className="kpi-value"),
                        html.Span(
                            "Users sharing anonymous usage data",
                            className="kpi-meta",
                        ),
                    ],
                    className="kpi-card",
                ),
                html.Div(
                    [
                        html.Span("Global Reach", className="kpi-label"),
                        html.Div(
                            f"{total_countries} countries",
                            className="kpi-value",
                        ),
                        html.Span(
                            f"{users_min_date} to {users_max_date}",
                            className="kpi-meta kpi-dates",
                        ),
                    ],
                    className="kpi-card",
                ),
            ],
            className="kpi-grid",
        ),
        html.Div(
            html.P(
                [
                    "* The statistics is not included the data from the ALMA archive"
                    " and other self deployed servers",
                    html.Br(),
                    f"* {OPT_IN_DISCLAIMER}",
                ],
                className="disclaimer-text",
            ),
            className="disclaimer-card",
        ),
    ],
    className="home-view",
)

country_tab = html.Div(
    [
        html.Div(
            dcc.Graph(id="country-map", config=COUNTRY_MAP_CONFIG),
            className="chart-card",
        ),
        html.Div(
            dcc.Graph(id="country-treemap", config=GRAPH_CONFIG),
            className="chart-card",
        ),
    ],
    className="tab-stack",
)

users_tab = html.Div(
    [
        html.Div(
            [
                html.Div(
                    [
                        html.Span("GRANULARITY", className="control-label"),
                        dbc.RadioItems(
                            options=["monthly", "weekly", "daily"],
                            value="monthly",
                            id="period-radio-item",
                            className="btn-group segmented-group",
                            inputClassName="btn-check",
                            labelClassName="btn btn-outline-primary btn-sm",
                            labelCheckedClassName="active",
                        ),
                    ],
                    className="control-cluster",
                ),
                html.Div(
                    [
                        html.Div(
                            [
                                html.Label("Label", htmlFor="label-fontsize"),
                                dcc.Input(
                                    id="label-fontsize",
                                    type="number",
                                    value=16,
                                    min=8,
                                    max=40,
                                    step=1,
                                    className="font-input",
                                ),
                            ],
                            className="font-pill",
                        ),
                        html.Div(
                            [
                                html.Label("X Tick", htmlFor="x-tick-fontsize"),
                                dcc.Input(
                                    id="x-tick-fontsize",
                                    type="number",
                                    value=12,
                                    min=6,
                                    max=32,
                                    step=1,
                                    className="font-input",
                                ),
                            ],
                            className="font-pill",
                        ),
                        html.Div(
                            [
                                html.Label("Y Tick", htmlFor="y-tick-fontsize"),
                                dcc.Input(
                                    id="y-tick-fontsize",
                                    type="number",
                                    value=12,
                                    min=6,
                                    max=32,
                                    step=1,
                                    className="font-input",
                                ),
                            ],
                            className="font-pill",
                        ),
                        html.Div(
                            [
                                html.Label("Legend", htmlFor="legend-fontsize"),
                                dcc.Input(
                                    id="legend-fontsize",
                                    type="number",
                                    value=14,
                                    min=8,
                                    max=40,
                                    step=1,
                                    className="font-input",
                                ),
                            ],
                            className="font-pill",
                        ),
                    ],
                    className="font-controls-group",
                ),
            ],
            className="users-controls-bar",
        ),
        html.Div(
            [
                html.Div(
                    dcc.Tabs(
                        id="tabs-counts-selection",
                        value="unique-IP_tab",
                        vertical=True,
                        className="sub-tabs",
                        children=[
                            dcc.Tab(label="Unique-IP", value="unique-IP_tab"),
                            dcc.Tab(label="UUID", value="uuid_tab"),
                            dcc.Tab(label="Active-IP", value="active-IP_tab"),
                            dcc.Tab(label="Sessions", value="session_tab"),
                        ],
                    ),
                    className="sidebar-nav",
                ),
                html.Div(id="tabs-counts-content", className="sub-tab-panel"),
            ],
            className="sidebar-layout",
        ),
    ],
    className="tab-stack",
)

version_os_tab = html.Div(
    [
        html.Div(
            [
                html.Div(
                    dcc.Tabs(
                        id="tabs-versions-selection",
                        value="version_basic_tab",
                        vertical=True,
                        className="sub-tabs",
                        children=[
                            dcc.Tab(label="version basic", value="version_basic_tab"),
                            dcc.Tab(label="version detail", value="version_detail_tab"),
                        ],
                    ),
                    className="sidebar-nav",
                ),
                html.Div(id="tabs-versions-content", className="sub-tab-panel"),
            ],
            className="sidebar-layout",
        )
    ],
    className="tab-stack",
)

file_tab = html.Div(
    [
        html.Div(
            [
                html.Div(
                    dcc.Tabs(
                        id="tabs-files-selection",
                        value="file_size_tab",
                        vertical=True,
                        className="sub-tabs",
                        children=[
                            dcc.Tab(label="File size", value="file_size_tab"),
                            dcc.Tab(label="File shape", value="file_shape_tab"),
                            dcc.Tab(label="Action", value="action_tab"),
                        ],
                    ),
                    className="sidebar-nav",
                ),
                html.Div(id="tabs-files-content", className="sub-tab-panel"),
            ],
            className="sidebar-layout",
        )
    ],
    className="tab-stack",
)

# ---------------------------------------------------------------------------
# Header controls
# ---------------------------------------------------------------------------

date_range_button_group = dbc.ButtonGroup(
    [
        dbc.Button("1 month", id="btn-last-1m", n_clicks=0, outline=True, color="secondary", size="sm"),
        dbc.Button("3 month", id="btn-last-3m", n_clicks=0, outline=True, color="secondary", size="sm"),
        dbc.Button("6 month", id="btn-last-6m", n_clicks=0, outline=True, color="secondary", size="sm"),
        dbc.Button("1 year", id="btn-last-1y", n_clicks=0, outline=True, color="secondary", size="sm"),
        dbc.Button("All", id="btn-all", n_clicks=0, outline=True, color="secondary", size="sm"),
    ],
    className="preset-group",
)

country_selection = html.Div(
    [
        dbc.RadioItems(
            options=[
                {"label": label, "value": code} for label, code in COUNTRY_OPTIONS
            ],
            value="",
            id="country-item",
            className="btn-group segmented-group",
            inputClassName="btn-check",
            labelClassName="btn btn-outline-primary btn-sm",
            labelCheckedClassName="active",
        ),
    ],
    className="radio-group",
)

# ---------------------------------------------------------------------------
# serve_layout — called on every page load so end_date is always fresh
# ---------------------------------------------------------------------------


def serve_layout():
    end_date = datetime.today().strftime("%Y-%m-%d")

    layout = html.Div(
        [
            # Fires once on page load (data=None); triggers OS dark-mode detection
            dcc.Store(id="os-theme-store", storage_type="memory"),
            dcc.Store(id="theme-stylesheet-dummy", storage_type="memory"),
            html.Div(
                [
                    html.Header(
                        [
                            html.Div(
                                [
                                    html.Span("CARTA", className="brand-mark"),
                                    html.Div(
                                        [
                                            html.Span(
                                                "Telemetry Dashboard",
                                                className="brand-title",
                                            ),
                                            html.Span(
                                                "Cube Analysis and Rendering Tool for Astronomy",
                                                className="brand-subtitle",
                                            ),
                                        ],
                                        className="brand-text",
                                    ),
                                ],
                                className="brand-block",
                            ),
                            html.Div(
                                html.Span(
                                    [
                                        dbc.Label(
                                            html.Span(
                                                className="theme-icon theme-icon-moon",
                                                **{"aria-hidden": "true"},
                                            ),
                                            html_for="theme-switch",
                                        ),
                                        dbc.Switch(
                                            id="theme-switch",
                                            value=True,
                                            className="d-inline-block ms-1",
                                        ),
                                        dbc.Label(
                                            html.Span(
                                                className="theme-icon theme-icon-sun",
                                                **{"aria-hidden": "true"},
                                            ),
                                            html_for="theme-switch",
                                        ),
                                    ],
                                    className="theme-switch-inner",
                                ),
                                className="theme-toggle-pill",
                            ),
                        ],
                        className="app-header",
                    ),
                    html.Section(
                        [
                            html.Div(
                                [
                                    html.Span("DATE RANGE", className="filter-label"),
                                    html.Div(
                                        [
                                            dcc.DatePickerRange(
                                                id="date-picker",
                                                start_date="2021-12-01",
                                                end_date=end_date,
                                                display_format="YYYY-MM-DD",
                                            ),
                                            dbc.Button(
                                                "Today",
                                                id="btn-today",
                                                n_clicks=0,
                                                outline=True,
                                                color="primary",
                                                size="sm",
                                            ),
                                            date_range_button_group,
                                        ],
                                        className="date-controls-row",
                                    ),
                                ],
                                className="filter-group",
                            ),
                            html.Div(
                                [
                                    html.Span("REGION", className="filter-label"),
                                    country_selection,
                                ],
                                className="filter-group",
                            ),
                        ],
                        className="filter-toolbar",
                    ),
                    html.Nav(
                        dcc.Tabs(
                            id="tabs-selection",
                            value="home_tab",
                            className="main-tabs",
                            children=[
                                dcc.Tab(label="Home", value="home_tab"),
                                dcc.Tab(label="Countries", value="country_tab"),
                                dcc.Tab(label="Users", value="users_tab"),
                                dcc.Tab(label="Versions and OS", value="version_os_tab"),
                                dcc.Tab(label="Files and actions", value="file_tab"),
                            ],
                        ),
                        className="nav-shell",
                    ),
                    html.Main(id="tabs-content", className="main-content"),
                ],
                className="app-shell",
            ),
        ],
        id="app-theme-wrapper",
    )
    return layout
