# -*- coding: utf-8 -*-
"""Regression tests: routes.arcgis imports cleanly without arcpy and exposes no routes."""

import importlib
import os
import sys
from unittest.mock import patch

import pytest


@pytest.fixture()
def _no_arcpy(monkeypatch):
    """Make arcpy appear absent and ensure routes.arcgis is importable."""
    fastapi_dir = os.path.join(os.path.dirname(__file__), os.pardir, "fastapi")
    monkeypatch.syspath_prepend(os.path.abspath(fastapi_dir))
    sys.modules.pop("routes.arcgis", None)
    with patch.object(importlib.util, "find_spec", return_value=None):
        yield
    sys.modules.pop("routes.arcgis", None)


@pytest.mark.usefixtures("_no_arcpy")
def test_arcgis_module_imports_without_arcpy():
    """Importing routes.arcgis must not raise when arcpy is absent."""
    mod = importlib.import_module("routes.arcgis")
    assert hasattr(mod, "router"), "Module must export a router"


@pytest.mark.usefixtures("_no_arcpy")
def test_arcgis_router_has_no_routes_without_arcpy():
    """When arcpy is missing the ArcGIS router must have zero routes."""
    mod = importlib.import_module("routes.arcgis")
    assert mod.router.routes == [], (
        f"Expected no routes when arcpy is absent, got: {mod.router.routes}"
    )
