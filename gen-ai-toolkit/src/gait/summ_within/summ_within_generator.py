from __future__ import annotations

import random

from .summ_within import SummarizeWithinModel
from ..fel import Layer, Layers
from ..field_statistic import FieldStatistic

# Statistics supported by Summarize Within
# Sum—The total value of all the points in each polygon will be calculated.
# Mean—The average or mean value of all the points in each polygon will be calculated.
# Min—The smallest value of all the points in each polygon will be identified.
# Max—The largest value of all the points in each polygon will be identified.
# Stddev—The standard deviation of all the points in each polygon will be calculated.
NUMERIC_STATISTICS = ("Sum", "Mean", "Min", "Max", "Stddev")


class SummarizeWithinGenerator:
    def __init__(
            self,
            layers: Layers | None = None,
    ):
        """Initialize the SummarizeWithinGenerator with an optional Layers collection.

        :param layers: Optional Layers collection to use for generation. If provided,
                      the generator can be called without arguments.
                      Defaults to None.
        """
        self.layers = layers

    @staticmethod
    def _get_polygon_layers(
            layers: Layers,
    ) -> list[Layer]:
        """Filter layers to only include polygon layers.

        :param layers: The layers collection to filter.
        :return: List of layers that have stype == "Polygon".
        """
        return [layer for layer in layers.layers if layer.is_polygon]

    @staticmethod
    def _get_all_summable_columns(
            layer: Layer,
    ) -> list[str]:
        """Get all columns available for summarization (numeric and date types only).

        :param layer: The layer to extract columns from.
        :return: List of supported numeric column names.
        """
        return [
            col.name for col in layer.columns if col.dtype != "String"
        ]

    def _generate(
            self,
            layer1: Layer,
            layer2: Layer,
            min_stat_fields: int,
            max_stat_fields: int,
            min_where_conditions: int,
            max_where_conditions: int,
    ) -> SummarizeWithinModel:
        """Generate a random Summarize Within configuration.

        Randomly selects 0-3 numeric columns from layer2 to create statistics for,
        and 0-2 where conditions for filtering layers.

        Supported column types: SHORT, LONG, FLOAT, DOUBLE, BIGINTEGER
        Statistics: Sum, Mean, Min, Max, Stddev

        :param layer1: The polygon layer (must have stype == "Polygon").
        :param layer2: The layer to be summarized.
        :param min_stat_fields: Minimum number of field statistics to generate.
        :param max_stat_fields: Maximum number of field statistics to generate.
        :param min_where_conditions: Minimum number of where conditions to generate.
        :param max_where_conditions: Maximum number of where conditions to generate.
        :return: A SummarizeWithinModel configuration.
        """
        # Create field statistics with random statistics for each column
        field_statistics = []
        # Get supported columns from layer2 for statistics
        columns = self._get_all_summable_columns(layer2)
        columns_len = len(columns)
        # Randomly select columns for field statistics
        k = random.randint(
            min(min_stat_fields, columns_len),
            min(max_stat_fields, columns_len))
        # choices: Can have repeats vs sample: Always unique elements
        columns = random.choices(columns, k=k)
        field_statistics = [
            FieldStatistic(field=col, statistic=random.choice(NUMERIC_STATISTICS))
            for col in columns
        ]

        # Generate where conditions for layer1
        columns = layer1.columns
        columns_len = len(columns)
        k = random.randint(
            min(min_where_conditions, columns_len),
            min(max_where_conditions, columns_len))
        rc = random.choices(columns, k=k)
        line_fel = layer1.create_fel_line(**{f"col{i}": v for i, v in enumerate(rc, start=1)})
        where1 = line_fel.meta.where

        columns = layer2.columns
        columns_len = len(columns)
        k = random.randint(
            min(min_where_conditions, columns_len),
            min(max_where_conditions, columns_len))
        rc = random.choices(columns, k=k)
        line_fel = layer2.create_fel_line(**{f"col{i}": v for i, v in enumerate(rc, start=1)})
        where2 = line_fel.meta.where

        return SummarizeWithinModel(
            layer1=layer1.name,
            layer2=layer2.name,
            where1=where1,
            where2=where2,
            field_statistics=field_statistics,
        )

    def __call__(
            self,
            layers: Layers | None = None,
            min_stat_fields: int = 0,
            max_stat_fields: int = 3,
            min_where_conditions: int = 0,
            max_where_conditions: int = 2,
    ) -> SummarizeWithinModel:
        """Generate a random Summarize Within configuration from a collection of layers.

        Randomly selects one polygon layer (stype == "Polygon") as layer1 and another
        layer as layer2 (which can be any geometry type), then generates a configuration
        with 0-3 field statistics (numeric types only) and 0-2 where conditions for each layer.

        Supported column types: SHORT, LONG, FLOAT, DOUBLE, BIGINTEGER
        Statistics: Sum, Mean, Min, Max, Stddev

        :param layers: A Layers collection containing one or more layers. If not provided,
                      uses the layers passed to __init__. Defaults to None.
        :param min_stat_fields: Minimum number of field statistics to generate.
        :param max_stat_fields: Maximum number of field statistics to generate.
        :param min_where_conditions: Minimum number of where conditions to generate.
        :param max_where_conditions: Maximum number of where conditions to generate.
        :return: A SummarizeWithinModel configuration.
        :raises ValueError: If no layers are provided and none were set during initialization.
        :raises IndexError: If the layers collection is empty or has no polygon layers.
        """
        if layers is None:
            if self.layers is None:
                raise ValueError(
                    "No layers provided. Pass layers to the generator call or initialize "
                    "SummarizeWithinGenerator with layers."
                )
            layers = self.layers

        # Get polygon layers for layer1
        polygon_layers = self._get_polygon_layers(layers)
        if not polygon_layers:
            raise IndexError(
                "No polygon layers found in the provided layers collection. "
                "Layer1 must be a polygon layer (stype == 'Polygon')."
            )

        # Randomly select a polygon layer as layer1
        layer1 = random.choice(polygon_layers)

        # Randomly select any layer as layer2 (can be different from layer1)
        layers = [_ for _ in layers.layers if _.name != layer1.name]
        layer2 = random.choice(layers)

        return self._generate(
            layer1,
            layer2,
            min_stat_fields, max_stat_fields,
            min_where_conditions, max_where_conditions
        )
