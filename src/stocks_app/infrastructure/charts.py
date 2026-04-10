"""
#=============================================================================
#  TW Stocks Desktop App charts.py - Plotly chart rendering helpers.
#
#  Purpose
#  -------
#    - Generate HTML for overview, technical, and forecast charts.
#    - Keep plotting logic separate from the PySide6 widgets.
#
#  Origin & Ownership
#  ------------------
#    - System      : TW Stocks Desktop App
#    - Company     : Independent side project
#    - Developer   : Codex
#    - Original use:
#         - Interactive chart rendering for the desktop stock app.
#
#  Notes for Future Developers
#  ---------------------------
#    - Chart helpers return HTML so the presentation layer stays lightweight.
#=============================================================================
"""

from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from stocks_app.domain.models import ForecastBundle


class PlotlyChartBuilder:
    """Build Plotly HTML charts for the desktop application."""

    def _base_config(self) -> dict:
        """Return a shared Plotly config for desktop interactivity."""

        return {
            "displayModeBar": True,
            "displaylogo": False,
            "responsive": True,
            "scrollZoom": True,
            "modeBarButtonsToAdd": ["drawline", "eraseshape"],
        }

    def _apply_time_controls(self, figure: go.Figure) -> None:
        """Apply shared time-range controls to a Plotly figure."""

        figure.update_xaxes(
            rangeselector=dict(
                buttons=[
                    dict(count=1, label="1M", step="month", stepmode="backward"),
                    dict(count=3, label="3M", step="month", stepmode="backward"),
                    dict(count=6, label="6M", step="month", stepmode="backward"),
                    dict(count=1, label="YTD", step="year", stepmode="todate"),
                    dict(count=1, label="1Y", step="year", stepmode="backward"),
                    dict(step="all", label="All"),
                ]
            )
        )

    def candlestick_html(self, frame: pd.DataFrame, overlays: list[str] | None = None) -> str:
        """Return an HTML candlestick chart with optional overlays.

        Args:
            frame: OHLCV or indicator-enriched history frame.
            overlays: Optional line overlays such as `ema_20`.

        Returns:
            Self-contained HTML for embedding in a Qt web view.
        """

        figure = go.Figure()
        figure.add_trace(
            go.Candlestick(
                x=frame.index,
                open=frame["Open"],
                high=frame["High"],
                low=frame["Low"],
                close=frame["Close"],
                name="Price",
            )
        )
        for overlay in overlays or []:
            if overlay in frame.columns:
                figure.add_trace(go.Scatter(x=frame.index, y=frame[overlay], mode="lines", name=overlay))
        figure.update_layout(
            template="plotly_white",
            height=520,
            margin=dict(l=20, r=20, t=50, b=20),
            title="Price Overview",
            xaxis_rangeslider_visible=False,
            hovermode="x unified",
        )
        self._apply_time_controls(figure)
        return figure.to_html(include_plotlyjs="cdn", full_html=False, config=self._base_config())

    def technical_html(self, frame: pd.DataFrame) -> str:
        """Return an HTML chart containing price and multiple technical panels."""

        figure = make_subplots(
            rows=4,
            cols=1,
            shared_xaxes=True,
            vertical_spacing=0.04,
            row_heights=[0.45, 0.18, 0.18, 0.19],
            subplot_titles=("Candlestick", "MACD", "RSI / KD", "DMI / ADX"),
        )
        figure.add_trace(
            go.Candlestick(
                x=frame.index,
                open=frame["Open"],
                high=frame["High"],
                low=frame["Low"],
                close=frame["Close"],
                name="Price",
            ),
            row=1,
            col=1,
        )
        for overlay in ["ema_20", "sma_20", "bb_upper_20", "bb_lower_20"]:
            if overlay in frame.columns:
                figure.add_trace(go.Scatter(x=frame.index, y=frame[overlay], mode="lines", name=overlay), row=1, col=1)
        if {"macd", "macd_signal", "macd_histogram"}.issubset(frame.columns):
            figure.add_trace(go.Scatter(x=frame.index, y=frame["macd"], mode="lines", name="MACD"), row=2, col=1)
            figure.add_trace(go.Scatter(x=frame.index, y=frame["macd_signal"], mode="lines", name="Signal"), row=2, col=1)
            figure.add_trace(go.Bar(x=frame.index, y=frame["macd_histogram"], name="Histogram"), row=2, col=1)
        if "rsi" in frame.columns:
            figure.add_trace(go.Scatter(x=frame.index, y=frame["rsi"], mode="lines", name="RSI"), row=3, col=1)
        if {"kd_k", "kd_d"}.issubset(frame.columns):
            figure.add_trace(go.Scatter(x=frame.index, y=frame["kd_k"], mode="lines", name="K"), row=3, col=1)
            figure.add_trace(go.Scatter(x=frame.index, y=frame["kd_d"], mode="lines", name="D"), row=3, col=1)
        if {"dmi_plus", "dmi_minus", "adx"}.issubset(frame.columns):
            figure.add_trace(go.Scatter(x=frame.index, y=frame["dmi_plus"], mode="lines", name="+DMI"), row=4, col=1)
            figure.add_trace(go.Scatter(x=frame.index, y=frame["dmi_minus"], mode="lines", name="-DMI"), row=4, col=1)
            figure.add_trace(go.Scatter(x=frame.index, y=frame["adx"], mode="lines", name="ADX"), row=4, col=1)
        figure.update_layout(
            template="plotly_white",
            height=920,
            margin=dict(l=20, r=20, t=50, b=20),
            title="Technical Analysis",
            xaxis_rangeslider_visible=False,
            hovermode="x unified",
        )
        self._apply_time_controls(figure)
        return figure.to_html(include_plotlyjs="cdn", full_html=False, config=self._base_config())

    def forecast_html(self, history: pd.DataFrame, forecast: ForecastBundle) -> str:
        """Return an HTML chart showing recent history and future forecasts."""

        figure = go.Figure()
        recent_history = history.tail(90)
        figure.add_trace(go.Scatter(x=recent_history.index, y=recent_history["Close"], mode="lines", name="Historical Close"))
        future_index = [point.timestamp for point in forecast.points]
        future_values = [point.predicted_close for point in forecast.points]
        lower = [point.lower_bound for point in forecast.points]
        upper = [point.upper_bound for point in forecast.points]
        figure.add_trace(go.Scatter(x=future_index, y=future_values, mode="lines+markers", name="Forecast"))
        figure.add_trace(go.Scatter(x=future_index, y=upper, mode="lines", name="Upper Band", line=dict(dash="dot")))
        figure.add_trace(go.Scatter(x=future_index, y=lower, mode="lines", name="Lower Band", line=dict(dash="dot"), fill="tonexty"))
        figure.update_layout(
            template="plotly_white",
            height=520,
            margin=dict(l=20, r=20, t=50, b=20),
            title=f"{forecast.model_family.title()} Forecast ({forecast.horizon} days)",
            hovermode="x unified",
        )
        self._apply_time_controls(figure)
        return figure.to_html(include_plotlyjs="cdn", full_html=False, config=self._base_config())
