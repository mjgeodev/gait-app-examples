from __future__ import annotations

from pathlib import Path

from ..dialog import Dialog
from ..field_statistic import STAT_FUNC_DUCKDB
from ..flow import Node
from ..observer import Observer
from ..scratchpad import Scratchpad
from ..sql_sanitize import sanitize_identifier, sanitize_where_clause
from .summ_stat import SummaryStatisticModel


class SummaryStatisticDuckdb(Node):
    """Flow node that executes summary statistics against DuckDB.

    Reads ``scratchpad.summ_stat`` (a :class:`SummaryStatisticModel`), builds
    an aggregation SQL query with optional GROUP BY (case fields), executes it,
    and stores the result as a table in ``scratchpad.data``.

    :param home_folder: Path to the folder containing the DuckDB database file.
        The database filename is derived from the folder's stem with a ``.ddb``
        extension.
    :param kwargs: Additional keyword arguments passed to :class:`Node`.
    """

    def __init__(
            self,
            home_folder: str | Path | None = None,
            **kwargs,
    ) -> None:
        super().__init__(**kwargs)

        import duckdb

        folder = Path(home_folder)
        db_path = folder / f"{folder.stem}.ddb"
        self.con = duckdb.connect(str(db_path), read_only=True)

    @staticmethod
    def _build_sql(
            model: SummaryStatisticModel,
    ) -> str:
        """Build a SQL aggregation query from a SummaryStatisticModel.

        :param model: The summary statistics configuration.
        :return: The SQL query string.
        """
        # --- Aggregate expressions ---
        agg_exprs = []
        for fs in model.field_statistics:
            func = STAT_FUNC_DUCKDB.get(fs.statistic.lower())
            if func:
                field = sanitize_identifier(fs.field)
                alias = f"{fs.statistic.lower()}_{field}"
                sanitize_identifier(alias)
                agg_exprs.append(f"{func}({field}) AS {alias}")

        # --- SELECT clause ---
        select_parts = []
        if model.case_field:
            select_parts.extend(sanitize_identifier(cf) for cf in model.case_field)
        if agg_exprs:
            select_parts.extend(agg_exprs)
        else:
            select_parts.append("COUNT(*) AS count_rows")

        select_clause = ", ".join(select_parts)

        # --- FROM + WHERE ---
        layer = sanitize_identifier(model.layer.replace(" ", "_"))
        sanitize_where_clause(model.where)
        sql = f"SELECT {select_clause} FROM {layer}"
        if model.where:
            sql += f" WHERE {model.where}"

        # --- GROUP BY ---
        if model.case_field:
            group_clause = ", ".join(sanitize_identifier(cf) for cf in model.case_field)
            sql += f" GROUP BY {group_clause}"
            sql += f" ORDER BY {group_clause}"

        return sql

    def exec(
            self,
            scratchpad: Scratchpad,
            observer: Observer,
            dialog: Dialog | None = None,
    ) -> str:
        """Execute the summary statistics query against DuckDB.

        Reads ``scratchpad.summ_stat`` (a :class:`SummaryStatisticModel`),
        builds and runs the aggregation SQL, and stores the result in
        ``scratchpad.data`` with ``scratchpad.dtype="table"``.

        :param scratchpad: A scratchpad instance.
        :param observer: An Observer instance.
        :param dialog: A Dialog instance.
        :return: The default action string.
        """
        import pandas as pd

        model: SummaryStatisticModel = scratchpad.summ_stat

        sql = self._build_sql(model)
        observer(sql, "DuckDB")

        pdf: pd.DataFrame = self.con.execute(sql).fetchdf()
        observer(f"{len(pdf)} rows", "DuckDB")

        scratchpad.data = pdf.to_dict(orient="records")
        scratchpad.dtype = "table"
        scratchpad.meta = model.layer
        scratchpad.sql = sql

        return Node.DEFAULT

    def close(
            self,
    ) -> None:
        """Close open resources."""
        self.con.close()
