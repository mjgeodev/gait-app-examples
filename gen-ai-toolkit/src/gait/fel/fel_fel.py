from __future__ import annotations

import random
from datetime import datetime
from typing import Callable, List, Optional, Tuple

from .fel_base import FEL1, FEL2, TextMeta
from .fel_column import Column, ColumnType
from .fel_layer import Layer
from .fel_layers import Layers

# Spatial operation lookup: (lhs_stype, rhs_stype) -> list of TextMeta methods
_SPATIAL_OPS = {
    ("Point", "Point"): [TextMeta.distance],
    ("Point", "Polyline"): [TextMeta.distance],
    ("Point", "Polygon"): [TextMeta.distance, TextMeta.within],
    ("Polyline", "Point"): [TextMeta.distance],
    ("Polyline", "Polyline"): [TextMeta.distance, TextMeta.intersect],
    ("Polyline", "Polygon"): [TextMeta.distance, TextMeta.intersect, TextMeta.within],
    ("Polygon", "Point"): [TextMeta.distance, TextMeta.contain],
    ("Polygon", "Polyline"): [TextMeta.distance, TextMeta.intersect, TextMeta.contain],
}
_SPATIAL_OPS_DEFAULT = [TextMeta.distance, TextMeta.intersect, TextMeta.contain, TextMeta.within]


class FEL:
    def __init__(
            self,
            layers: Layers | List[Layer],
            use_ilike: bool = False,
    ) -> None:
        """Initialize the FEL class.

        :param layers: The list of geospatial layers or Layers instance.
        :param use_ilike: If True, treat the column values using I-like syntax. Default is False.
        """
        match layers:
            case list() if all(isinstance(_, Layer) for _ in layers):
                self.layers = layers
            case Layers():
                self.layers = layers.layers
            case _:
                self.layers = []
        self.like = "ILIKE" if use_ilike else "LIKE"

    def __call__(
            self,
    ) -> TextMeta:
        """Call create_line_0 method to generate a line.

        :return: TextMeta instance.
        """
        return self.create_line_0()

    def attributes(
            self,
    ) -> str:
        """Method to return the attributes of the layers to be used in a system message."""
        return "\n".join([_.attributes for _ in self.layers])

    # ------------------------------------------------------------------
    # Text column generators
    # ------------------------------------------------------------------

    def create_text_eq(
            self,
            line: List[str],
            column: Column,
    ) -> str:
        name = column.name
        data = random.choice(column.values)
        text = column.keyval.get(data, data)
        line.append(
            random.choice(
                [
                    "is",
                    "is equal to",
                    "is the same as",
                    "=",
                ],
            ),
        )
        line.append(text.lower())
        if column.has_domain:
            data = data.replace("'", "\\'")
            return f"{name} = '{data}'"
        else:
            text = text.replace("'", "\\'")
            return f"{name} = '{text}'"

    def create_text_ne(
            self,
            line: List[str],
            column: Column,
    ) -> str:
        name = column.name
        data = random.choice(column.values)
        text = column.keyval.get(data, data)
        line.append(
            random.choice(
                [
                    "is not",
                    "is not equal to",
                    "is different from",
                    "!=",
                    "<>",
                ],
            ),
        )
        line.append(text.lower())
        if column.has_domain:
            data = data.replace("'", "\\'")
            return f"{name} <> '{data}'"
        else:
            text = text.replace("'", "\\'")
            return f"{name} <> '{text}'"

    def create_text_like(
            self,
            line: List[str],
            column: Column,
    ) -> str:
        name = column.name
        data = random.choice(column.values)
        text = column.keyval.get(data, data)
        text = random.choice(text.split(" "))
        line.append(
            random.choice(
                [
                    "is like",
                    "has",
                    "contains",
                    "matches",
                ],
            ),
        )
        line.append(text.lower())
        if column.has_domain:
            data = data.replace("'", "\\'")
            return f"{name} = '{data}'"
        else:
            text = text.replace("'", "\\'")
            return f"{name} {self.like} '%{text}%'"

    def create_text_not_like(
            self,
            line: List[str],
            column: Column,
    ) -> str:
        name = column.name
        data = random.choice(column.values)
        text = column.keyval.get(data, data)
        text = random.choice(text.split(" "))
        line.append(
            random.choice(
                [
                    "is not like",
                    "does not include",
                    "does not contain",
                    "does not match",
                    "excludes",
                    "that does not match",
                ],
            ),
        )
        line.append(text.lower())
        if column.has_domain:
            data = data.replace("'", "\\'")
            return f"{name} <> '{data}'"
        else:
            text = text.replace("'", "\\'")
            return f"{name} NOT {self.like} '%{text}%'"

    def create_text_starts(
            self,
            line: List[str],
            column: Column,
    ) -> str:
        name = column.name
        data = random.choice(column.values)
        text = column.keyval.get(data, data)
        text = text.split(" ")[0]
        line.append(
            random.choice(
                [
                    "starts with",
                    "starting with",
                    "prefixes with",
                    "beginning with",
                ],
            ),
        )
        line.append(text.lower())
        if column.has_domain:
            data = data.replace("'", "\\'")
            return f"{name} = '{data}'"
        else:
            text = text.replace("'", "\\'")
            return f"{name} {self.like} '{text}%'"

    def create_text_ends(
            self,
            line: List[str],
            column: Column,
    ) -> str:
        name = column.name
        data = random.choice(column.values)
        text = column.keyval.get(data, data)
        text = text.split(" ")[-1]
        line.append(
            random.choice(
                [
                    "ends with",
                    "ending with",
                    "suffixes with",
                    "terminating with",
                    "terminated with",
                ],
            ),
        )
        line.append(text.lower())
        if column.has_domain:
            data = data.replace("'", "\\'")
            return f"{name} = '{data}'"
        else:
            text = text.replace("'", "\\'")
            return f"{name} {self.like} '%{text}'"

    def create_text_blank(
            self,
            line: List[str],
            column: Column,
    ) -> str:
        name = column.name
        line.append(
            random.choice(
                [
                    "is blank",
                    "is unspecified or empty",
                    "is unspecified",
                    "is empty",
                ],
            ),
        )
        return f"{name} = ''"

    def create_text_not_blank(
            self,
            line: List[str],
            column: Column,
    ) -> str:
        name = column.name
        line.append(
            random.choice(
                [
                    "is not blank",
                    "is specified (not blank)",
                ],
            ),
        )
        return f"{name} <> ''"

    def create_text(
            self,
            line: List[str],
            column: Column,
    ) -> str:
        arr1 = [
            self.create_text_eq,
            self.create_text_ne,
            self.create_text_like,
            self.create_text_not_like,
            self.create_text_starts,
            self.create_text_ends,
            self.create_text_blank,
            self.create_text_not_blank,
        ]
        arr2 = [
            self.create_text_eq,
            self.create_text_ne,
        ]
        oper = random.choice(arr2 if column.has_domain else arr1)
        return oper(line, column)

    # ------------------------------------------------------------------
    # Numeric column generators
    # ------------------------------------------------------------------

    def _convert_nume(
            self,
            column: Column,
            data: str,
            text: str,
    ) -> Tuple[str, str]:
        """Apply unit conversion and int casting to numeric data/text."""
        if column.utype:
            unit = random.choice(ColumnType.UNIT_TYPE_MAPPING.get(
                ColumnType.UNIT_TO_TYPE_MAPPING.get(column.utype, ""), []
            ))
            factor = ColumnType.UNIT_CONVERSION_MAPPING.get((column.utype, unit), 1.0)
            data_f = float(data) * factor
            text = f"{data_f} {random.choice(ColumnType.UNITS_MAPPING.get(unit, []))}".strip()
            data = f"cast({data_f} * {1 / factor} as {column.stype})"
        elif column.is_int:
            data = f"cast({data} as {column.stype})"
        return data, text

    def create_nume_eq(
            self,
            line: List[str],
            column: Column,
    ) -> str:
        name = column.name
        data = random.choice(column.values)
        text = column.keyval.get(data, data)
        data, text = self._convert_nume(column, data, text)
        line.append(random.choice(["is", "="]))
        line.append(text)
        return f"{name} = {data}"

    def create_nume_ne(
            self,
            line: List[str],
            column: Column,
    ) -> str:
        name = column.name
        data = random.choice(column.values)
        text = column.keyval.get(data, data)
        line.append(
            random.choice(
                [
                    "is not",
                    "<>",
                    "!=",
                    "excludes",
                    "is different from",
                ],
            ),
        )
        data, text = self._convert_nume(column, data, text)
        line.append(text)
        return f"{name} <> {data}"

    def create_nume_lt(
            self,
            line: List[str],
            column: Column,
    ) -> str:
        name = column.name
        data = random.choice(column.values)
        text = column.keyval.get(data, data)
        line.append(
            random.choice(
                [
                    "<",
                    "is less than",
                    "is below",
                    "is smaller than",
                    "below",
                    "not above",
                    "not exceeding",
                ],
            ),
        )
        data, text = self._convert_nume(column, data, text)
        line.append(text)
        return f"{name} < {data}"

    def create_nume_gt(
            self,
            line: List[str],
            column: Column,
    ) -> str:
        name = column.name
        data = random.choice(column.values)
        text = column.keyval.get(data, data)
        line.append(
            random.choice(
                [
                    ">",
                    "is greater than",
                    "is above",
                    "above",
                    "exceeding",
                    "larger than",
                    "not below",
                ],
            ),
        )
        data, text = self._convert_nume(column, data, text)
        line.append(text)
        return f"{name} > {data}"

    def create_nume_bt(
            self,
            line: List[str],
            column: Column,
    ) -> str:
        name = column.name
        data1 = random.choice(column.values)
        data2 = random.choice(column.values)
        nume1 = float(data1)
        nume2 = float(data2)
        if nume2 < nume1:
            data1, data2 = data2, data1
        op1, op2 = random.choice(
            [
                ("between", "and"),
                ("ranging from", "to"),
                ("from", "to"),
            ],
        )
        line.append(op1)
        line.append(data1)
        line.append(op2)
        line.append(data2)

        if column.is_int:
            data1 = f"cast({data1} as {column.stype})"
            data2 = f"cast({data2} as {column.stype})"

        return f"{name} BETWEEN {data1} AND {data2}"

    def create_nume(
            self,
            line: List[str],
            column: Column,
    ) -> str:
        arr1 = [
            self.create_nume_eq,
            self.create_nume_ne,
            self.create_nume_lt,
            self.create_nume_gt,
            self.create_nume_bt,
        ]
        arr2 = [
            self.create_nume_eq,
            self.create_nume_ne,
        ]
        oper = random.choice(arr2 if column.has_domain else arr1)
        return oper(line, column)

    # ------------------------------------------------------------------
    # Temporal column generators
    # ------------------------------------------------------------------

    def create_date_text(
            self,
            column: Column,
    ) -> Tuple[str, str]:
        patterns = [
            "%Y",
            "%b %Y",
            "%b %y",
            "%B %Y",
            "%B %y",
        ]
        value = random.choice(column.values)
        value = value[:10]
        if "-" in value:
            ptime = datetime.strptime(value, "%Y-%m-%d")
        else:
            ptime = datetime.fromtimestamp(int(value))
        choice = random.choice(patterns)
        ftime = datetime.strftime(ptime, choice)
        ptime = datetime.strptime(ftime, choice)
        value = datetime.strftime(ptime, "%Y-%m-%d")
        return value, ftime

    def create_time_text(
            self,
            column: Column,
    ) -> Tuple[str, str]:
        patterns = [
            "%H:%M",
            "%I:%M %p",
            "%I:%M",
            "%H:%M:%S",
        ]
        value = random.choice(column.values)
        if ":" in value:
            ptime = datetime.strptime(value, "%H:%M:%S")
        else:
            ptime = datetime.fromtimestamp(int(value))
        choice = random.choice(patterns)
        ftime = datetime.strftime(ptime, choice)
        ptime = datetime.strptime(ftime, choice)
        value = datetime.strftime(ptime, "%H:%M:%S")
        return value, ftime

    def _create_temporal_cmp(
            self,
            line: List[str],
            column: Column,
            text_fn: Callable,
            prefix: str,
            sql_op: str,
            text_choices: List[str],
    ) -> str:
        name = column.name
        data, text = text_fn(column)
        line.append(random.choice(text_choices))
        line.append(text)
        return f"{name} {sql_op} {prefix} '{data}'"

    def _create_temporal_bt(
            self,
            line: List[str],
            column: Column,
            text_fn: Callable,
            prefix: str,
    ) -> str:
        name = column.name
        data1, text1 = text_fn(column)
        data2, text2 = text_fn(column)
        line.extend(["between", text1, "and", text2])
        return f"{name} BETWEEN {prefix} '{data1}' AND {prefix} '{data2}'"

    def create_date(
            self,
            line: List[str],
            column: Column,
    ) -> str:
        fn = self.create_date_text
        p = "timestamp"
        oper = random.choice([
            lambda l, c: self._create_temporal_cmp(l, c, fn, p, "=", ["=", "is", "on", "is on"]),
            lambda l, c: self._create_temporal_cmp(l, c, fn, p, "<>", ["!=", "<>", "is not", "is not on"]),
            lambda l, c: self._create_temporal_cmp(l, c, fn, p, "<", ["<", "is before", "is not on or after"]),
            lambda l, c: self._create_temporal_cmp(l, c, fn, p, ">", [">", "is after", "is not on or before"]),
            lambda l, c: self._create_temporal_bt(l, c, fn, p),
        ])
        return oper(line, column)

    def create_time_only(
            self,
            line: List[str],
            column: Column,
    ) -> str:
        fn = self.create_time_text
        p = "time"
        oper = random.choice([
            lambda l, c: self._create_temporal_cmp(l, c, fn, p, "=", ["=", "is", "on", "is on"]),
            lambda l, c: self._create_temporal_cmp(l, c, fn, p, "<>", ["!=", "<>", "is not", "is not on"]),
            lambda l, c: self._create_temporal_cmp(l, c, fn, p, "<", ["<", "is before", "is not on or after"]),
            lambda l, c: self._create_temporal_cmp(l, c, fn, p, ">", [">", "is after", "is not on or before"]),
            lambda l, c: self._create_temporal_bt(l, c, fn, p),
        ])
        return oper(line, column)

    # ------------------------------------------------------------------
    # Line generators (FEL1 / FEL2)
    # ------------------------------------------------------------------

    def create_line_fel(
            self,
            col_min: int = 1,
            col_max: int = 2,
            layer: Optional[Layer] = None,
    ) -> TextMeta:
        if layer is None:
            layer = random.choice(self.layers)

        line = []
        expr = []
        cond = ""

        subt = layer.find_column(layer.subtype).get_or_else(None)
        if subt:
            keyval = random.choice(subt.keyval_list)
            key = keyval["k"]
            val = keyval["v"].lower()
            line.extend([val, layer.alias.lower()])
            cond = f"{subt.name} = {key}"
        else:
            line.append(layer.alias.lower())

        columns = layer.columns_without_subtype if subt else layer.columns
        columns = random.choices(
            columns, k=random.randint(col_min, col_max),
        )
        for index, column in enumerate(columns):
            if index == 0:
                line.append(random.choice(["where", "with"]))
            else:
                oper1, oper2 = random.choice(
                    [
                        ("and", "and"),
                        ("and where", "and"),
                        ("or", "or"),
                        ("or where", "or"),
                    ],
                )
                line.append(oper1)
                expr.append(oper2)
            line.append(column.alias)
            if column.dtype == "String":
                expr.append(self.create_text(line, column))
            elif column.dtype in ("Date", "DateOnly", "TimestampOffset"):
                expr.append(self.create_date(line, column))
            elif column.dtype == "TimeOnly":
                expr.append(self.create_time_only(line, column))
            else:
                expr.append(self.create_nume(line, column))

        line = " ".join(line)
        expr = " ".join(expr)
        if cond and expr:
            expr = f"{cond} and ({expr})"
        elif cond:
            expr = cond

        return TextMeta(
            text=line,
            meta=FEL1(
                layer=layer.name,
                where=expr
            ),
        )

    def create_line_1(
            self,
            col_min: int = 1,
            layer: Optional[Layer] = None,
    ) -> TextMeta:
        """Create and return a TextMeta instance with meta being an instance of FEL1.

        :param col_min: Minimum number of columns to include in the line.
        :param layer: Optional layer to use. If not provided, a random layer will be chosen.
        :return: A TextMeta instance.
        """
        show = random.choice(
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
                "Display on the map",
                "Display on the map all"
            ],
        )
        line_fel = self.create_line_fel(col_min=col_min, layer=layer)
        return TextMeta(meta=line_fel.meta, text=f"{show} {line_fel.text}")

    def create_line_0(
            self,
    ) -> TextMeta:
        return random.choice([self.create_line_1, self.create_line_2])()

    # ------------------------------------------------------------------
    # Spatial operations (FEL2)
    # ------------------------------------------------------------------

    def create_near(
            self,
            lhs: TextMeta,
            rhs: TextMeta,
    ) -> TextMeta:
        pref = random.choice(["nearest", "closest"])
        line = " ".join([lhs.text, pref, "to", rhs.text])
        fel2 = FEL2(
            layer1=lhs.meta.layer,
            where1=lhs.meta.where,
            layer2=rhs.meta.layer,
            where2=rhs.meta.where,
            relation="near",
            distance=20.0,
            unit="miles",
        )
        return TextMeta(text=line, meta=fel2)

    def select_stype(
            self,
            line_fel: TextMeta,
    ) -> str:
        """Get the spatial type of the layer from the line_fel.

        :param line_fel: The TextMeta instance.
        :return: The spatial type of the layer.
        """
        layer = next(filter(lambda _: _.name == line_fel.meta.layer, self.layers))
        return layer.stype

    def select_oper(
            self,
            lhs: TextMeta,
            rhs: TextMeta,
    ) -> Callable[[TextMeta, TextMeta], TextMeta]:
        key = (self.select_stype(lhs), self.select_stype(rhs))
        ops = _SPATIAL_OPS.get(key, _SPATIAL_OPS_DEFAULT)
        return random.choice(ops)

    def create_line_2(
            self,
            layer_lhs: Optional[Layer] = None,
            layer_rhs: Optional[Layer] = None,
    ) -> TextMeta:
        """Create and return a TextMeta instance with meta being an instance of FEL2.

        :param layer_lhs: The left-hand side layer.
        :param layer_rhs: The right-hand side layer.
        :return: TextMeta instance.
        """
        fel1 = self.create_line_1(col_min=0, layer=layer_lhs)
        fel2 = self.create_line_fel(col_min=0, layer=layer_rhs)
        oper = self.select_oper(fel1, fel2)
        return oper(fel1, fel2)
