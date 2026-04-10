"""
#=============================================================================
#  TW Stocks Desktop App main_window.py - PySide6 desktop application window.
#
#  Purpose
#  -------
#    - Render the main stock-analysis workflow in a native desktop interface.
#    - Connect user actions to the application facade and display results.
#
#  Origin & Ownership
#  ------------------
#    - System      : TW Stocks Desktop App
#    - Company     : Independent side project
#    - Developer   : Codex
#    - Original use:
#         - Main GUI for the notebook-to-app refactor.
#
#  Notes for Future Developers
#  ---------------------------
#    - This module intentionally keeps widget composition explicit for readability.
#=============================================================================
"""

from __future__ import annotations

from dataclasses import asdict
from datetime import date
import os
from pathlib import Path
import sys
from typing import Any
import logging

import pandas as pd

from stocks_app.application.use_cases import StocksAppFacade
from stocks_app.domain.constants import APP_NAME, DEFAULT_INITIAL_CAPITAL, DEFAULT_SYMBOL


def _prepare_qt_runtime_environment() -> None:
    """Prepare PATH and Qt WebEngine runtime flags before Qt imports.

    This is especially important on Windows when a conda environment is invoked
    through its `python.exe` directly instead of through `conda activate`.
    """

    if sys.platform != "win32":
        return
    env_root = Path(sys.executable).resolve().parent
    runtime_paths = [
        str(env_root),
        str(env_root / "Library" / "bin"),
        str(env_root / "Scripts"),
    ]
    existing_path = os.environ.get("PATH", "")
    os.environ["PATH"] = ";".join(runtime_paths + [existing_path])
    os.environ.setdefault("QTWEBENGINE_DISABLE_SANDBOX", "1")
    os.environ.setdefault(
        "QTWEBENGINE_CHROMIUM_FLAGS",
        "--single-process --disable-gpu --disable-software-rasterizer --disable-features=RendererCodeIntegrity --no-sandbox",
    )


_prepare_qt_runtime_environment()

try:
    from PySide6.QtCore import QDate, Qt
    from PySide6.QtGui import QAction, QFont
    from PySide6.QtWidgets import (
        QApplication,
        QComboBox,
        QCheckBox,
        QDateEdit,
        QDoubleSpinBox,
        QFormLayout,
        QGridLayout,
        QGroupBox,
        QHBoxLayout,
        QHeaderView,
        QLabel,
        QLineEdit,
        QMainWindow,
        QMessageBox,
        QPushButton,
        QPlainTextEdit,
        QSplitter,
        QTableWidget,
        QTableWidgetItem,
        QTabWidget,
        QTextBrowser,
        QTextEdit,
        QVBoxLayout,
        QWidget,
    )
    try:
        from PySide6.QtWebEngineWidgets import QWebEngineView
    except Exception:  # pragma: no cover - optional UI feature
        QWebEngineView = None
except Exception as exc:  # pragma: no cover - optional dependency
    raise RuntimeError("PySide6 is required to launch the desktop application.") from exc


INDICATOR_OPTIONS = [
    "Close",
    "ema_20",
    "sma_20",
    "bb_upper_20",
    "bb_lower_20",
    "macd",
    "macd_signal",
    "rsi",
    "kd_k",
    "kd_d",
    "dmi_plus",
    "dmi_minus",
    "adx",
]

OPERATOR_OPTIONS = [">", ">=", "<", "<=", "==", "!=", "cross_above", "cross_below"]


class HtmlChartWidget(QWidget):
    """Render Plotly HTML using a web view when available."""

    def __init__(self, parent: QWidget | None = None) -> None:
        """Initialize the HTML chart widget.

        Args:
            parent: Optional parent widget.
        """

        super().__init__(parent)
        layout = QVBoxLayout(self)
        if QWebEngineView is not None:
            self.view = QWebEngineView(self)
            layout.addWidget(self.view)
            self._set_html = self.view.setHtml
            self._webengine_enabled = True
        else:
            self.view = QTextBrowser(self)
            self.view.setOpenExternalLinks(True)
            layout.addWidget(self.view)
            self._set_html = self.view.setHtml
            self._webengine_enabled = False

    def set_chart_html(self, html: str) -> None:
        """Render chart HTML inside the widget."""

        if self._webengine_enabled:
            self._set_html(html)
            return
        self._set_html(
            """
            <div style="padding: 16px; font-family: 'Segoe UI', 'Noto Sans TC', sans-serif;">
              <h3 style="margin-top: 0;">Interactive charts need PySide6-WebEngine</h3>
              <p>
                The desktop app is running correctly, but this environment does not include
                <code>PySide6-WebEngine</code>, so JavaScript-driven Plotly charts cannot be embedded yet.
              </p>
              <p>
                Install <code>PySide6-WebEngine</code> in the current conda environment to enable the full
                candlestick, technical-analysis, and forecast chart experience.
              </p>
            </div>
            """
        )


class RuleEditorWidget(QWidget):
    """Provide a simple visual rule editor for buy or sell conditions."""

    def __init__(self, title: str, parent: QWidget | None = None) -> None:
        """Initialize the rule editor widget.

        Args:
            title: Section title shown to the user.
            parent: Optional parent widget.
        """

        super().__init__(parent)
        layout = QVBoxLayout(self)
        group = QGroupBox(title)
        group_layout = QVBoxLayout(group)
        logic_layout = QHBoxLayout()
        logic_layout.addWidget(QLabel("Logic"))
        self.logic_combo = QComboBox()
        self.logic_combo.addItems(["AND", "OR"])
        logic_layout.addWidget(self.logic_combo)
        logic_layout.addStretch()
        group_layout.addLayout(logic_layout)
        self.table = QTableWidget(0, 4)
        self.table.setHorizontalHeaderLabels(["Left", "Operator", "Right Type", "Right Value"])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        group_layout.addWidget(self.table)
        buttons = QHBoxLayout()
        add_button = QPushButton("Add Condition")
        add_button.clicked.connect(self.add_row)
        remove_button = QPushButton("Remove Selected")
        remove_button.clicked.connect(self.remove_selected_rows)
        buttons.addWidget(add_button)
        buttons.addWidget(remove_button)
        buttons.addStretch()
        group_layout.addLayout(buttons)
        layout.addWidget(group)
        self.add_row()

    def add_row(self) -> None:
        """Append one editable condition row."""

        row = self.table.rowCount()
        self.table.insertRow(row)
        left_combo = QComboBox()
        left_combo.addItems(INDICATOR_OPTIONS)
        operator_combo = QComboBox()
        operator_combo.addItems(OPERATOR_OPTIONS)
        right_kind = QComboBox()
        right_kind.addItems(["literal", "field"])
        right_value = QLineEdit("0")
        self.table.setCellWidget(row, 0, left_combo)
        self.table.setCellWidget(row, 1, operator_combo)
        self.table.setCellWidget(row, 2, right_kind)
        self.table.setCellWidget(row, 3, right_value)

    def remove_selected_rows(self) -> None:
        """Remove currently selected rows from the table."""

        selected = sorted({index.row() for index in self.table.selectedIndexes()}, reverse=True)
        for row in selected:
            self.table.removeRow(row)
        if self.table.rowCount() == 0:
            self.add_row()

    def to_rule_tree(self) -> dict[str, Any]:
        """Convert the current editor state into a strategy group tree.

        Returns:
            A validated group dictionary compatible with the strategy compiler.
        """

        children: list[dict[str, Any]] = []
        for row in range(self.table.rowCount()):
            left = self.table.cellWidget(row, 0).currentText()
            operator = self.table.cellWidget(row, 1).currentText()
            right_kind = self.table.cellWidget(row, 2).currentText()
            right_value_text = self.table.cellWidget(row, 3).text().strip()
            right_value: Any = right_value_text
            if right_kind == "literal":
                try:
                    right_value = float(right_value_text)
                except ValueError:
                    right_value = right_value_text
            children.append(
                {
                    "type": "condition",
                    "left": left,
                    "operator": operator,
                    "right": {"kind": right_kind, "value": right_value},
                }
            )
        return {"type": "group", "logic": self.logic_combo.currentText(), "children": children}


class FundamentalsWindow(QMainWindow):
    """Display a dedicated fundamentals detail window."""

    def __init__(self, snapshot: Any, parent: QWidget | None = None) -> None:
        """Initialize the fundamentals detail window.

        Args:
            snapshot: Fundamentals snapshot to render.
            parent: Optional parent widget.
        """

        super().__init__(parent)
        self.setWindowTitle(f"Fundamentals - {snapshot.symbol}")
        central = QWidget()
        self.setCentralWidget(central)
        layout = QVBoxLayout(central)
        summary = QTextEdit()
        summary.setReadOnly(True)
        summary.setHtml(
            f"""
            <h2>{snapshot.name or snapshot.symbol}</h2>
            <p><b>Market:</b> {snapshot.market or 'N/A'}<br>
            <b>Sector:</b> {snapshot.sector or 'N/A'}<br>
            <b>Industry:</b> {snapshot.industry or 'N/A'}<br>
            <b>Website:</b> {snapshot.website or 'N/A'}</p>
            <p>{snapshot.description or 'Fundamental description is unavailable for this symbol.'}</p>
            """
        )
        layout.addWidget(summary)
        for title, rows in [
            ("Income Statement", snapshot.income_statement),
            ("Balance Sheet", snapshot.balance_sheet),
            ("Cash Flow", snapshot.cash_flow),
        ]:
            table = QTableWidget()
            self._populate_table(table, rows)
            group = QGroupBox(title)
            group_layout = QVBoxLayout(group)
            group_layout.addWidget(table)
            layout.addWidget(group)

    def _populate_table(self, table: QTableWidget, rows: list[dict[str, Any]]) -> None:
        """Populate a table widget with list-of-dictionary rows."""

        if not rows:
            table.setColumnCount(1)
            table.setRowCount(1)
            table.setHorizontalHeaderLabels(["Status"])
            table.setItem(0, 0, QTableWidgetItem("Data unavailable"))
            return
        headers = list(rows[0].keys())
        table.setColumnCount(len(headers))
        table.setRowCount(len(rows))
        table.setHorizontalHeaderLabels(headers)
        for row_index, row in enumerate(rows):
            for column_index, header in enumerate(headers):
                table.setItem(row_index, column_index, QTableWidgetItem(str(row.get(header, ""))))
        table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)


class MainWindow(QMainWindow):
    """Render and control the main stock-analysis desktop workflow."""

    def __init__(self, facade: StocksAppFacade, load_on_startup: bool = True) -> None:
        """Initialize the main desktop window.

        Args:
            facade: Application facade used to load and compute data.
            load_on_startup: Whether to trigger the initial symbol load immediately.
        """

        super().__init__()
        self.facade = facade
        self.logger = logging.getLogger(__name__)
        self.fundamentals_window: FundamentalsWindow | None = None
        self.setWindowTitle(APP_NAME)
        self.resize(1520, 960)
        self._apply_styles()
        self._build_ui()
        if load_on_startup:
            self.load_symbol()
        self.logger.info("Main window initialized")

    def _build_ui(self) -> None:
        """Build the complete widget tree for the main window."""

        central = QWidget()
        self.setCentralWidget(central)
        root_layout = QVBoxLayout(central)

        header_card = QGroupBox("Market Console")
        header_layout = QGridLayout(header_card)
        title = QLabel("Taiwan Stocks Lab")
        title.setProperty("role", "heroTitle")
        subtitle = QLabel("Desktop research, technical analysis, backtesting, and forecasting for TW stocks and ETFs.")
        subtitle.setProperty("role", "subtitle")
        self.symbol_input = QLineEdit(DEFAULT_SYMBOL)
        self.symbol_input.setPlaceholderText("Enter a symbol, for example 2330, 00715L, or ^TWII")
        refresh_button = QPushButton("Load Symbol")
        refresh_button.clicked.connect(self.load_symbol)
        header_layout.addWidget(title, 0, 0, 1, 2)
        header_layout.addWidget(subtitle, 1, 0, 1, 2)
        header_layout.addWidget(self.symbol_input, 2, 0)
        header_layout.addWidget(refresh_button, 2, 1)
        root_layout.addWidget(header_card)

        self.tabs = QTabWidget()
        root_layout.addWidget(self.tabs, 1)
        self._build_overview_tab()
        self._build_technical_tab()
        self._build_backtest_tab()
        self._build_forecast_tab()
        self._build_fundamentals_tab()

        reload_action = QAction("Reload", self)
        reload_action.triggered.connect(self.load_symbol)
        self.addAction(reload_action)

    def _build_overview_tab(self) -> None:
        """Build the overview tab UI."""

        page = QWidget()
        layout = QVBoxLayout(page)
        control_row = QHBoxLayout()
        self.overview_range_combo = QComboBox()
        self.overview_range_combo.addItems(["3M", "6M", "1Y", "3Y"])
        self.overview_range_combo.setCurrentText("3M")
        self.overview_ema_checkbox = QCheckBox("EMA 20")
        self.overview_ema_checkbox.setChecked(True)
        refresh_button = QPushButton("Refresh Chart")
        refresh_button.clicked.connect(self.refresh_overview_chart)
        control_row.addWidget(QLabel("Range"))
        control_row.addWidget(self.overview_range_combo)
        control_row.addWidget(self.overview_ema_checkbox)
        control_row.addStretch()
        control_row.addWidget(refresh_button)
        layout.addLayout(control_row)
        info_layout = QGridLayout()
        self.quote_labels = {
            "symbol": QLabel("-"),
            "price": QLabel("-"),
            "change": QLabel("-"),
            "volume": QLabel("-"),
            "timestamp": QLabel("-"),
        }
        fields = [("Resolved Symbol", "symbol"), ("Last Close", "price"), ("Change", "change"), ("Volume", "volume"), ("Timestamp", "timestamp")]
        for row, (label_text, key) in enumerate(fields):
            info_layout.addWidget(QLabel(label_text), row, 0)
            info_layout.addWidget(self.quote_labels[key], row, 1)
        layout.addLayout(info_layout)
        self.overview_chart = HtmlChartWidget()
        layout.addWidget(self.overview_chart, 1)
        self.tabs.addTab(page, "Overview")

    def _build_technical_tab(self) -> None:
        """Build the technical-analysis tab UI."""

        page = QWidget()
        layout = QVBoxLayout(page)
        control_row = QHBoxLayout()
        self.technical_range_combo = QComboBox()
        self.technical_range_combo.addItems(["3M", "6M", "1Y", "3Y"])
        self.technical_range_combo.setCurrentText("6M")
        self.tech_overlay_ema = QCheckBox("EMA 20")
        self.tech_overlay_ema.setChecked(True)
        self.tech_overlay_sma = QCheckBox("SMA 20")
        self.tech_overlay_sma.setChecked(True)
        self.tech_overlay_bb = QCheckBox("Bollinger")
        self.tech_overlay_bb.setChecked(True)
        refresh_button = QPushButton("Refresh Technical Chart")
        refresh_button.clicked.connect(self.refresh_technical_chart)
        control_row.addWidget(QLabel("Range"))
        control_row.addWidget(self.technical_range_combo)
        control_row.addWidget(self.tech_overlay_ema)
        control_row.addWidget(self.tech_overlay_sma)
        control_row.addWidget(self.tech_overlay_bb)
        control_row.addStretch()
        control_row.addWidget(refresh_button)
        layout.addLayout(control_row)
        self.technical_chart = HtmlChartWidget()
        self.technical_summary = QTextEdit()
        self.technical_summary.setReadOnly(True)
        splitter = QSplitter(Qt.Vertical)
        splitter.addWidget(self.technical_chart)
        splitter.addWidget(self.technical_summary)
        splitter.setSizes([700, 220])
        layout.addWidget(splitter)
        self.tabs.addTab(page, "Technical Analysis")

    def _build_backtest_tab(self) -> None:
        """Build the backtest tab UI."""

        page = QWidget()
        layout = QVBoxLayout(page)
        controls = QGroupBox("Backtest Controls")
        controls_layout = QFormLayout(controls)
        self.backtest_start = QDateEdit()
        self.backtest_start.setDate(QDate.currentDate().addMonths(-6))
        self.backtest_start.setCalendarPopup(True)
        self.backtest_end = QDateEdit()
        self.backtest_end.setDate(QDate.currentDate())
        self.backtest_end.setCalendarPopup(True)
        self.initial_capital_input = QDoubleSpinBox()
        self.initial_capital_input.setRange(10_000, 500_000_000)
        self.initial_capital_input.setValue(DEFAULT_INITIAL_CAPITAL)
        self.initial_capital_input.setDecimals(0)
        self.initial_capital_input.setSingleStep(50_000)
        self.asset_type_combo = QComboBox()
        self.asset_type_combo.addItems(["auto", "stock", "etf", "index"])
        controls_layout.addRow("Start Date", self.backtest_start)
        controls_layout.addRow("End Date", self.backtest_end)
        controls_layout.addRow("Initial Capital", self.initial_capital_input)
        controls_layout.addRow("Asset Type", self.asset_type_combo)
        layout.addWidget(controls)

        editors = QWidget()
        editors_layout = QHBoxLayout(editors)
        self.buy_editor = RuleEditorWidget("Buy Rules")
        self.sell_editor = RuleEditorWidget("Sell Rules")
        editors_layout.addWidget(self.buy_editor)
        editors_layout.addWidget(self.sell_editor)
        layout.addWidget(editors)

        run_button = QPushButton("Run Backtest")
        run_button.clicked.connect(self.run_backtest)
        layout.addWidget(run_button)

        self.backtest_metrics = QTextEdit()
        self.backtest_metrics.setReadOnly(True)
        self.backtest_trades = QTableWidget()
        self.backtest_trades.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        layout.addWidget(self.backtest_metrics)
        layout.addWidget(self.backtest_trades, 1)
        self.tabs.addTab(page, "Backtest")

    def _build_forecast_tab(self) -> None:
        """Build the forecast tab UI."""

        page = QWidget()
        layout = QVBoxLayout(page)
        controls = QHBoxLayout()
        self.model_family_combo = QComboBox()
        self.model_family_combo.addItems(["statistical", "neural"])
        self.horizon_combo = QComboBox()
        self.horizon_combo.addItems(["5", "10", "20", "30"])
        run_button = QPushButton("Run Forecast")
        run_button.clicked.connect(self.run_forecast)
        controls.addWidget(QLabel("Model"))
        controls.addWidget(self.model_family_combo)
        controls.addWidget(QLabel("Horizon"))
        controls.addWidget(self.horizon_combo)
        controls.addWidget(run_button)
        controls.addStretch()
        layout.addLayout(controls)
        self.forecast_chart = HtmlChartWidget()
        self.forecast_metrics = QTextEdit()
        self.forecast_metrics.setReadOnly(True)
        self.forecast_points = QTableWidget()
        self.forecast_points.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        layout.addWidget(self.forecast_chart, 1)
        layout.addWidget(self.forecast_metrics)
        layout.addWidget(self.forecast_points)
        self.tabs.addTab(page, "Forecast")

    def _build_fundamentals_tab(self) -> None:
        """Build the fundamentals tab UI."""

        page = QWidget()
        layout = QVBoxLayout(page)
        self.fundamentals_summary = QTextEdit()
        self.fundamentals_summary.setReadOnly(True)
        self.load_fundamentals_button = QPushButton("Load Fundamentals Data")
        self.load_fundamentals_button.clicked.connect(self.load_fundamentals_data)
        self.open_fundamentals_button = QPushButton("Open Detailed Fundamentals Window")
        self.open_fundamentals_button.clicked.connect(self.open_fundamentals_window)
        layout.addWidget(self.fundamentals_summary)
        layout.addWidget(self.load_fundamentals_button)
        layout.addWidget(self.open_fundamentals_button)
        self.tabs.addTab(page, "Fundamentals")
        self.current_fundamentals = None
        self.fundamentals_summary.setPlainText("Fundamentals are loaded on demand. Click 'Load Fundamentals Data' to fetch company details.")

    def load_symbol(self) -> None:
        """Load all symbol-dependent dashboard content."""

        symbol = self.symbol_input.text().strip() or DEFAULT_SYMBOL
        try:
            self.logger.info("Load symbol requested | symbol=%s", symbol)
            overview = self.facade.load_overview(symbol, months=self._selected_months(self.overview_range_combo), overlays=self._selected_overview_overlays())
            self.quote_labels["symbol"].setText(overview.quote.symbol)
            self.quote_labels["price"].setText(f"{overview.quote.last_close:,.2f}")
            self.quote_labels["change"].setText(f"{overview.quote.change:+,.2f} ({overview.quote.change_pct:+.2%})")
            self.quote_labels["volume"].setText(f"{overview.quote.volume:,.0f}")
            self.quote_labels["timestamp"].setText(overview.quote.timestamp.strftime("%Y-%m-%d"))
            self.overview_chart.set_chart_html(overview.overview_chart_html)

            technical_frame, technical_html = self.facade.load_technical_analysis(
                symbol,
                months=self._selected_months(self.technical_range_combo),
                overlays=self._selected_technical_overlays(),
            )
            self.technical_chart.set_chart_html(technical_html)
            latest = technical_frame.iloc[-1]
            self.technical_summary.setPlainText(
                "\n".join(
                    [
                        f"MACD: {latest.get('macd', float('nan')):.2f}",
                        f"RSI: {latest.get('rsi', float('nan')):.2f}",
                        f"KD K/D: {latest.get('kd_k', float('nan')):.2f} / {latest.get('kd_d', float('nan')):.2f}",
                        f"+DMI / -DMI / ADX: {latest.get('dmi_plus', float('nan')):.2f} / {latest.get('dmi_minus', float('nan')):.2f} / {latest.get('adx', float('nan')):.2f}",
                        f"ATR(14): {latest.get('atr_14', float('nan')):.2f}",
                        f"OBV: {latest.get('obv', float('nan')):,.0f}",
                    ]
                )
            )

            self.current_fundamentals = None
            self.fundamentals_summary.setPlainText("Fundamentals are loaded on demand. Click 'Load Fundamentals Data' to fetch company details.")
            self.logger.info("Load symbol completed | symbol=%s", symbol)
        except Exception as exc:
            self.logger.exception("Load symbol failed | symbol=%s", symbol)
            self._show_error("Load Error", str(exc))

    def refresh_overview_chart(self) -> None:
        """Reload only the overview chart with the current controls."""

        symbol = self.symbol_input.text().strip() or DEFAULT_SYMBOL
        try:
            self.logger.info("Overview refresh requested | symbol=%s", symbol)
            overview = self.facade.load_overview(
                symbol,
                months=self._selected_months(self.overview_range_combo),
                overlays=self._selected_overview_overlays(),
            )
            self.overview_chart.set_chart_html(overview.overview_chart_html)
        except Exception as exc:
            self.logger.exception("Overview refresh failed | symbol=%s", symbol)
            self._show_error("Overview Chart Error", str(exc))

    def refresh_technical_chart(self) -> None:
        """Reload only the technical chart with the current controls."""

        symbol = self.symbol_input.text().strip() or DEFAULT_SYMBOL
        try:
            self.logger.info("Technical refresh requested | symbol=%s", symbol)
            technical_frame, technical_html = self.facade.load_technical_analysis(
                symbol,
                months=self._selected_months(self.technical_range_combo),
                overlays=self._selected_technical_overlays(),
            )
            self.technical_chart.set_chart_html(technical_html)
            latest = technical_frame.iloc[-1]
            self.technical_summary.setPlainText(
                "\n".join(
                    [
                        f"MACD: {latest.get('macd', float('nan')):.2f}",
                        f"RSI: {latest.get('rsi', float('nan')):.2f}",
                        f"KD K/D: {latest.get('kd_k', float('nan')):.2f} / {latest.get('kd_d', float('nan')):.2f}",
                        f"+DMI / -DMI / ADX: {latest.get('dmi_plus', float('nan')):.2f} / {latest.get('dmi_minus', float('nan')):.2f} / {latest.get('adx', float('nan')):.2f}",
                        f"ATR(14): {latest.get('atr_14', float('nan')):.2f}",
                        f"OBV: {latest.get('obv', float('nan')):,.0f}",
                    ]
                )
            )
        except Exception as exc:
            self.logger.exception("Technical refresh failed | symbol=%s", symbol)
            self._show_error("Technical Chart Error", str(exc))

    def run_backtest(self) -> None:
        """Run the configured backtest and display the results."""

        symbol = self.symbol_input.text().strip() or DEFAULT_SYMBOL
        rule_tree = {
            "buy": self.buy_editor.to_rule_tree(),
            "sell": self.sell_editor.to_rule_tree(),
        }
        try:
            self.logger.info("Backtest requested | symbol=%s", symbol)
            report = self.facade.run_backtest(
                symbol=symbol,
                rule_tree=rule_tree,
                start_date=self.backtest_start.date().toPython(),
                end_date=self.backtest_end.date().toPython(),
                initial_capital=self.initial_capital_input.value(),
                asset_type=None if self.asset_type_combo.currentText() == "auto" else self.asset_type_combo.currentText(),
            )
            metrics_text = "\n".join(f"{key}: {value:,.4f}" for key, value in report.metrics.items())
            self.backtest_metrics.setPlainText(metrics_text)
            self._populate_table(self.backtest_trades, [asdict(trade) for trade in report.trades])
            self.logger.info("Backtest completed | symbol=%s | metrics=%s", symbol, report.metrics)
        except Exception as exc:
            self.logger.exception("Backtest failed | symbol=%s", symbol)
            self._show_error("Backtest Error", str(exc))

    def run_forecast(self) -> None:
        """Run the configured forecast and display the results."""

        symbol = self.symbol_input.text().strip() or DEFAULT_SYMBOL
        try:
            self.logger.info(
                "Forecast requested | symbol=%s | horizon=%s | model_family=%s",
                symbol,
                self.horizon_combo.currentText(),
                self.model_family_combo.currentText(),
            )
            bundle, chart_html = self.facade.run_forecast(
                symbol=symbol,
                horizon=int(self.horizon_combo.currentText()),
                model_family=self.model_family_combo.currentText(),
            )
            self.forecast_chart.set_chart_html(chart_html)
            metrics_lines = [f"{key}: {value:,.4f}" for key, value in bundle.metrics.items()]
            self.forecast_metrics.setPlainText("\n".join(metrics_lines + ["", bundle.interpretation]))
            self._populate_table(self.forecast_points, [asdict(point) for point in bundle.points])
            self.logger.info("Forecast completed | symbol=%s | metrics=%s", symbol, bundle.metrics)
        except Exception as exc:
            self.logger.exception("Forecast failed | symbol=%s", symbol)
            self._show_error("Forecast Error", str(exc))

    def open_fundamentals_window(self) -> None:
        """Open the dedicated fundamentals detail window."""

        if self.current_fundamentals is None:
            self._show_error("Fundamentals", "No fundamentals are loaded for the current symbol.")
            return
        self.logger.info("Opening fundamentals window | symbol=%s", self.current_fundamentals.symbol)
        self.fundamentals_window = FundamentalsWindow(self.current_fundamentals, self)
        self.fundamentals_window.show()

    def load_fundamentals_data(self) -> None:
        """Load fundamentals for the current symbol on demand."""

        symbol = self.symbol_input.text().strip() or DEFAULT_SYMBOL
        try:
            self.logger.info("Fundamentals load requested | symbol=%s", symbol)
            self.current_fundamentals = self.facade.load_fundamentals(symbol)
            self._render_fundamentals_summary()
            self.logger.info("Fundamentals load completed | symbol=%s", symbol)
        except Exception as exc:
            self.logger.exception("Fundamentals load failed | symbol=%s", symbol)
            self._show_error("Fundamentals Error", str(exc))

    def _render_fundamentals_summary(self) -> None:
        """Render the fundamentals summary text in the tab."""

        snapshot = self.current_fundamentals
        if snapshot is None:
            self.fundamentals_summary.setPlainText("Fundamental data is unavailable.")
            return
        self.fundamentals_summary.setHtml(
            f"""
            <h3>{snapshot.name or snapshot.symbol}</h3>
            <p><b>Market:</b> {snapshot.market or 'N/A'}<br>
            <b>Sector:</b> {snapshot.sector or 'N/A'}<br>
            <b>Industry:</b> {snapshot.industry or 'N/A'}<br>
            <b>Market Cap:</b> {snapshot.market_cap if snapshot.market_cap is not None else 'N/A'}<br>
            <b>PE Ratio:</b> {snapshot.pe_ratio if snapshot.pe_ratio is not None else 'N/A'}<br>
            <b>Price / Book:</b> {snapshot.price_to_book if snapshot.price_to_book is not None else 'N/A'}</p>
            <p>{snapshot.description or 'Detailed company fundamentals are unavailable for this symbol or source.'}</p>
            """
        )

    def _populate_table(self, table: QTableWidget, rows: list[dict[str, Any]]) -> None:
        """Populate a table widget from list-of-dictionary rows."""

        if not rows:
            table.setColumnCount(1)
            table.setRowCount(1)
            table.setHorizontalHeaderLabels(["Status"])
            table.setItem(0, 0, QTableWidgetItem("No data"))
            return
        headers = list(rows[0].keys())
        table.setColumnCount(len(headers))
        table.setRowCount(len(rows))
        table.setHorizontalHeaderLabels(headers)
        for row_index, row in enumerate(rows):
            for column_index, header in enumerate(headers):
                value = row.get(header, "")
                if isinstance(value, (pd.Timestamp, date)):
                    text = str(value)
                else:
                    text = f"{value}"
                table.setItem(row_index, column_index, QTableWidgetItem(text))

    def _show_error(self, title: str, message: str) -> None:
        """Display an error message to the user."""

        self.logger.error("UI error | title=%s | message=%s", title, message)
        QMessageBox.critical(self, title, message)

    def _selected_months(self, combo: QComboBox) -> int:
        """Convert a range combo value into month counts."""

        mapping = {"3M": 3, "6M": 6, "1Y": 12, "3Y": 36}
        return mapping.get(combo.currentText(), 3)

    def _selected_overview_overlays(self) -> list[str]:
        """Return selected overview price overlays."""

        overlays: list[str] = []
        if self.overview_ema_checkbox.isChecked():
            overlays.append("ema_20")
        return overlays

    def _selected_technical_overlays(self) -> list[str]:
        """Return selected technical-chart overlays."""

        overlays: list[str] = []
        if self.tech_overlay_ema.isChecked():
            overlays.append("ema_20")
        if self.tech_overlay_sma.isChecked():
            overlays.append("sma_20")
        if self.tech_overlay_bb.isChecked():
            overlays.extend(["bb_upper_20", "bb_lower_20"])
        return overlays

    def _apply_styles(self) -> None:
        """Apply the global application stylesheet."""

        self.setStyleSheet(
            """
            QWidget {
                background: #f6f1e8;
                color: #2d2926;
                font-family: "Segoe UI", "Noto Sans TC", sans-serif;
                font-size: 13px;
            }
            QMainWindow {
                background: #efe5d5;
            }
            QGroupBox {
                background: #fffaf2;
                border: 1px solid #d8c7a7;
                border-radius: 14px;
                margin-top: 12px;
                font-weight: 600;
                padding: 12px;
            }
            QGroupBox::title {
                left: 12px;
                padding: 0 6px 0 6px;
            }
            QLineEdit, QComboBox, QDateEdit, QDoubleSpinBox, QTextEdit, QPlainTextEdit, QTableWidget {
                background: #fffdf8;
                border: 1px solid #d8c7a7;
                border-radius: 10px;
                padding: 6px;
            }
            QPushButton {
                background: #1f6f5f;
                color: white;
                border: none;
                border-radius: 10px;
                padding: 9px 14px;
                font-weight: 600;
            }
            QPushButton:hover {
                background: #18584c;
            }
            QTabWidget::pane {
                border: 1px solid #d8c7a7;
                border-radius: 12px;
                background: #fffaf2;
            }
            QTabBar::tab {
                background: #e8dbc5;
                padding: 10px 16px;
                border-top-left-radius: 10px;
                border-top-right-radius: 10px;
                margin-right: 2px;
            }
            QTabBar::tab:selected {
                background: #fffaf2;
            }
            QLabel[role="heroTitle"] {
                font-size: 28px;
                font-weight: 700;
                color: #163731;
            }
            QLabel[role="subtitle"] {
                color: #6e6253;
                font-size: 14px;
            }
            """
        )


def create_application(workspace_root: str, load_on_startup: bool = True) -> tuple[QApplication, MainWindow]:
    """Create the Qt application and main window.

    Args:
        workspace_root: Repository root passed to the application facade.
        load_on_startup: Whether to trigger the initial symbol load immediately.

    Returns:
        A tuple of the QApplication and constructed main window.
    """

    application = QApplication.instance() or QApplication([])
    application.setApplicationName(APP_NAME)
    application.setStyle("Fusion")
    font = QFont("Segoe UI", 10)
    application.setFont(font)
    facade = StocksAppFacade(workspace_root)
    window = MainWindow(facade, load_on_startup=load_on_startup)
    return application, window
