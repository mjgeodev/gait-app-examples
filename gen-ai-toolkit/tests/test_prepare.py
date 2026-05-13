# -*- coding: utf-8 -*-
"""Unit tests for prepare endpoint filtering and hierarchical naming logic."""

import logging
from unittest.mock import patch

import pytest

from routes.prepare import (
    RequestPrepareService,
    _prepare_from_service,
)

# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

LOGGER = logging.getLogger("test_prepare")

SERVICE_URL = "https://services.example.com/arcgis/rest/services/MyService/MapServer"

# Simulated ArcGIS REST service metadata with group layers and nested layers.
# Structure:
#   0: Liquid          (Group Layer)
#   1:   North America (Group Layer, parent=0)
#   2:     Crude       (Feature Layer, parent=1)
#   3:     Gas         (Feature Layer, parent=1)
#   4:   Europe        (Group Layer, parent=0)
#   5:     Crude       (Feature Layer, parent=4)  <-- same leaf name as id=2
#   6: Pipelines       (Feature Layer, no parent)

SERVICE_INFO = {
    "layers": [
        {"id": 0, "name": "Liquid", "type": "Group Layer", "parentLayerId": -1, "subLayerIds": [1, 4]},
        {"id": 1, "name": "North America", "type": "Group Layer", "parentLayerId": 0, "subLayerIds": [2, 3]},
        {"id": 2, "name": "Crude", "type": "Feature Layer", "parentLayerId": 1},
        {"id": 3, "name": "Gas", "type": "Feature Layer", "parentLayerId": 1},
        {"id": 4, "name": "Europe", "type": "Group Layer", "parentLayerId": 0, "subLayerIds": [5]},
        {"id": 5, "name": "Crude", "type": "Feature Layer", "parentLayerId": 4},
        {"id": 6, "name": "Pipelines", "type": "Feature Layer", "parentLayerId": -1},
    ]
}

# Minimal layer detail returned by the individual layer endpoint.
LAYER_DETAIL = {
    "fields": [
        {"name": "Name", "type": "esriFieldTypeString", "alias": "Name"},
        {"name": "Status", "type": "esriFieldTypeString", "alias": "Status"},
    ],
    "geometryType": "esriGeometryPoint",
    "displayField": "Name",
}

# Minimal query response with a couple of features.
QUERY_RESPONSE = {
    "features": [
        {"attributes": {"Name": "Alpha", "Status": "Active"}},
        {"attributes": {"Name": "Beta", "Status": "Inactive"}},
    ]
}


def _make_get_json_side_effect(service_url):
    """Return a side_effect function for _get_json that returns canned data."""
    async def _get_json(_client, url, _token=None, params=None):
        if url == service_url:
            return SERVICE_INFO
        if params and "where" in params:
            return QUERY_RESPONSE
        return LAYER_DETAIL
    return _get_json


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------


class TestIncludeExcludeById:
    """Verify that include_layers / exclude_layers filter by integer ID."""

    @pytest.mark.asyncio
    async def test_include_specific_layers(self):
        """Only layers with IDs in include_layers should be returned."""
        req = RequestPrepareService(
            url=SERVICE_URL,
            include_layers=[2, 6],
            gen_full_kb=False,
        )
        with patch("routes.prepare._get_json", side_effect=_make_get_json_side_effect(SERVICE_URL)):
            layers = await _prepare_from_service(req, None, None, None, LOGGER)

        names = {l.name for l in layers.layers}
        assert names == {"Liquid__North America__Crude", "Pipelines"}

    @pytest.mark.asyncio
    async def test_exclude_specific_layers(self):
        """Layers with IDs in exclude_layers should be excluded."""
        req = RequestPrepareService(
            url=SERVICE_URL,
            exclude_layers=[2, 3],
            gen_full_kb=False,
        )
        with patch("routes.prepare._get_json", side_effect=_make_get_json_side_effect(SERVICE_URL)):
            layers = await _prepare_from_service(req, None, None, None, LOGGER)

        layer_ids = {l.uri.split("/")[-1] for l in layers.layers}
        assert "2" not in layer_ids
        assert "3" not in layer_ids

    @pytest.mark.asyncio
    async def test_include_and_exclude_combined(self):
        """include_layers picks, then exclude_layers removes from that set."""
        req = RequestPrepareService(
            url=SERVICE_URL,
            include_layers=[2, 3, 6],
            exclude_layers=[3],
            gen_full_kb=False,
        )
        with patch("routes.prepare._get_json", side_effect=_make_get_json_side_effect(SERVICE_URL)):
            layers = await _prepare_from_service(req, None, None, None, LOGGER)

        names = {l.name for l in layers.layers}
        assert names == {"Liquid__North America__Crude", "Pipelines"}

    @pytest.mark.asyncio
    async def test_empty_include_returns_all_non_group(self):
        """Omitting include_layers returns all non-group layers."""
        req = RequestPrepareService(
            url=SERVICE_URL,
            gen_full_kb=False,
        )
        with patch("routes.prepare._get_json", side_effect=_make_get_json_side_effect(SERVICE_URL)):
            layers = await _prepare_from_service(req, None, None, None, LOGGER)

        # Group layers (0, 1, 4) are filtered out before processing because
        # they have type "Group Layer" and/or subLayerIds.  Only leaf,
        # queryable layers (2, 3, 5, 6) should be processed.
        layer_ids = {l.uri.split("/")[-1] for l in layers.layers}
        assert layer_ids == {"2", "3", "5", "6"}


class TestHierarchicalNaming:
    """Verify hierarchical names use parent group layers."""

    @pytest.mark.asyncio
    async def test_nested_layer_gets_full_path_name(self):
        """A deeply nested layer should have parent names in Layer.name with __ separator."""
        req = RequestPrepareService(
            url=SERVICE_URL,
            include_layers=[2],
            gen_full_kb=False,
        )
        with patch("routes.prepare._get_json", side_effect=_make_get_json_side_effect(SERVICE_URL)):
            layers = await _prepare_from_service(req, None, None, None, LOGGER)

        assert len(layers.layers) == 1
        layer = layers.layers[0]
        assert layer.name == "Liquid__North America__Crude"
        assert "liquid / north america / crude" == layer.alias

    @pytest.mark.asyncio
    async def test_top_level_layer_has_simple_name(self):
        """A layer with no parent group should have a simple name."""
        req = RequestPrepareService(
            url=SERVICE_URL,
            include_layers=[6],
            gen_full_kb=False,
        )
        with patch("routes.prepare._get_json", side_effect=_make_get_json_side_effect(SERVICE_URL)):
            layers = await _prepare_from_service(req, None, None, None, LOGGER)

        assert len(layers.layers) == 1
        layer = layers.layers[0]
        assert layer.name == "Pipelines"
        assert layer.alias == "pipelines"

    @pytest.mark.asyncio
    async def test_same_leaf_name_different_parents_get_unique_names(self):
        """Two layers named 'Crude' under different groups get distinct names."""
        req = RequestPrepareService(
            url=SERVICE_URL,
            include_layers=[2, 5],
            gen_full_kb=False,
        )
        with patch("routes.prepare._get_json", side_effect=_make_get_json_side_effect(SERVICE_URL)):
            layers = await _prepare_from_service(req, None, None, None, LOGGER)

        names = {l.name for l in layers.layers}
        assert len(names) == 2
        assert "Liquid__North America__Crude" in names
        assert "Liquid__Europe__Crude" in names

    @pytest.mark.asyncio
    async def test_uri_uses_layer_id_not_name(self):
        """Layer.uri should use the numeric layer ID, not the name."""
        req = RequestPrepareService(
            url=SERVICE_URL,
            include_layers=[2, 5],
            gen_full_kb=False,
        )
        with patch("routes.prepare._get_json", side_effect=_make_get_json_side_effect(SERVICE_URL)):
            layers = await _prepare_from_service(req, None, None, None, LOGGER)

        uris = {l.uri for l in layers.layers}
        assert f"{SERVICE_URL}/2" in uris
        assert f"{SERVICE_URL}/5" in uris
