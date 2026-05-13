from __future__ import annotations

import random
from dataclasses import dataclass
from datetime import datetime
from typing import ClassVar, Dict, List, Mapping, Tuple

from pydantic import BaseModel, Field


@dataclass(frozen=True, slots=True)
class ColumnType:
    """
    A frozen class containing mappings for column data types to SQL DDL types.
    This class is immutable and should only be used for constant lookups.
    """
    # Map column data types to DDL types as a class variable.
    TYPE_MAPPING: ClassVar[Mapping[str, str]] = {
        "String": "VARCHAR",
        "SmallInteger": "SMALLINT",
        "Integer": "INTEGER",
        "BigInteger": "BIGINT",
        "Single": "REAL",
        "Double": "DOUBLE",
        "Float": "FLOAT",
        "Date": "DATE",
        "DateTime": "TIMESTAMP",
        "Boolean": "BOOLEAN",
        "Geometry": "GEOMETRY"
    }

    # Map unit types to their possible units as a class variable.
    UNIT_TYPE_MAPPING: ClassVar[Mapping[str, List[str]]] = {
        "Length": ["m", "km", "ft", "mi", "cm", "mm", "in", "yd", "nm"],
        "Area": ["m2", "km2", "ft2", "mi2", "ac", "ha", "cm2", "mm2", "in2", "yd2"],
        "Volume": ["m3", "L", "gal", "ft3"],
        "Time": ["s", "min", "h"],
        "Mass": ["kg", "g", "lb", "oz"],
        "Temperature": ["C", "F", "K"]
    }

    # Map units to their types as a class variable.
    UNIT_TO_TYPE_MAPPING: ClassVar[Mapping[str, str]] = {
        "m": "Length",
        "km": "Length",
        "ft": "Length",
        "mi": "Length",
        "cm": "Length",
        "mm": "Length",
        "in": "Length",
        "yd": "Length",
        "nm": "Length",
        "m2": "Area",
        "km2": "Area",
        "ft2": "Area",
        "mi2": "Area",
        "ac": "Area",
        "ha": "Area",
        "cm2": "Area",
        "mm2": "Area",
        "in2": "Area",
        "yd2": "Area",
        "m3": "Volume",
        "L": "Volume",
        "gal": "Volume",
        "ft3": "Volume",
        "s": "Time",
        "min": "Time",
        "h": "Time",
        "kg": "Mass",
        "g": "Mass",
        "lb": "Mass",
        "oz": "Mass",
        "C": "Temperature",
        "F": "Temperature",
        "K": "Temperature"
    }

    # Map column unit types to "English" as a class variable.
    UNITS_MAPPING: ClassVar[Mapping[str, List[str]]] = {
        # --- Length Units ---
        "m": ["m", "meters"],
        "km": ["km", "kilometers"],
        "ft": ["ft", "feet"],
        "mi": ["mi", "miles"],
        "cm": ["cm", "centimeters"],
        "mm": ["mm", "millimeters"],
        "in": ["in", "inches"],
        "yd": ["yd", "yards"],
        "nm": ["nm", "nautical miles"],

        # --- Area Units ---
        "m2": ["m2", "square meters", "meters squared"],
        "km2": ["km2", "square kilometers", "kilometers squared"],
        "ft2": ["ft2", "square feet", "feet squared"],
        "mi2": ["mi2", "square miles", "miles squared"],
        "ac": ["ac", "acres"],
        "ha": ["ha", "hectares"],
        "cm2": ["cm2", "square centimeters", "centimeters squared"],
        "mm2": ["mm2", "square millimeters", "millimeters squared"],
        "in2": ["in2", "square inches", "inches squared"],
        "yd2": ["yd2", "square yards", "yards squared"],

        # --- Volume Units ---
        "m3": ["m3", "cubic meters"],
        "L": ["L", "liters"],
        "gal": ["gal", "gallons"],
        "ft3": ["ft3", "cubic feet"],

        # --- Time Units ---
        "s": ["s", "seconds"],
        "min": ["min", "minutes"],
        "h": ["h", "hours"],

        # --- Mass/Weight Units ---
        "kg": ["kg", "kilograms"],
        "g": ["g", "grams"],
        "lb": ["lb", "pounds"],
        "oz": ["oz", "ounces"],

        # --- Temperature Units ---
        "C": ["C", "Celsius"],
        "F": ["F", "Fahrenheit"],
        "K": ["K", "Kelvin"]
    }

    # Map unit tuples to conversion factors as a class variable.
    UNIT_CONVERSION_MAPPING: ClassVar[Mapping[Tuple[str, str], float]] = {
        # Length conversion factors
        ("m", "m"): 1.0,
        ("m", "km"): 0.001,
        ("m", "ft"): 3.28084,
        ("m", "mi"): 0.000621371,
        ("m", "cm"): 100.0,
        ("m", "mm"): 1000.0,
        ("m", "in"): 39.3701,
        ("m", "yd"): 1.09361,
        ("m", "nm"): 0.000539957,
        ("km", "km"): 1.0,
        ("km", "m"): 1000.0,
        ("km", "ft"): 3280.84,
        ("km", "mi"): 0.621371,
        ("km", "cm"): 100000.0,
        ("km", "mm"): 1_000_000.0,
        ("km", "in"): 39_370.1,
        ("km", "yd"): 1093.61,
        ("km", "nm"): 0.539957,
        ("ft", "ft"): 1.0,
        ("ft", "km"): 0.0003048,
        ("ft", "m"): 0.3048,
        ("ft", "mi"): 0.000189394,
        ("ft", "cm"): 30.48,
        ("ft", "mm"): 304.8,
        ("ft", "in"): 12.0,
        ("ft", "yd"): 0.333333,
        ("ft", "nm"): 0.000164579,
        ("mi", "mi"): 1.0,
        ("mi", "km"): 1.60934,
        ("mi", "m"): 1609.34,
        ("mi", "ft"): 5280.0,
        ("mi", "cm"): 160934.0,
        ("mi", "mm"): 1_609_340.0,
        ("mi", "in"): 63_360.0,
        ("mi", "yd"): 1760.0,
        ("mi", "nm"): 0.868976,
        ("yd", "yd"): 1.0,
        ("yd", "km"): 0.0009144,
        ("yd", "m"): 0.9144,
        ("yd", "ft"): 3.0,
        ("yd", "mi"): 0.000568182,
        ("yd", "cm"): 91.44,
        ("yd", "mm"): 914.4,
        ("yd", "in"): 36.0,
        ("yd", "nm"): 0.000493737,
        ("nm", "nm"): 1.0,
        ("nm", "km"): 0.001852,
        ("nm", "m"): 1852.0,
        ("nm", "ft"): 6076.12,
        ("nm", "mi"): 1.15078,
        ("nm", "cm"): 185200.0,
        ("nm", "mm"): 1_852_000.0,
        ("nm", "in"): 72_913.4,
        ("nm", "yd"): 2025.37,
        ("in", "in"): 1.0,
        ("in", "km"): 0.0000254,
        ("in", "m"): 0.0254,
        ("in", "ft"): 0.0833333,
        ("in", "mi"): 0.0000157828,
        ("in", "cm"): 2.54,
        ("in", "mm"): 25.4,
        ("in", "yd"): 0.0277778,
        ("in", "nm"): 0.0000137139,
        ("cm", "cm"): 1.0,
        ("cm", "km"): 0.00001,
        ("cm", "m"): 0.01,
        ("cm", "ft"): 0.0328084,
        ("cm", "mi"): 0.0000062137,
        ("cm", "in"): 0.393701,
        ("cm", "yd"): 0.0109361,
        ("cm", "nm"): 0.00000539957,
        ("mm", "mm"): 1.0,
        ("mm", "km"): 0.000001,
        ("mm", "m"): 0.001,
        ("mm", "ft"): 0.00328084,
        ("mm", "mi"): 0.000000621371,
        ("mm", "in"): 0.0393701,
        ("mm", "cm"): 0.1,
        ("mm", "yd"): 0.00109361,
        ("mm", "nm"): 0.000000539957,

        # --- Area conversion factors ---
        ("m2", "m2"): 1.0,
        ("m2", "km2"): 0.000001,
        ("m2", "ft2"): 10.7639,
        ("m2", "mi2"): 3.86102e-7,
        ("m2", "ac"): 0.000247105,
        ("m2", "ha"): 0.0001,
        ("m2", "cm2"): 10000.0,
        ("m2", "mm2"): 1_000_000.0,
        ("m2", "in2"): 1550.0,
        ("m2", "yd2"): 1.19599,
        ("km2", "km2"): 1.0,
        ("km2", "m2"): 1_000_000.0,
        ("km2", "ft2"): 10_763_910.4,
        ("km2", "mi2"): 0.386102,
        ("km2", "ac"): 247.105,
        ("km2", "ha"): 100.0,
        ("km2", "cm2"): 1e+10,
        ("km2", "mm2"): 1e+12,
        ("km2", "in2"): 1.55e+9,
        ("km2", "yd2"): 1.196e+6,
        ("ft2", "ft2"): 1.0,
        ("ft2", "m2"): 0.092903,
        ("ft2", "km2"): 0.000000092903,
        ("ft2", "mi2"): 3.58701e-8,
        ("ft2", "ac"): 0.0000229568,
        ("ft2", "ha"): 0.0000092903,
        ("ft2", "cm2"): 929.03,
        ("ft2", "mm2"): 92903.0,
        ("ft2", "in2"): 144.0,
        ("ft2", "yd2"): 0.111111,
        ("mi2", "mi2"): 1.0,
        ("mi2", "m2"): 2_589_988.11,
        ("mi2", "km2"): 2.58999,
        ("mi2", "ft2"): 27_878_400.0,
        ("mi2", "ac"): 640.0,
        ("mi2", "ha"): 258.999,
        ("mi2", "cm2"): 2.58999e+10,
        ("mi2", "mm2"): 2.58999e+12,
        ("mi2", "in2"): 4.01449e+9,
        ("mi2", "yd2"): 3_097_600.0,
        ("ac", "ac"): 1.0,
        ("ac", "m2"): 4046.86,
        ("ac", "km2"): 0.00404686,
        ("ac", "ft2"): 43_560.0,
        ("ac", "mi2"): 0.0015625,
        ("ac", "ha"): 0.404686,
        ("ac", "cm2"): 4.04686e+8,
        ("ac", "mm2"): 4.04686e+10,
        ("ac", "in2"): 6.273e+6,
        ("ac", "yd2"): 4.840e+6,
        ("ha", "ha"): 1.0,
        ("ha", "m2"): 10_000.0,
        ("ha", "km2"): 0.01,
        ("ha", "ft2"): 107_639.0,
        ("ha", "mi2"): 0.00386102,
        ("ha", "ac"): 2.47105,
        ("ha", "cm2"): 1e+8,
        ("ha", "mm2"): 1e+10,
        ("ha", "in2"): 1.55e+7,
        ("ha", "yd2"): 1.196e+6,
        ("cm2", "cm2"): 1.0,
        ("cm2", "m2"): 0.0001,
        ("cm2", "km2"): 1e-10,
        ("cm2", "ft2"): 0.00107639,
        ("cm2", "mi2"): 3.86102e-11,
        ("cm2", "ac"): 2.47105e-8,
        ("cm2", "ha"): 1e-8,
        ("cm2", "mm2"): 100.0,
        ("cm2", "in2"): 0.155,
        ("cm2", "yd2"): 0.000119599,
        ("mm2", "mm2"): 1.0,
        ("mm2", "m2"): 0.000001,
        ("mm2", "km2"): 1e-12,
        ("mm2", "ft2"): 0.0000107639,
        ("mm2", "mi2"): 3.86102e-13,
        ("mm2", "ac"): 2.47105e-10,
        ("mm2", "ha"): 1e-10,
        ("mm2", "cm2"): 0.01,
        ("mm2", "in2"): 0.00155,
        ("mm2", "yd2"): 0.000001196,
        ("in2", "in2"): 1.0,
        ("in2", "m2"): 0.00064516,
        ("in2", "km2"): 6.4516e-10,
        ("in2", "ft2"): 0.00694444,
        ("in2", "mi2"): 2.49098e-10,
        ("in2", "ac"): 1.59423e-7,
        ("in2", "ha"): 6.4516e-8,
        ("in2", "cm2"): 6.4516,
        ("in2", "mm2"): 645.16,
        ("in2", "yd2"): 0.000771605,
        ("yd2", "yd2"): 1.0,
        ("yd2", "m2"): 0.836127,
        ("yd2", "km2"): 0.000000836127,
        ("yd2", "ft2"): 9.0,
        ("yd2", "mi2"): 3.22831e-7,
        ("yd2", "ac"): 0.000206612,
        ("yd2", "ha"): 0.0000836127,
        ("yd2", "cm2"): 8361.27,
        ("yd2", "mm2"): 8_361_270.0,
        ("yd2", "in2"): 1296.0,
    }

    # Map unit conversion factors as a class variable.
    UNIT_CONVERSION_MAPPING_2: ClassVar[Mapping[str, Mapping[str, float]]] = {
        # Length conversion factors to meters
        "m": {
            "m": 1.0,
            "km": 0.001,
            "ft": 3.28084,
            "mi": 0.000621371,
            "cm": 100.0,
            "mm": 1000.0,
            "in": 39.3701,
            "yd": 1.09361,
            "nm": 0.000539957,
        },
        # Area conversion factors to square meters
        "m2": {
            "m2": 1.0,
            "km2": 0.000001,
            "ft2": 10.7639,
            "mi2": 3.86102e-7,
            "ac": 0.000247105,
            "ha": 0.0001,
            "cm2": 10000.0,
            "mm2": 1_000_000.0,
            "in2": 1550.0,
            "yd2": 1.19599,
        },
    }


class Column(BaseModel):
    """
    A class representing a column in a geospatial layer.

    Attributes
    ----------
    name : str
        The name of the column.
    alias : str
        The alias of the column.
    dtype : str
        The data type of the column.
    utype: str
        Optional unit type of the column.
        "m", "km", "ft", "mi", "yd" - Lengths
        "m2", "km2", "ft2", "mi2", "yd2", "ac", "ha" - Areas
    hints: List[str]
        A list of hints for the column.
    values : List[str]
        The list of values in the column.
    minmax : List[int | float]
        The list of domain ranges for the column, if applicable.
    keyval : Dict[str, str]
        The domains of the column as key value pairs, if applicable.
    """

    name: str
    alias: str
    dtype: str  # Data type
    utype: str | None = None  # Optional unit type.
    minmax: List[int | float] = Field(default_factory=list)
    keyval: Dict[str, str] = Field(default_factory=dict)
    hints: List[str] = Field(default_factory=list)
    values: List[str] = Field(default_factory=list)

    class Config:
        slots = True
        # frozen = True

    @property
    def is_int(
            self,
    ) -> bool:
        """Return True if dtype is an integer, False otherwise."""
        return "Integer" in self.dtype

    @property
    def has_domain(
            self,
    ) -> bool:
        """Return True if the column has a domain, False otherwise."""
        return bool(self.minmax or self.keyval)

    @property
    def has_values(
            self,
    ) -> bool:
        """Return True if the column has values, False otherwise."""
        return bool(self.values)

    @property
    def has_hints(
            self,
    ) -> bool:
        """Return True if the column has hints, False otherwise.
        """
        return bool(self.hints)

    @property
    def attributes(
            self,
    ) -> str:
        """Return the attributes of the column as a string."""
        return f"{self.name} ({self.dtype}): {self.alias}"

    @property
    def keyval_list(
            self,
    ) -> List[Dict[str, str]]:
        """ return the keyval dict as a list of dicts where 'k' is the key and 'v' is the value.
        :return:
        """
        return [{"k": k, "v": v} for k, v in self.keyval.items()]

    @property
    def stype(
            self,
    ) -> str:
        """Return the SQL data type of the column."""
        return ColumnType.TYPE_MAPPING.get(self.dtype, "VARCHAR")

    def __eq__(
            self,
            other,
    ) -> bool:
        """Check if this column is equal to another column based on the name.

        :param other: The other object to compare with.
        :return: True if both are Column instances with the same name, False otherwise.
        """
        return isinstance(other, Column) and self.name == other.name

    def __ne__(
            self,
            other,
    ) -> bool:
        """Check if this column is not equal to another column based on the name.

        :param other: The other object to compare with.
        :return: True if not equal, False if equal.
        """
        return not self.__eq__(other)

    def __add__(
            self,
            that: "Column",
    ) -> "Column":
        """Add two Column instances together.
        Here, we combine the hints and values of both columns.

        :param that: The other Column instance to add.
        :return: A new Column instance with combined attributes.
        """
        return Column(
            name=self.name,
            alias=self.alias,  # TODO: Or that.alias? for update!
            dtype=self.dtype,
            utype=self.utype,
            hints=list(set(self.hints + that.hints)),
            values=list(set(self.values + that.values)),
            keyval=self.keyval | that.keyval,
            # Merge the ranges and make sure it is sorted and unique.
            minmax=list(sorted(set(self.minmax + that.minmax))),
        )

    def to_ddl(
            self,
    ) -> str:
        """ Convert a Column instance to a SQL column definition.
        """

        # Default to VARCHAR if type not in mapping
        ddl_type = ColumnType.TYPE_MAPPING.get(self.dtype, "VARCHAR")
        # if self.alias == self.name.lower().replace("_", " "):
        #    return f' {self.name} {ddl_type}'
        # return f' -- {self.alias}\n {self.name} {ddl_type}'
        return f' {self.name} {ddl_type}'

    def create_text_eq(
            self,
    ) -> Tuple[str, str]:
        """Create a text equality condition.

        Generates a human-readable text description and corresponding SQL condition
        for text equality comparisons. Handles both domain values and free text.

        :return: A tuple containing (human_readable_text, sql_condition)
        :rtype: Tuple[str, str]
        """
        line = [self.alias]
        data = random.choice(self.values)
        text = self.keyval.get(data, data)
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
        line = " ".join(line)
        if self.has_domain:
            data = data.replace("'", "\\'")
            return line, f"{self.name} = '{data}'"
        else:
            text = text.replace("'", "\\'")
            return line, f"{self.name} = '{text}'"

    def create_text_ne(
            self,
    ) -> Tuple[str, str]:
        """Create a text not-equal condition.

        Generates a human-readable text description and corresponding SQL condition
        for text inequality comparisons. Handles both domain values and free text.

        :return: A tuple containing (human_readable_text, sql_condition)
        :rtype: Tuple[str, str]
        """
        line = [self.alias]
        data = random.choice(self.values)
        text = self.keyval.get(data, data)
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
        line = " ".join(line)
        if self.has_domain:
            data = data.replace("'", "\\'")
            return line, f"{self.name} <> '{data}'"
        else:
            text = text.replace("'", "\\'")
            return line, f"{self.name} <> '{text}'"

    def create_text_like(
            self,
    ) -> Tuple[str, str]:
        """Create a text LIKE pattern condition.

        Generates a human-readable text description and corresponding SQL condition
        for text pattern matching using LIKE. Handles both domain values and free text.

        :return: A tuple containing (human_readable_text, sql_condition)
        :rtype: Tuple[str, str]
        """
        line = [self.alias]
        data = random.choice(self.values)
        text = self.keyval.get(data, data)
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
        line = " ".join(line)
        if self.has_domain:
            data = data.replace("'", "\\'")
            return line, f"{self.name} = '{data}'"
        else:
            text = text.replace("'", "\\'")
            return line, f"{self.name} LIKE '%{text}%'"

    def create_text_not_like(
            self,
    ) -> Tuple[str, str]:
        """Create a text NOT LIKE pattern condition.

        Generates a human-readable text description and corresponding SQL condition
        for text pattern exclusion using NOT LIKE. Handles both domain values and free text.

        :return: A tuple containing (human_readable_text, sql_condition)
        :rtype: Tuple[str, str]
        """
        line = [self.alias]
        data = random.choice(self.values)
        text = self.keyval.get(data, data)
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
        line = " ".join(line)
        if self.has_domain:
            data = data.replace("'", "\\'")
            return line, f"{self.name} <> '{data}'"
        else:
            text = text.replace("'", "\\'")
            return line, f"{self.name} NOT LIKE '%{text}%'"

    def create_text_starts(
            self,
    ) -> Tuple[str, str]:
        """Create a text 'starts with' condition.

        Generates a human-readable text description and corresponding SQL condition
        for text prefix matching. Handles both domain values and free text.

        :return: A tuple containing (human_readable_text, sql_condition)
        :rtype: Tuple[str, str]
        """
        line = [self.alias]
        data = random.choice(self.values)
        text = self.keyval.get(data, data)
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
        line = " ".join(line)
        if self.has_domain:
            data = data.replace("'", "\\'")
            return line, f"{self.name} = '{data}'"
        else:
            text = text.replace("'", "\\'")
            return line, f"{self.name} LIKE '{text}%'"

    def create_text_ends(
            self,
    ) -> Tuple[str, str]:
        """Create a text 'ends with' condition.

        Generates a human-readable text description and corresponding SQL condition
        for text suffix matching. Handles both domain values and free text.

        :return: A tuple containing (human_readable_text, sql_condition)
        :rtype: Tuple[str, str]
        """
        line = [self.alias]
        data = random.choice(self.values)
        text = self.keyval.get(data, data)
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
        line = " ".join(line)
        if self.has_domain:
            data = data.replace("'", "\\'")
            return line, f"{self.name} = '{data}'"
        else:
            text = text.replace("'", "\\'")
            return line, f"{self.name} LIKE '%{text}'"

    def create_text_blank(
            self,
    ) -> Tuple[str, str]:
        """Create a text 'is blank' condition.

        Generates a human-readable text description and corresponding SQL condition
        for empty string matching.

        :return: A tuple containing (human_readable_text, sql_condition)
        :rtype: Tuple[str, str]
        """
        line = [self.alias, random.choice(
            [
                "is blank",
                "is unspecified or empty",
                "is unspecified",
                "is empty",
            ],
        )]
        line = " ".join(line)
        return line, f"{self.name} = ''"

    def create_text_not_blank(
            self,
    ) -> Tuple[str, str]:
        """Create a text 'is not blank' condition.

        Generates a human-readable text description and corresponding SQL condition
        for non-empty string matching.

        :return: A tuple containing (human_readable_text, sql_condition)
        :rtype: Tuple[str, str]
        """
        line = [self.alias, random.choice(
            [
                "is not blank",
                "is specified (not blank)",
            ],
        )]
        line = " ".join(line)
        return line, f"{self.name} <> ''"

    def create_text(
            self,
    ) -> Tuple[str, str]:
        """Create a random text condition.

        Randomly selects and executes one of the text condition methods.
        For domain columns, only equality and inequality are used.
        For non-domain columns, all text operations are available.

        :return: A tuple containing (human_readable_text, sql_condition)
        :rtype: Tuple[str, str]
        """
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
        oper = random.choice(arr2 if self.has_domain else arr1)
        return oper()

    def create_nume_eq(
            self,
    ) -> Tuple[str, str]:
        """Create a numeric equality condition.

        Generates a human-readable text description and corresponding SQL condition
        for numeric equality comparisons.

        :return: A tuple containing (human_readable_text, sql_condition)
        :rtype: Tuple[str, str]
        """
        line = [self.alias]
        data = random.choice(self.values)
        text = self.keyval.get(data, data)
        line.append(random.choice(["is", "="]))
        if self.utype:
            unit = random.choice(ColumnType.UNIT_TYPE_MAPPING.get(
                ColumnType.UNIT_TO_TYPE_MAPPING.get(self.utype, ""), []
            ))
            factor = ColumnType.UNIT_CONVERSION_MAPPING.get((self.utype, unit), 1.0)
            data = float(data) * factor
            text = f"{data} {random.choice(ColumnType.UNITS_MAPPING.get(unit, []))}".strip()
            data = f"cast({data} * {1 / factor} as {self.stype})"
        elif self.is_int:
            data = f"cast({data} as {self.stype})"
        line.append(text)
        line = " ".join(line)

        return line, f"{self.name} = {data}"

    def create_nume_ne(
            self,
    ) -> Tuple[str, str]:
        """Create a numeric not-equal condition.

        Generates a human-readable text description and corresponding SQL condition
        for numeric inequality comparisons.

        :return: A tuple containing (human_readable_text, sql_condition)
        :rtype: Tuple[str, str]
        """
        line = [self.alias]
        data = random.choice(self.values)
        text = self.keyval.get(data, data)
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
        if self.utype:
            unit = random.choice(ColumnType.UNIT_TYPE_MAPPING.get(
                ColumnType.UNIT_TO_TYPE_MAPPING.get(self.utype, ""), []
            ))
            factor = ColumnType.UNIT_CONVERSION_MAPPING.get((self.utype, unit), 1.0)
            data = float(data) * factor
            text = f"{data} {random.choice(ColumnType.UNITS_MAPPING.get(unit, []))}".strip()
            data = f"cast({data} * {1 / factor} as {self.stype})"
        elif self.is_int:
            data = f"cast({data} as {self.stype})"
        line.append(text)
        line = " ".join(line)

        return line, f"{self.name} <> {data}"

    def create_nume_lt(
            self,
    ) -> Tuple[str, str]:
        """Create a numeric less-than condition.

        Generates a human-readable text description and corresponding SQL condition
        for numeric less-than comparisons.

        :return: A tuple containing (human_readable_text, sql_condition)
        :rtype: Tuple[str, str]
        """
        line = [self.alias]
        data = random.choice(self.values)
        text = self.keyval.get(data, data)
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
        if self.utype:
            unit = random.choice(ColumnType.UNIT_TYPE_MAPPING.get(
                ColumnType.UNIT_TO_TYPE_MAPPING.get(self.utype, ""), []
            ))
            factor = ColumnType.UNIT_CONVERSION_MAPPING.get((self.utype, unit), 1.0)
            data = float(data) * factor
            text = f"{data} {random.choice(ColumnType.UNITS_MAPPING.get(unit, []))}".strip()
            data = f"cast({data} * {1 / factor} as {self.stype})"
        elif self.is_int:
            data = f"cast({data} as {self.stype})"
        line.append(text)
        line = " ".join(line)

        return line, f"{self.name} < {data}"

    def create_nume_gt(
            self,
    ) -> Tuple[str, str]:
        """Create a numeric greater-than condition.

        Generates a human-readable text description and corresponding SQL condition
        for numeric greater-than comparisons.

        :return: A tuple containing (human_readable_text, sql_condition)
        :rtype: Tuple[str, str]
        """
        line = [self.alias]
        data = random.choice(self.values)
        text = self.keyval.get(data, data)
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
        if self.utype:
            unit = random.choice(ColumnType.UNIT_TYPE_MAPPING.get(
                ColumnType.UNIT_TO_TYPE_MAPPING.get(self.utype, ""), []
            ))
            factor = ColumnType.UNIT_CONVERSION_MAPPING.get((self.utype, unit), 1.0)
            data = float(data) * factor
            text = f"{data} {random.choice(ColumnType.UNITS_MAPPING.get(unit, []))}".strip()
            data = f"cast({data} * {1 / factor} as {self.stype})"
        elif self.is_int:
            data = f"cast({data} as {self.stype})"
        line.append(text)
        line = " ".join(line)

        return line, f"{self.name} > {data}"

    def create_nume_bt(
            self,
    ) -> Tuple[str, str]:
        """Create a numeric BETWEEN condition.

        Generates a human-readable text description and corresponding SQL condition
        for numeric range comparisons using BETWEEN. Ensures the range values
        are in correct order.

        :return: A tuple containing (human_readable_text, sql_condition)
        :rtype: Tuple[str, str]
        """
        line = [self.alias]
        data1 = random.choice(self.values)
        data2 = random.choice(self.values)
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
        line = " ".join(line)

        if self.is_int:
            data1 = f"cast({data1} as {self.stype})"
            data2 = f"cast({data2} as {self.stype})"

        return line, f"{self.name} BETWEEN {data1} AND {data2}"

    def create_nume(
            self,
    ) -> Tuple[str, str]:
        """Create a random numeric condition.

        Randomly selects and executes one of the numeric condition methods.
        For domain columns, only equality and inequality are used.
        For non-domain columns, all numeric operations are available.

        :return: A tuple containing (human_readable_text, sql_condition)
        :rtype: Tuple[str, str]
        """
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
        oper = random.choice(arr2 if self.has_domain else arr1)
        return oper()

    def create_date_text(
            self,
    ) -> Tuple[str, str]:
        """Create formatted date text and SQL value.

        Helper method that formats a random date value using various date patterns
        for human-readable display while maintaining SQL-compatible format.

        :return: A tuple containing (sql_date_value, formatted_display_text)
        :rtype: Tuple[str, str]
        """
        patterns = [
            "%Y",
            "%b %Y",
            "%b %y",
            "%B %Y",
            "%B %y",
        ]
        value = random.choice(self.values)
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

    def create_date_eq(
            self,
    ) -> Tuple[str, str]:
        """Create a date equality condition.

        Generates a human-readable text description and corresponding SQL condition
        for date equality comparisons using timestamp format.

        :return: A tuple containing (human_readable_text, sql_condition)
        :rtype: Tuple[str, str]
        """
        line = [self.alias]
        data, text = self.create_date_text()
        line.append(random.choice(["=", "is", "on", "is on"]))
        line.append(text)
        line = " ".join(line)
        return line, f"{self.name} = timestamp '{data}'"

    def create_date_ne(
            self,
    ) -> Tuple[str, str]:
        """Create a date not-equal condition.

        Generates a human-readable text description and corresponding SQL condition
        for date inequality comparisons using timestamp format.

        :return: A tuple containing (human_readable_text, sql_condition)
        :rtype: Tuple[str, str]
        """
        line = [self.alias]
        data, text = self.create_date_text()
        line.append(random.choice(["!=", "<>", "is not", "is not on"]))
        line.append(text)
        line = " ".join(line)
        return line, f"{self.name} <> timestamp '{data}'"

    def create_date_lt(
            self,
    ) -> Tuple[str, str]:
        """Create a date less-than (before) condition.

        Generates a human-readable text description and corresponding SQL condition
        for date comparisons where the column value is before the specified date.

        :return: A tuple containing (human_readable_text, sql_condition)
        :rtype: Tuple[str, str]
        """
        line = [self.alias]
        data, text = self.create_date_text()
        line.append(random.choice(["<", "is before", "is not on or after"]))
        line.append(text)
        line = " ".join(line)
        return line, f"{self.name} < timestamp '{data}'"

    def create_date_gt(
            self,
    ) -> Tuple[str, str]:
        """Create a date greater-than (after) condition.

        Generates a human-readable text description and corresponding SQL condition
        for date comparisons where the column value is after the specified date.

        :return: A tuple containing (human_readable_text, sql_condition)
        :rtype: Tuple[str, str]
        """
        line = [self.alias]
        data, text = self.create_date_text()
        line.append(random.choice([">", "is after", "is not on or before"]))
        line.append(text)
        line = " ".join(line)
        return line, f"{self.name} > timestamp '{data}'"

    def create_date_bt(
            self,
    ) -> Tuple[str, str]:
        """Create a date BETWEEN condition.

        Generates a human-readable text description and corresponding SQL condition
        for date range comparisons using BETWEEN with timestamp format.

        :return: A tuple containing (human_readable_text, sql_condition)
        :rtype: Tuple[str, str]
        """
        line = [self.alias]
        data1, text1 = self.create_date_text()
        data2, text2 = self.create_date_text()
        line.append("between")
        line.append(text1)
        line.append("and")
        line.append(text2)
        line = " ".join(line)
        return line, f"{self.name} BETWEEN timestamp '{data1}' AND timestamp '{data2}'"

    def create_date(
            self,
    ) -> Tuple[str, str]:
        """Create a random date condition.

        Randomly selects and executes one of the date condition methods.
        All date operations (equality, inequality, comparison, range) are available.

        :return: A tuple containing (human_readable_text, sql_condition)
        :rtype: Tuple[str, str]
        """
        oper = random.choice(
            [
                self.create_date_eq,
                self.create_date_ne,
                self.create_date_lt,
                self.create_date_gt,
                self.create_date_bt,
            ],
        )
        return oper()

    def create_time_text(
            self,
    ) -> Tuple[str, str]:
        """Create formatted time text and SQL value.

        Helper method that formats a random time value using various time patterns
        for human-readable display while maintaining SQL-compatible format.

        :return: A tuple containing (sql_time_value, formatted_display_text)
        :rtype: Tuple[str, str]
        """
        patterns = [
            "%H:%M",
            "%I:%M %p",
            "%I:%M",
            "%H:%M:%S",
        ]
        value = random.choice(self.values)
        if ":" in value:
            ptime = datetime.strptime(value, "%H:%M:%S")
        else:
            ptime = datetime.fromtimestamp(int(value))
        choice = random.choice(patterns)
        ftime = datetime.strftime(ptime, choice)
        ptime = datetime.strptime(ftime, choice)
        value = datetime.strftime(ptime, "%H:%M:%S")
        return value, ftime

    def create_time_eq(
            self,
    ) -> Tuple[str, str]:
        """Create a time equality condition.

        Generates a human-readable text description and corresponding SQL condition
        for time equality comparisons using time format.

        :return: A tuple containing (human_readable_text, sql_condition)
        :rtype: Tuple[str, str]
        """
        line = [self.alias]
        data, text = self.create_time_text()
        line.append(random.choice(["=", "is", "on", "is on"]))
        line.append(text)
        line = " ".join(line)
        return line, f"{self.name} = time '{data}'"

    def create_time_ne(
            self,
    ) -> Tuple[str, str]:
        """Create a time not-equal condition.

        Generates a human-readable text description and corresponding SQL condition
        for time inequality comparisons using time format.

        :return: A tuple containing (human_readable_text, sql_condition)
        :rtype: Tuple[str, str]
        """
        line = [self.alias]
        data, text = self.create_time_text()
        line.append(random.choice(["!=", "<>", "is not", "is not on"]))
        line.append(text)
        line = " ".join(line)
        return line, f"{self.name} <> time '{data}'"

    def create_time_lt(
            self,
    ) -> Tuple[str, str]:
        """Create a time less-than (before) condition.

        Generates a human-readable text description and corresponding SQL condition
        for time comparisons where the column value is before the specified time.

        :return: A tuple containing (human_readable_text, sql_condition)
        :rtype: Tuple[str, str]
        """
        line = [self.alias]
        data, text = self.create_time_text()
        line.append(random.choice(["<", "is before", "is not on or after"]))
        line.append(text)
        line = " ".join(line)
        return line, f"{self.name} < time '{data}'"

    def create_time_gt(
            self,
    ) -> Tuple[str, str]:
        """Create a time greater-than (after) condition.

        Generates a human-readable text description and corresponding SQL condition
        for time comparisons where the column value is after the specified time.

        :return: A tuple containing (human_readable_text, sql_condition)
        :rtype: Tuple[str, str]
        """
        line = [self.alias]
        data, text = self.create_time_text()
        line.append(random.choice([">", "is after", "is not on or before"]))
        line.append(text)
        line = " ".join(line)
        return line, f"{self.name} > time '{data}'"

    def create_time_bt(
            self,
    ) -> Tuple[str, str]:
        """Create a time BETWEEN condition.

        Generates a human-readable text description and corresponding SQL condition
        for time range comparisons using BETWEEN with time format.

        :return: A tuple containing (human_readable_text, sql_condition)
        :rtype: Tuple[str, str]
        """
        line = [self.alias]
        data1, text1 = self.create_time_text()
        data2, text2 = self.create_time_text()
        line.append("between")
        line.append(text1)
        line.append("and")
        line.append(text2)
        line = " ".join(line)
        return line, f"{self.name} BETWEEN time '{data1}' AND time '{data2}'"

    def create_time_only(
            self,
    ) -> Tuple[str, str]:
        """Create a random time condition.

        Randomly selects and executes one of the time condition methods.
        All time operations (equality, inequality, comparison, range) are available.

        :return: A tuple containing (human_readable_text, sql_condition)
        :rtype: Tuple[str, str]
        """
        oper = random.choice(
            [
                self.create_time_eq,
                self.create_time_ne,
                self.create_time_lt,
                self.create_time_gt,
                self.create_time_bt,
            ],
        )
        return oper()

    def create_line(
            self,
    ) -> Tuple[str, str]:
        """Create a condition based on the column's data type.

        Dispatches to the appropriate condition creation method based on the
        column's dtype. String columns use text methods, Date columns use date
        methods, TimeOnly columns use time methods, and all others use numeric methods.

        :return: A tuple containing (human_readable_text, sql_condition)
        :rtype: Tuple[str, str]
        """
        # field.name='OBJECTID' field.type='OID' field.aliasName='OBJECTID'
        # field.name='Shape' field.type='Geometry' field.aliasName='SHAPE'
        # field.name='AShort' field.type='SmallInteger' field.aliasName='AShort'
        # field.name='ALong' field.type='Integer' field.aliasName='ALong'
        # field.name='ABigInteger' field.type='BigInteger' field.aliasName='ABigInteger'
        # field.name='AFloat' field.type='Single' field.aliasName='AFloat'
        # field.name='ADouble' field.type='Double' field.aliasName='ADouble'
        # field.name='AText' field.type='String' field.aliasName='AText'
        # field.name='ADate' field.type='Date' field.aliasName='ADate'
        # field.name='ADateOnly' field.type='DateOnly' field.aliasName='ADateOnly'
        # field.name='ATimeOnly' field.type='TimeOnly' field.aliasName='ATimeOnly'
        # field.name='ATimestampOffset' field.type='TimestampOffset' field.aliasName='ATimestampOffset'
        # field.name='ADateHP' field.type='Date' field.aliasName='ADateHP'
        if self.dtype == "String":
            return self.create_text()
        elif self.dtype == "Date" or self.dtype == "DateOnly" or self.dtype == "TimestampOffset":
            return self.create_date()
        elif self.dtype == "TimeOnly":
            return self.create_time_only()
        else:
            return self.create_nume()

    def create_select(
            self,
    ) -> str:
        """Convert the column to a SELECT column of the form 'name' as 'alias'.
        """
        alias = self.alias.replace("'", "''").title()
        if bool(self.keyval):
            arr = ["CASE"]
            for k, v in self.keyval.items():
                k = k.replace("'", "''")
                v = v.replace("'", "''")
                arr.append(f"WHEN {self.name} = '{k}' THEN '{v}'")
            arr.append("ELSE")
            arr.append(self.name)
            arr.append("END")
            arr.append("AS")
            arr.append(f"'{alias}'")
            return " ".join(arr)
        return f"{self.name} AS '{alias}'"
