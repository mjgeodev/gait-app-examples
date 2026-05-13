from __future__ import annotations

import random
from typing import List, Literal, Optional

from pydantic import BaseModel, Field

from .fel_base import FEL1, TextMeta
from .fel_column import Column
from ..monad import Option, option


class SpatialRelation(BaseModel):
    """
    A class representing a spatial relationship between geographic features.

    Attributes
    ----------
    text : str
        The natural language text describing the spatial relationship.
    relation : Literal["INTERSECT", "DISTANCE", "CONTAIN", "WITHIN"]
        The type of spatial relationship.
    distance : Optional[float]
        The distance value for distance-based relationships. Required when relation is "WITHIN_A_DISTANCE".
    unit : Optional[Literal["METERS", "MILES", "KILOMETERS", "FEET", "YARDS"]]
        The unit of measurement for the distance. Required when distance is specified.
    invert : bool
        Whether to invert the spatial relationship (e.g., NOT CONTAINS). Defaults to False.
    """

    text: str
    relation: Literal["INTERSECT", "DISTANCE", "CONTAIN", "WITHIN"]
    distance: Optional[float] = Field(None)
    unit: Optional[Literal["METERS", "KILOMETERS", "FEET", "MILES", "YARDS"]] = Field(None)
    invert: bool = Field(False)

    class Config:
        slots = True
        # frozen = True


class Layer(BaseModel):
    """
    A class representing a geospatial layer.

    Attributes
    ----------
    name : str
        The name of the layer.
    alias : str
        The alias of the layer.
    stype : Literal["Point", "Polyline", "Polygon", "Multipoint", "Table"]
        The spatial type of the layer.
    hints : List[str]
        A list of hints for the layer.
    columns : List[Column]
        The list of columns in the layer.
    display : Optional[str]
        The name of the column used to display the layer.
    subtype : Optional[str]
        The name of the column used to define the subtype of the layer.
    uri : str
        The URI of the layer.
    """

    name: str
    alias: str
    stype: Literal["Point", "Polyline", "Polygon", "Multipoint", "Table"]
    display: Optional[str] = Field(None, alias="display")
    subtype: Optional[str] = Field(None, alias="subtype")
    columns: List[Column] = Field(default_factory=list)
    hints: List[str] = Field(default_factory=list)
    uri: str

    class Config:
        slots = True
        # frozen = True

    def model_post_init(
            self,
            __context,
    ):
        """Post-initialization processing.

        Strips leading and trailing whitespace from the name field.
        If alias is empty, sets it to the lowercase value of name.
        """
        self.name = self.name.strip()
        if not self.alias:
            self.alias = self.name.replace("_", " ").lower()

    def __eq__(
            self,
            other,
    ) -> bool:
        """Check equality based on layer name only.

        :param other: The other object to compare with.
        :return: True if both are Layer instances with the same name, False otherwise.
        """
        return isinstance(other, Layer) and self.name == other.name

    def __ne__(
            self,
            other,
    ) -> bool:
        """Check not equality based on layer name only.

        :param other: The other object to compare with.
        :return: True if layers are not equal, False otherwise.
        """
        return not self.__eq__(other)

    def __add__(
            self,
            that: "Layer",
    ) -> "Layer":
        """Add two Layer instances together.

        :param that: The other Layer instance to add.
        :return: A new Layer instance with combined attributes.
        """
        name_column = {_.name: _ for _ in self.columns}
        for column in that.columns:
            if column.name not in name_column:
                name_column[column.name] = column
            else:
                name_column[column.name] += column

        return Layer(
            name=self.name,
            alias=that.alias,
            stype=that.stype,
            display=that.display,
            columns=list(name_column.values()),
            hints=list(set(self.hints + that.hints)),
            uri=that.uri,
        )

    @property
    def is_point(
            self,
    ):
        """Check if this layer is a point layer.

        :return: True if this layer is a point layer, False otherwise.
        """
        return self.stype == "Point"

    @property
    def is_polygon(
            self,
    ):
        """Check if this layer is a polygon layer.

        :return: True if this layer is a polygon layer, False otherwise.
        """
        return self.stype == "Polygon"

    @property
    def is_polyline(
            self,
    ):
        """Check if this layer is a polyline layer.

        :return: True if this layer is a polyline layer, False otherwise.
        """
        return self.stype == "Polyline"

    @property
    def column_names(
            self,
    ) -> List[str]:
        """Get column names without geometry columns.

        :return: List[str]
        """
        return [_.name for _ in self.columns if _.dtype != "Geometry"]

    @property
    def columns_without_subtype(
            self,
    ) -> List[Column]:
        """Get columns without the subtype column.

        :return: List[Column]
        """
        return [_ for _ in self.columns if _.name != self.subtype]

    @property
    def attributes(
            self,
    ) -> str:
        """Create 'attributes' string to be used in a system prompt.

        :return: A formatted string describing the layer attributes and hints.
        """
        if self.stype == "Table":
            line = [f"Table: {self.alias}", "Fields:"]
        else:
            line = [f"Layer: {self.alias}", f"Geometry: {self.stype}", "Fields:"]
        line.extend([f"- {_.attributes}" for _ in self.columns])
        if self.hints:
            line.append("Hints:")
            for hint in self.hints:
                line.append(f"- {hint}")
        for column in self.columns:
            if column.hints:
                for hint in column.hints:
                    line.append(f"- {hint}")
        line.append("\n")
        return "\n".join(line)

    @property
    def has_subtype(
            self,
    ) -> bool:
        """Property to check if the Layer object has a subtype.

        :return: True if the layer has a subtype, False otherwise.
        """
        return bool(self.subtype)

    @property
    def has_display(
            self,
    ) -> bool:
        """Property to check if the Layer object has a display column.

        :return: True if the layer has a display column, False otherwise.
        """
        return bool(self.display)

    @property
    def has_columns(
            self,
    ) -> bool:
        """Property to check if the Layer object has columns.

        :return: True if the layer has columns, False otherwise.
        """
        return bool(self.columns)

    @property
    def has_hints(
            self,
    ) -> bool:
        """Property to check if the Layer object has hints.

        :return: True if the layer has hints, False otherwise.
        """
        return bool(self.hints)

    @property
    def subtype_column(
            self,
    ) -> Column:
        """Property to get the subtype column.

        :return: Option containing the Column if found, Empty otherwise.
        """
        subtype_lower = self.subtype.lower() if self.subtype else ""
        return next(filter(lambda
            _: _.name.lower() == subtype_lower, self.columns), None)

    @property
    def subtypes(
            self,
    ) -> List[str]:
        """Property to get the list of subtypes.

        :return: List of subtypes.
        """
        column = self.subtype_column
        return list(column.keyval.values()) if column else []

    def code_name_items(
            self,
    ):
        """Property to get the list of (code, name) tuples for the subtype column.

        :return: List of (code, name) tuples.
        """
        column = self.subtype_column
        return column.keyval.items() if column else []

    def find_column(
            self,
            name: str,
    ) -> Option[Column]:
        """Find a column by name.

        :param name: The name of the column.
        :return: Option containing the Column if found, Empty otherwise.
        """
        name_lower = name.lower() if name else ""
        column = next(filter(lambda
            _: _.name.lower() == name_lower, self.columns), None)
        return option(column)

    def find_columns(
            self,
            names: List[str],
    ) -> List[Column]:
        """Find columns by name.

        :param names: List of column names.
        :return: List[Column]
        """
        names_lower = [_.lower() for _ in names]
        return [_ for _ in self.columns if _.name.lower() in names_lower]

    def find_first_string_column(
            self,
    ) -> Option[Column]:
        """Find the first column of dtype String.

        :return: Option containing the first Column with dtype String, Empty if not found
        """
        column = next(filter(lambda
            _: _.dtype == "String", self.columns), None)
        return option(column)

    def prune_columns(
            self,
            min_len_values: int = 1,
    ) -> "Layer":
        """Return a Layer instance with pruned columns with no values.

        :param min_len_values: Minimum number of values per column.
        :return: A new Layer instance with pruned columns.
        """
        columns = [_ for _ in self.columns if len(_.values) >= min_len_values]
        return Layer(
            name=self.name,
            alias=self.alias,
            stype=self.stype,
            hints=self.hints,
            columns=columns,
            display=self.display,
            uri=self.uri,
        )

    def to_ddl(
            self,
            columns: Optional[List[Column]] = None,
    ) -> str:
        """Convert a Layer instance to a SQL CREATE TABLE statement.

        :param columns: Optional list of columns to include in the table.
        :return: A SQL DDL string for creating the table.
        """
        columns = columns or self.columns
        table_name = self.name.replace(" ", "_")
        ddl = [
            # f"-- {self.alias}",
            f"CREATE TABLE {table_name} ("
        ]

        # Add columns
        column_definitions = [column.to_ddl() for column in columns]
        if self.stype != "Table":
            column_definitions.append(f" geom GEOMETRY({self.stype})")

        ddl.append(",\n".join(column_definitions))
        ddl.append(");")

        # Table comment from layer hints
        if self.hints:
            hints = [hint.strip() for hint in self.hints]
            table_comment = ";".join(hints).replace("'", " ").strip()
            ddl.append(f"COMMENT ON TABLE {table_name} IS '{table_comment}';")

        # Column comments from column hints
        for column in columns:
            if column.hints:
                hints = [hint.strip() for hint in column.hints]
                column_comment = ";".join(hints).replace("'", " ").strip()
                ddl.append(f"COMMENT ON COLUMN {table_name}.{column.name} IS '{column_comment}';")

        return "\n".join(ddl)

    def create_fel_line(
            self,
            col1: Optional[Column] = None,
            col2: Optional[Column] = None,
            col3: Optional[Column] = None,
            show: bool = True,
            code: str | None = None,
            name: str | None = None,
    ) -> TextMeta:
        """Create a FEL line with natural language text and FEL expression.

        :param col1: First column to include in the FEL line.
        :param col2: Second column to include in the FEL line.
        :param col3: Third column to include in the FEL line.
        :param show: Whether to include a "show" verb at the beginning. Defaults to True.
        :param code: Optional code to use for the subtype column.
        :param name: Optional name to use for the subtype column.
        :return: A TextMeta object containing the natural language and FEL expression.
        """
        expr = []
        cond = ""
        subt = self.find_column(self.subtype).get_or_else(None)
        if subt:
            if code is None or name is None:
                keyval = random.choice(subt.keyval_list)
                code = keyval["k"]
                name = keyval["v"].lower()
            else:
                name = name.lower()
            line = [self._get_show(), name, self.alias] if show else [name, self.alias]
            cond = f"{subt.name} = {code}"
        else:
            line = [self._get_show(), self.alias] if show else [self.alias]

        if col1:
            line.append(random.choice(["where", "with"]))
            line1, expr1 = col1.create_line()
            line.append(line1)
            expr.append(expr1)

        if col2:
            oper1, oper2 = self._get_oper()
            line.append(oper1)
            expr.append(oper2)
            line2, expr2 = col2.create_line()
            line.append(line2)
            expr.append(expr2)

        if col3:
            oper1, oper2 = self._get_oper()
            line.append(oper1)
            expr.append(oper2)
            line3, expr3 = col3.create_line()
            line.append(line3)
            expr.append(expr3)

        line = " ".join(line)
        expr = " ".join(expr)
        if cond and expr:
            expr = f"{cond} and ({expr})"
        elif cond:
            expr = cond
        return TextMeta(text=line, meta=FEL1(layer=self.name, where=expr))

    @staticmethod
    def _get_oper(
    ) -> tuple[str, str]:
        """Get a random operator pair for combining conditions.

        :return: A tuple of (natural language operator, SQL operator).
        """
        oper1, oper2 = random.choice(
            [
                ("and", "and"),
                ("and where", "and"),
                ("or", "or"),
                ("or where", "or"),
            ],
        )
        return oper1, oper2

    @staticmethod
    def _get_show(
    ) -> str:
        """Get a random "show" verb for starting FEL queries.

        :return: A random action verb string.
        """
        return random.choice(
            [
                "Show",
                "Show all",
                "Show me",
                "Show me all",
                "Find",
                "Find all",
                "Locate",
                "Locate all",
                "Identify",
                "Identify all",
                "List",
                "List all",
                "Select",
                "Select all",
                "Display",
                "Display all",
                "Display on the map",
                "Display on the map all",
                "Get",
                "Get all",
                "Retrieve",
                "Retrieve all",
                "I need",
                "I need all",
            ],
        )
