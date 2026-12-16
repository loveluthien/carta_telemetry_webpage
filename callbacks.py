"""
callbacks.py — Dash callback wiring for the CARTA telemetry dashboard.

Importing this module registers all callbacks with the `app` instance as a
side-effect (standard Dash pattern for multi-file apps).
"""

from datetime import datetime, timedelta

from dash import Input, Output, State, ctx, dcc, html, no_update
from dash_bootstrap_templates import ThemeSwitchAIO

from charts import (
    build_action_bar_figure,
    build_country_map_figure,
    build_country_pie_figure,
    build_file_shape_figure,
    build_file_size_bar_figure,
    build_file_size_pie_figure,
    build_file_type_pie_figure,
    build_os_detail_sunburst_figure,
    build_os_pie_figure,
    build_other_country_figure,
    build_users_timeseries_figure,
    build_version_pie_figure,
)
from constants import USERS_CHART_SPECS
from data import (
    MISSING_DATA_ANNOTATIONS,
    USERS_TIMESERIES,
    actions_daily_df,
    country_daily_df,
    file_shape_daily_df,
    files_daily_df,
    sessions_daily_df,
    users_max_date,
    users_min_date,
)
from helpers import (
    build_users_layout_patch,
    compute_end_date,
    get_period_params,
    get_theme,
)
from layout import (
    GRAPH_CONFIG,
    OPT_IN_DISCLAIMER,
    OPT_IN_PCT,
    country_tab,
    file_tab,
    home_tab,
    users_tab,
    version_os_tab,
)

# Import app last to avoid circular import
from app import app

_DATE_THEME_INPUTS = [
    Input("date-picker", "start_date"),
    Input("date-picker", "end_date"),
    Input(ThemeSwitchAIO.ids.switch("theme"), "value"),
]

_FILTERED_CHART_INPUTS = [
    Input("date-picker", "start_date"),
    Input("date-picker", "end_date"),
    Input("country-item", "value"),
    Input(ThemeSwitchAIO.ids.switch("theme"), "value"),
]

_USERS_CHART_INPUTS = [
    Input("date-picker", "start_date"),
    Input("date-picker", "end_date"),
    Input("period-radio-item", "value"),
    Input("country-item", "value"),
    Input("label-fontsize", "value"),
    Input("legend-fontsize", "value"),
    Input("x-tick-fontsize", "value"),
    Input("y-tick-fontsize", "value"),
    Input(ThemeSwitchAIO.ids.switch("theme"), "value"),
]


# ---------------------------------------------------------------------------
# Tab routers
# ---------------------------------------------------------------------------


@app.callback(
    Output("tabs-content", "children"),
    Input("tabs-selection", "value"),
)
def render_content(tab):
    if tab == "country_tab":
        return country_tab
    elif tab == "users_tab":
        return users_tab
    elif tab == "version_os_tab":
        return version_os_tab
    elif tab == "file_tab":
        return file_tab
    return home_tab


@app.callback(
    Output("tabs-counts-content", "children"),
    Input("tabs-counts-selection", "value"),
)
def render_counts_content(tab):
    if tab == "unique-IP_tab":
        graph_id = "users-unique-IP"
        note = "Every IP recorded only once since the telemetry started"
    elif tab == "uuid_tab":
        graph_id = "users-uuid"
        note = "Unique ID for each computer"
    elif tab == "active-IP_tab":
        graph_id = "users-active-IP"
        note = "Unduplicated IPs recorded during the selected period (monthly, weekly, daily)"
    else:
        graph_id = "users-session"
        note = f"Session numbers are from {OPT_IN_PCT} users allowing to share the telemetry data"

    return html.Div(
        [
            html.Div(
                dcc.Graph(id=graph_id, config=GRAPH_CONFIG),
                className="chart-card chart-card-tall",
            ),
            html.Div(dcc.Markdown(note), className="tab-caption"),
        ],
        className="tab-stack",
    )


@app.callback(
    Output("tabs-versions-content", "children"),
    Input("tabs-versions-selection", "value"),
)
def render_versions(tab):
    if tab == "version_basic_tab":
        return html.Div(
            [
                html.Div(
                    [
                        html.Div(
                            dcc.Graph(id="version-pie", config=GRAPH_CONFIG),
                            className="chart-card",
                        ),
                        html.Div(
                            dcc.Graph(id="os-pie", config=GRAPH_CONFIG),
                            className="chart-card",
                        ),
                    ],
                    className="charts-grid-2",
                ),
                html.Div(
                    dcc.Markdown(
                        f"Platform distribution is based on data from {OPT_IN_DISCLAIMER}"
                    ),
                    className="tab-caption",
                ),
            ],
            className="tab-stack",
        )
    return html.Div(
        [
            html.Div(
                dcc.Graph(id="os_detail-pie", config=GRAPH_CONFIG),
                className="chart-card chart-card-sunburst",
            ),
            html.Div(
                dcc.Markdown(f"Data from {OPT_IN_DISCLAIMER}"),
                className="tab-caption",
            ),
        ],
        className="tab-stack",
    )


@app.callback(
    Output("tabs-files-content", "children"),
    Input("tabs-files-selection", "value"),
)
def render_files(tab):
    if tab == "file_size_tab":
        return html.Div(
            [
                html.Div(
                    [
                        html.Div(
                            dcc.Graph(id="file-type-pie", config=GRAPH_CONFIG),
                            className="chart-card",
                        ),
                        html.Div(
                            dcc.Graph(id="file-size-pie", config=GRAPH_CONFIG),
                            className="chart-card",
                        ),
                    ],
                    className="charts-grid-2",
                ),
                html.Div(
                    dcc.Graph(id="file-size-bar", config=GRAPH_CONFIG),
                    className="chart-card",
                ),
                html.Div(
                    dcc.Markdown(
                        f"All figures on this tab are based on data from {OPT_IN_DISCLAIMER}"
                    ),
                    className="tab-caption",
                ),
            ],
            className="tab-stack",
        )
    elif tab == "file_shape_tab":
        return html.Div(
            [
                html.Div(
                    dcc.Graph(id="file-shape", config=GRAPH_CONFIG),
                    className="chart-card chart-card-tall",
                ),
                html.Div(
                    dcc.Markdown(
                        f"All figures on this tab are based on data from {OPT_IN_DISCLAIMER}"
                    ),
                    className="tab-caption",
                ),
            ],
            className="tab-stack",
        )
    return html.Div(
        [
            html.Div(
                dcc.Graph(id="action-bar", config=GRAPH_CONFIG),
                className="chart-card",
            ),
            html.Div(
                dcc.Markdown(f"Data from {OPT_IN_DISCLAIMER}"),
                className="tab-caption",
            ),
        ],
        className="tab-stack",
    )


# ---------------------------------------------------------------------------
# Date range quick-select buttons
# ---------------------------------------------------------------------------


@app.callback(
    [Output("date-picker", "start_date"), Output("date-picker", "end_date")],
    [
        Input("btn-today", "n_clicks"),
        Input("btn-last-1m", "n_clicks"),
        Input("btn-last-3m", "n_clicks"),
        Input("btn-last-6m", "n_clicks"),
        Input("btn-last-1y", "n_clicks"),
        Input("btn-all", "n_clicks"),
    ],
    [State("date-picker", "start_date"), State("date-picker", "end_date")],
    prevent_initial_call=True,
)
def set_date_range(n_today, n_1m, n_3m, n_6m, n_1y, n_all, start_date, end_date):
    today_str = datetime.today().strftime("%Y-%m-%d")
    triggered_id = ctx.triggered_id

    if triggered_id == "btn-today":
        return start_date, today_str
    elif triggered_id == "btn-last-1m":
        return (datetime.today() - timedelta(days=30)).strftime("%Y-%m-%d"), today_str
    elif triggered_id == "btn-last-3m":
        return (datetime.today() - timedelta(days=90)).strftime("%Y-%m-%d"), today_str
    elif triggered_id == "btn-last-6m":
        return (datetime.today() - timedelta(days=180)).strftime("%Y-%m-%d"), today_str
    elif triggered_id == "btn-last-1y":
        return (datetime.today() - timedelta(days=365)).strftime("%Y-%m-%d"), today_str
    elif triggered_id == "btn-all":
        return users_min_date, users_max_date
    return no_update, no_update


# ---------------------------------------------------------------------------
# Theme wrapper class
# ---------------------------------------------------------------------------


@app.callback(
    Output("app-theme-wrapper", "className"),
    Input(ThemeSwitchAIO.ids.switch("theme"), "value"),
)
def toggle_theme_class(toggle):
    return "" if toggle else "dark-mode"


# ---------------------------------------------------------------------------
# Country tab figures
# ---------------------------------------------------------------------------


@app.callback(Output("country-map", "figure"), _DATE_THEME_INPUTS)
def update_country_map_chart(start_date, end_date, toggle):
    return build_country_map_figure(country_daily_df, start_date, end_date, get_theme(toggle))


@app.callback(Output("country-pie", "figure"), _DATE_THEME_INPUTS)
def update_country_pie_chart(start_date, end_date, toggle):
    return build_country_pie_figure(country_daily_df, start_date, end_date, get_theme(toggle))


@app.callback(Output("country-other", "figure"), _DATE_THEME_INPUTS)
def update_other_country_chart(start_date, end_date, toggle):
    return build_other_country_figure(country_daily_df, start_date, end_date, get_theme(toggle))


# ---------------------------------------------------------------------------
# Users tab figures
# ---------------------------------------------------------------------------


def _update_users_chart(
    metric,
    start_date,
    end_date,
    period_value,
    country_value,
    label_fontsize,
    legend_fontsize,
    x_tick_fontsize,
    y_tick_fontsize,
    toggle,
):
    new_end_date = compute_end_date(end_date)
    has_secondary_y = USERS_CHART_SPECS[metric]["secondary_y_title"] is not None
    patch = build_users_layout_patch(
        ctx.triggered_id,
        start_date,
        new_end_date,
        label_fontsize,
        legend_fontsize,
        x_tick_fontsize,
        y_tick_fontsize,
        has_secondary_y=has_secondary_y,
    )
    if patch is not None:
        return patch

    period, _, _, _ = get_period_params(period_value)
    dates, counts, cum_counts = USERS_TIMESERIES[
        (metric, country_value or "ALL", period_value)
    ]
    return build_users_timeseries_figure(
        metric=metric,
        dates=dates,
        counts=counts,
        cum_counts=cum_counts,
        start_date=start_date,
        new_end_date=new_end_date,
        period_value=period_value,
        anno_dates=MISSING_DATA_ANNOTATIONS[period],
        label_fontsize=label_fontsize,
        legend_fontsize=legend_fontsize,
        x_tick_fontsize=x_tick_fontsize,
        y_tick_fontsize=y_tick_fontsize,
        theme=get_theme(toggle),
    )


@app.callback(Output("users-unique-IP", "figure"), _USERS_CHART_INPUTS)
def update_users_unique_IP_chart(
    start_date, end_date, period_value, country_value,
    label_fontsize, legend_fontsize, x_tick_fontsize, y_tick_fontsize, toggle,
):
    return _update_users_chart(
        "unique_ip", start_date, end_date, period_value, country_value,
        label_fontsize, legend_fontsize, x_tick_fontsize, y_tick_fontsize, toggle,
    )


@app.callback(Output("users-uuid", "figure"), _USERS_CHART_INPUTS)
def update_users_uuid_chart(
    start_date, end_date, period_value, country_value,
    label_fontsize, legend_fontsize, x_tick_fontsize, y_tick_fontsize, toggle,
):
    return _update_users_chart(
        "uuid", start_date, end_date, period_value, country_value,
        label_fontsize, legend_fontsize, x_tick_fontsize, y_tick_fontsize, toggle,
    )


@app.callback(Output("users-active-IP", "figure"), _USERS_CHART_INPUTS)
def update_users_active_IP_chart(
    start_date, end_date, period_value, country_value,
    label_fontsize, legend_fontsize, x_tick_fontsize, y_tick_fontsize, toggle,
):
    return _update_users_chart(
        "active_ip", start_date, end_date, period_value, country_value,
        label_fontsize, legend_fontsize, x_tick_fontsize, y_tick_fontsize, toggle,
    )


@app.callback(Output("users-session", "figure"), _USERS_CHART_INPUTS)
def update_users_session_chart(
    start_date, end_date, period_value, country_value,
    label_fontsize, legend_fontsize, x_tick_fontsize, y_tick_fontsize, toggle,
):
    return _update_users_chart(
        "session", start_date, end_date, period_value, country_value,
        label_fontsize, legend_fontsize, x_tick_fontsize, y_tick_fontsize, toggle,
    )


# ---------------------------------------------------------------------------
# Versions and OS tab figures
# ---------------------------------------------------------------------------


@app.callback(Output("version-pie", "figure"), _FILTERED_CHART_INPUTS)
def update_version_pie_chart(start_date, end_date, country_value, toggle):
    return build_version_pie_figure(
        sessions_daily_df, start_date, end_date, country_value, get_theme(toggle)
    )


@app.callback(Output("os-pie", "figure"), _FILTERED_CHART_INPUTS)
def update_os_pie_chart(start_date, end_date, country_value, toggle):
    return build_os_pie_figure(
        sessions_daily_df, start_date, end_date, country_value, get_theme(toggle)
    )


@app.callback(Output("os_detail-pie", "figure"), _FILTERED_CHART_INPUTS)
def update_os_detail_pie_chart(start_date, end_date, country_value, toggle):
    return build_os_detail_sunburst_figure(
        sessions_daily_df, start_date, end_date, country_value, get_theme(toggle)
    )


# ---------------------------------------------------------------------------
# Files and Actions tab figures
# ---------------------------------------------------------------------------


@app.callback(Output("file-type-pie", "figure"), _FILTERED_CHART_INPUTS)
def update_file_pie_chart(start_date, end_date, country_value, toggle):
    return build_file_type_pie_figure(
        files_daily_df, start_date, end_date, country_value, get_theme(toggle)
    )


@app.callback(Output("file-size-pie", "figure"), _FILTERED_CHART_INPUTS)
def update_file_size_pie_chart(start_date, end_date, country_value, toggle):
    return build_file_size_pie_figure(
        files_daily_df, start_date, end_date, country_value, get_theme(toggle)
    )


@app.callback(Output("file-size-bar", "figure"), _FILTERED_CHART_INPUTS)
def update_file_size_bar_chart(start_date, end_date, country_value, toggle):
    return build_file_size_bar_figure(
        files_daily_df, start_date, end_date, country_value, get_theme(toggle)
    )


@app.callback(Output("file-shape", "figure"), _FILTERED_CHART_INPUTS)
def update_file_shape_chart(start_date, end_date, country_value, toggle):
    return build_file_shape_figure(
        file_shape_daily_df, start_date, end_date, country_value, get_theme(toggle)
    )


@app.callback(Output("action-bar", "figure"), _FILTERED_CHART_INPUTS)
def update_action_bar_chart(start_date, end_date, country_value, toggle):
    return build_action_bar_figure(
        actions_daily_df, start_date, end_date, country_value, get_theme(toggle)
    )


# ---------------------------------------------------------------------------
# Clientside: auto-detect OS dark mode on page load
# ---------------------------------------------------------------------------
# The dcc.Store "os-theme-store" fires once on mount with data=None.
# We check window.matchMedia and set the ThemeSwitchAIO value accordingly.
# True  → light (COSMO), False → dark (CYBORG)
app.clientside_callback(
    """
    function(data) {
        var prefersDark = window.matchMedia &&
                          window.matchMedia('(prefers-color-scheme: dark)').matches;
        return !prefersDark;
    }
    """,
    Output(ThemeSwitchAIO.ids.switch("theme"), "value"),
    Input("os-theme-store", "data"),
    prevent_initial_call=False,
)
