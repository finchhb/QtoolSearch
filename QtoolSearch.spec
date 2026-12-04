# -*- mode: python ; coding: utf-8 -*-

"""PyInstaller spec for QtoolSearch main executable (app.py - stdlib HTTP server)."""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

block_cipher = None

# Data files to include: (source_path, dest_path_in_bundle)
DATA_FILES = [
    ("data", "data"),
    ("src", "src"),
    ("scripts", "scripts"),
    ("deploy", "deploy"),
    ("requirements.txt", "."),
    ("requirements-dev.txt", "."),
    ("README.md", "."),
    ("DEVELOPER_GUIDE.md", "."),
    ("LICENSE", "."),
    (".env.example", "."),
    ("build_catalog.py", "."),
]

# Hidden imports needed by the application
HIDDEN_IMPORTS = [
    "src.catalog_search",
    "src.engine",
    "src.engine_factory",
    "src.exceptions",
    "src.cache",
    "src.training",
    "src.site_catalog",
    "src.analogs_engine",
    "src.clarification_advisor",
    "src.hybrid_search",
    "src.llm_client",
    "src.materials_mapping",
    "src.reviewer",
    "src.ui",
    "src.rates",
    "src.iso1832",
    "src.iso5608",
    "src.code_normalize",
    "src.classifier",
    "src.classifier.classifier",
    "src.classifier.models",
    "src.classifier.config",
    "src.qtool_search.batch_parser",
    "src.qtool_search.holder_matcher",
    "fastapi",
    "uvicorn",
    "streamlit",
    "pandas",
    "openpyxl",
    "pymorphy3",
    "yaml",
    "requests",
    "urllib3",
    "aiofiles",
    "starlette",
    "anyio",
]

a = Analysis(
    ["app.py"],
    pathex=["."],
    binaries=[],
    datas=DATA_FILES,
    hiddenimports=HIDDEN_IMPORTS,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    [],
    name="QtoolSearch",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=True,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=None,
)
