from __future__ import annotations

import random

from .summ_stat import SummaryStatisticModel
from ..fel import Layer, Layers
from ..field_statistic import FieldStatistic

# Common statistics
NON_NUMERICAL_STATISTICS = ["MIN", "MAX", "COUNT", "FIRST", "LAST", "UNIQUE"]
# Statistics for numerical columns only
NUMERICAL_STATISTICS = ["SUM", "MEAN", "STD", "MEDIAN", "VARIANCE"] + NON_NUMERICAL_STATISTICS
# Numeric column type indicators
_NUMERIC_TYPES = {"Integer", "Double", "Single", "SmallInteger", "Float"}


class SummaryStatisticGenerator:
    def __init__(
            self,
            layers: Layers | None = None,
    ):
        """Initialize the SummaryStatisticGenerator with an optional Layers collection.

        :param layers: Optional Layers collection to use for generation. If provided,
                      the generator can be called without arguments.
                      Defaults to None.
        """
        self.layers = layers

    @staticmethod
    def _is_numeric_column(
            column_name: str,
            layer: Layer,
    ) -> bool:
        """Check if a column is numeric based on its data type.

        :param column_name: The name of the column to check.
        :param layer: The layer containing the column.
        :return: True if the column is numeric, False otherwise.
        """
        column = layer.find_column(column_name).get_or_else(None)
        if column is None:
            return False

        return any(dtype in column.dtype for dtype in _NUMERIC_TYPES)

    @staticmethod
    def _get_statistics_for_column(
            column_name: str,
            layer: Layer,
    ) -> list[str]:
        """Get appropriate statistics for a column based on its type.

        Numerical columns support: SUM, MEAN, MIN, MAX, COUNT, STD, MEDIAN
        Non-numerical columns support: MIN, MAX, COUNT

        :param column_name: The name of the column.
        :param layer: The layer containing the column.
        :return: List of valid statistics for this column.
        """
        if SummaryStatisticGenerator._is_numeric_column(column_name, layer):
            return NUMERICAL_STATISTICS
        else:
            return NON_NUMERICAL_STATISTICS

    def _generate(
            self,
            layer: Layer,
    ) -> SummaryStatisticModel:
        """Generate a random summary statistics configuration for a layer.

        Randomly selects 1-3 columns to create statistics for, and 0-2 case fields
        that are not part of the summary fields. Statistics are applied based on
        column data type:
        - Numerical columns: SUM, MEAN, MIN, MAX, COUNT, STD, MEDIAN
        - Non-numerical columns: MIN, MAX, COUNT

        :param layer: The layer to generate summary statistics for.
        :return: A SummaryStatisticModel configuration.
        """
        # Get all available columns from the layer
        column_names = layer.column_names
        columns_len = len(column_names)

        if not column_names:
            # If no columns available, return empty summary statistic
            return SummaryStatisticModel(layer=layer.name)

        # Randomly select 1-3 columns for field statistics
        num_stat_fields = random.randint(
            min(1, columns_len),
            min(3, columns_len)
        )
        stat_columns = random.choices(column_names, k=num_stat_fields)

        # Create field statistics with appropriate statistics for each column type
        field_statistics = [
            FieldStatistic(
                field=col,
                statistic=random.choice(self._get_statistics_for_column(col, layer))
            )
            for col in stat_columns
        ]

        # Get remaining columns for potential case fields
        remaining_columns = [col for col in column_names if col not in stat_columns]

        # Randomly select 0-2 case fields from remaining columns
        case_field = None
        if remaining_columns:
            num_case_fields = random.randint(0, min(2, len(remaining_columns)))
            if num_case_fields > 0:
                case_field = random.sample(remaining_columns, num_case_fields)

        where = []
        num_where_fields = random.randint(0, min(3, len(layer.columns)))
        if num_where_fields > 0:
            for index, column in enumerate(random.choices(layer.columns, k=num_where_fields)):
                _, sql = column.create_line()
                if index > 0:
                    where.append(random.choice(["and", "or"]))
                where.append(sql)

        return SummaryStatisticModel(
            layer=layer.name,
            where=" ".join(where),
            field_statistics=field_statistics,
            case_field=case_field
        )

    def __call__(
            self,
            layers: Layers | None = None,
    ) -> SummaryStatisticModel:
        """Generate a random summary statistics configuration from a collection of layers.

        Randomly selects one layer from the provided or stored Layers collection and
        generates a summary statistics configuration for it with 1-3 columns for
        statistics and 0-2 case fields. Statistics are applied based on column data type:
        - Numerical columns: SUM, MEAN, STD, MEDIAN, VARIANCE, MIN, MAX, COUNT
        - Non-numerical columns: MIN, MAX, COUNT, FIRST, LAST, UNIQUE

        :param layers: A Layers collection containing one or more layers. If not provided,
                      uses the layers passed to __init__. Defaults to None.
        :return: A SummaryStatisticModel configuration for a randomly selected layer.
        :raises ValueError: If no layers are provided and none were set during initialization.
        :raises IndexError: If the layers collection is empty.
        """
        if layers is None:
            if self.layers is None:
                raise ValueError(
                    "No layers provided. Pass layers to the generator call or initialize "
                    "SummaryStatisticGenerator with layers."
                )
            layers = self.layers

        return self._generate(random.choice(layers.layers))
