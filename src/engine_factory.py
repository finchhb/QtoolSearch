"""
src/engine_factory.py - Shared factory for creating ToolAdvisorEngine instances.

Both app.py (stdlib HTTP server) and api.py (FastAPI) use this factory
to ensure consistent engine configuration across entry points.
"""
import os
from typing import Optional

from src.engine import ToolAdvisorEngine


def create_engine(auto_sync_rinscom: bool = False) -> ToolAdvisorEngine:
    """
    Create a ToolAdvisorEngine with standard configuration.
    
    Args:
        auto_sync_rinscom: Whether to auto-sync Rinscom catalog on startup.
                          Should be True for app.py (main server), False for api.py (FastAPI).
    
    Returns:
        Configured ToolAdvisorEngine instance.
    """
    return ToolAdvisorEngine(auto_sync_rinscom=auto_sync_rinscom)


def get_default_catalog_path() -> str:
    """Get the default catalog path based on environment."""
    from build_catalog import CATALOG_QTOOL_CSV, CATALOG_RINSCOM_CSV, CATALOG_BOTH_CSV
    
    # Check which catalogs exist
    if os.path.exists(CATALOG_BOTH_CSV):
        return CATALOG_BOTH_CSV
    elif os.path.exists(CATALOG_QTOOL_CSV):
        return CATALOG_QTOOL_CSV
    elif os.path.exists(CATALOG_RINSCOM_CSV):
        return CATALOG_RINSCOM_CSV
    return CATALOG_QTOOL_CSV  # default fallback
