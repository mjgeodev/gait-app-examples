from pydantic import BaseModel


class FieldStatistic(BaseModel):
    """Represents a field and its associated statistic.

    :ivar field: The name of the field.
    :ivar statistic: The statistic to compute for the field.
    """

    field: str
    statistic: str


# Mapping from user-facing statistic names to DuckDB aggregate functions.
STAT_FUNC_DUCKDB = {
    "sum": "SUM",
    "mean": "AVG",
    "avg": "AVG",
    "average": "AVG",
    "min": "MIN",
    "minimum": "MIN",
    "max": "MAX",
    "maximum": "MAX",
    "std": "STDDEV_SAMP",
    "stddev": "STDDEV_SAMP",
    "count": "COUNT",
    "var": "VARIANCE",
    "variance": "VARIANCE",
    "median": "MEDIAN",
    "range": "RANGE",
}
