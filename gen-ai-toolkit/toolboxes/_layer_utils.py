"""Shared utilities for ArcGIS toolbox layer filtering."""


def should_skip_layer(layer, layer_name, include_layers=None, exclude_layers=None):
    """Return True if the layer should be skipped during processing.

    :param layer: An arcpy Layer object.
    :param layer_name: The display name of the layer (typically layer.longName).
    :param include_layers: Optional list of layer names to include. If non-empty, only these layers are processed.
    :param exclude_layers: Optional list of layer names to exclude.
    :return: True if the layer should be skipped.
    """
    if layer.isGroupLayer or layer.isBasemapLayer or layer.isRasterLayer:
        return True

    if layer.supports("isBroken") and layer.isBroken:
        return True

    if not layer.supports("dataSource"):
        return True

    if exclude_layers and layer_name in exclude_layers:
        return True

    if include_layers and layer_name not in include_layers:
        return True

    return False


def parse_arcpy_multivalue(text):
    """Parse an arcpy multi-value string parameter into a list of clean names.

    :param text: Semicolon-delimited string with optionally quoted names, or None.
    :return: List of unquoted name strings.
    """
    if not text:
        return []
    return [v.replace("'", "") for v in text.split(";")]
