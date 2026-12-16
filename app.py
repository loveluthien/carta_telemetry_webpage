"""
app.py — Dash application instance.

Kept in its own module so that both `callbacks.py` and `main.py` can import
`app` without creating a circular dependency.
"""

import importlib.util
import json
import os

import dash
import plotly.io as pio
from flask import Response, send_from_directory


def _load_figure_templates(themes: list[str]) -> None:
    """Register Plotly Bootstrap templates without importing dash_bootstrap_templates.aio (which injects inline JS)."""
    spec = importlib.util.find_spec("dash_bootstrap_templates")
    if spec is None or not spec.submodule_search_locations:
        raise ImportError("dash_bootstrap_templates package not found")
    tpl_dir = os.path.join(spec.submodule_search_locations[0], "templates")
    for theme in themes:
        with open(os.path.join(tpl_dir, f"{theme}.json"), encoding="utf-8") as f:
            pio.templates[theme] = json.load(f)
    pio.templates.default = themes[0]


_load_figure_templates(["cosmo", "cyborg"])

URL_BASE_PATHNAME = "/dash-telemetry/"
_THEMES_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "themes")


class CspSafeDash(dash.Dash):
    """Dash subclass that loads the renderer bootstrap externally (no inline JS)."""

    def interpolate_index(self, **kwargs):
        prefix = self.config.requests_pathname_prefix
        kwargs["renderer"] = (
            f'<script id="_dash-renderer" type="application/javascript" '
            f'src="{prefix}_dash-init.js"></script>'
        )
        return super().interpolate_index(**kwargs)


app = CspSafeDash(
    __name__,
    title="CARTA Telemetry",
    url_base_pathname=URL_BASE_PATHNAME,
    external_stylesheets=[f"{URL_BASE_PATHNAME}_themes/cosmo.min.css"],
    meta_tags=[
        {"name": "viewport", "content": "width=device-width, initial-scale=1"},
        {"name": "color-scheme", "content": "light dark"},
    ],
)
server = app.server  # expose Flask server for gunicorn


@server.route(f"{URL_BASE_PATHNAME}_dash-init.js")
def _serve_dash_init():
    return Response(
        "var renderer = new DashRenderer();\n",
        mimetype="application/javascript",
    )


@server.route(f"{URL_BASE_PATHNAME}_themes/<path:filename>")
def _serve_theme_css(filename):
    return send_from_directory(_THEMES_DIR, filename)
