# -*- mode: python ; coding: utf-8 -*-
"""
#=============================================================================
#  TW Stocks Desktop App tw_stocks_app.spec - PyInstaller spec for Windows app.
#
#  Purpose
#  -------
#    - Build a clickable Windows executable bundle for the desktop application.
#    - Include local CSV fixtures needed for offline fallback behavior.
#=============================================================================
"""

from __future__ import annotations

import sys
from pathlib import Path

from PyInstaller.utils.hooks import collect_data_files, collect_dynamic_libs, collect_submodules, copy_metadata


project_root = Path.cwd()
icon_path = project_root / "assets" / "icons" / "tw-stocks-app.ico"
csv_datas = [(str(path), ".") for path in project_root.glob("*.csv")]
qt_datas = collect_data_files("PySide6")
plotly_datas = collect_data_files("plotly")
package_metadata = []
for package_name in ("pandas", "plotly", "PySide6", "scikit-learn", "scipy", "yfinance"):
    package_metadata += copy_metadata(package_name)

dynamic_libs = []
for package_name in ("PySide6", "numpy", "pandas", "scipy", "sklearn"):
    dynamic_libs += collect_dynamic_libs(package_name)

conda_runtime_binaries = []
conda_bin_root = Path(sys.base_prefix) / "Library" / "bin"
for dll_name in ("ffi.dll", "ffi-7.dll", "ffi-8.dll", "libexpat.dll", "sqlite3.dll", "liblzma.dll", "LIBBZ2.dll"):
    dll_path = conda_bin_root / dll_name
    if dll_path.exists():
        conda_runtime_binaries.append((str(dll_path), "."))

hiddenimports = collect_submodules("PySide6.QtWebEngineCore") + [
    "PySide6.QtWebEngineWidgets",
    "PySide6.QtWebChannel",
]


a = Analysis(
    ["run_app.py"],
    pathex=[str(project_root / "src")],
    binaries=dynamic_libs + conda_runtime_binaries,
    datas=csv_datas + qt_datas + plotly_datas + package_metadata,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    exclude_binaries=False,
    name="tw-stocks-app",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
    icon=str(icon_path) if icon_path.exists() else None,
)
