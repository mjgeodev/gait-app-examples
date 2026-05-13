import contextlib
import os
import json
import random
from functools import lru_cache
from typing import List, Self

import sqlglot
from pydantic import BaseModel, Field
from sqlglot.optimizer import optimize
from sqlglot.optimizer.normalize import normalize

from ..utils import get_filesystem


def _identical(
        where1: str,
        where2: str,
) -> bool:
    """Check if two SQL WHERE clauses are logically identical using sqlglot.

    :param where1: First WHERE clause.
    :param where2: Second WHERE clause.
    :return: True if the clauses are logically identical.
    """
    if where1 == where2:
        return True
    with contextlib.suppress(Exception):
        where1 = where1.replace("timestamp ", "") if where1 else ""
        where2 = where2.replace("timestamp ", "") if where2 else ""
        exp1 = sqlglot.parse_one(where1)
        exp2 = sqlglot.parse_one(where2)
        opt1 = optimize(exp1)
        opt2 = optimize(exp2)
        norm1 = normalize(opt1, dnf=False)
        norm2 = normalize(opt2, dnf=False)
        return norm1.sql() == norm2.sql()
    return False


class FELBase(BaseModel):
    """Find Existing Location (FEL) Base class."""
    pass


class FEL0(FELBase):
    """A class representing the base route for Find Existing Location (FEL)."""

    layer1: str = Field(
        ...,
        description="The first entity or layer.",
    )
    layer2: str = Field(
        ...,
        description="The second entity or layer to relate to. Can be empty.",
    )

    class Config:
        slots = True
        # frozen = True

    def to_fel0(
            self,
    ):
        """Return self.
        """
        return self

    @property
    def route(
            self,
    ) -> int:
        """Return 1 if layer2 is empty, otherwise return 2.
        """
        return 2 if self.layer2 else 1


class FEL1(FELBase):
    """A class representing Find Existing Location (FEL) with a single layer and optional attribute filtering."""

    layer: str = Field(
        ...,
        description="The entity or layer.",
    )
    where: str = Field(
        ...,
        description="An optional SQL like expression to perform attribute filtering.",
    )

    class Config:
        slots = True
        # frozen = True

    def to_fel0(
            self,
    ) -> FEL0:
        """Method to convert FEL1 to FEL0."""
        return FEL0(layer1=self.layer, layer2="")

    def to_fel2(
            self,
    ) -> "FEL2":
        """Method to convert FEL1 to FEL2."""
        return FEL2(
            layer1=self.layer,
            where1=self.where,
            layer2="",
            where2="",
            relation="",
            distance=0.0,
            unit="",
        )

    def same(
            self,
            other: object,
    ) -> bool:
        """Check if this FEL1 is logically the same as another.

        :param other: The FEL1 object to compare with.
        :return: True if layer and where values are logically the same.
        """
        if not isinstance(other, FEL1):
            return False
        if self.layer.lower() != other.layer.lower():
            return False
        return _identical(self.where, other.where)

    def layers(
            self,
    ) -> List[str]:
        """Method to return the layer in a list."""
        return [self.layer]


class FEL2(FELBase):
    """A class representing Find Existing Location (FEL) with two layers, optional attribute filtering, and spatial relationship."""

    layer1: str = Field(
        ...,
        description="The first entity or layer.",
    )
    where1: str = Field(
        ...,
        description="An optional SQL like expression to perform attribute filtering on the first entity.",
    )
    layer2: str = Field(
        ...,
        description="The second entity or layer to relate to.",
    )
    where2: str = Field(
        ...,
        description="An optional SQL like expression to perform attribute filtering on the second entity.",
    )
    relation: str = Field(
        ...,
        description="The spatial relation between the entities. Like 'intersects', 'contains', 'within', 'withinDistance'.",
    )
    distance: float = Field(
        ...,
        description="Optional spatial distance value.",
    )
    unit: str = Field(
        ...,
        description="Optional spatial distance unit like 'meters', 'feet'.",
    )

    class Config:
        slots = True
        # frozen = True

    def to_fel0(
            self,
    ) -> FEL0:
        """Method to convert FEL2 to FEL0."""
        return FEL0(layer1=self.layer1, layer2=self.layer2)

    def to_fel2(
            self,
    ) -> "FEL2":
        """Method to convert FEL2 to FEL2."""
        return self

    def same(
            self,
            other: object,
    ) -> bool:
        """Check if this FEL2 is logically the same as another.

        :param other: The FEL2 object to compare with.
        :return: True if layers, where clauses, and relation are logically the same.
        """
        if not isinstance(other, FEL2):
            return False
        if self.layer1.lower() != other.layer1.lower():
            return False
        if self.layer2.lower() != other.layer2.lower():
            return False
        if self.relation.lower() != other.relation.lower():
            return False
        if not _identical(self.where1, other.where1):
            return False
        if not _identical(self.where2, other.where2):
            return False
        if abs(self.distance - other.distance) > 0.001:
            return False
        if self.unit.lower() != other.unit.lower():
            return False
        return True

    def layers(
            self,
    ) -> List[str]:
        """Method to return the layers in a list."""
        return [self.layer1, self.layer2]


class TextMeta(FELBase):
    """Class representing a line description and its corresponding FELBase instance.
    """
    text: str = Field(
        ...,
        description="The 'english' description of the FEL.",
    )
    meta: FEL0 | FEL1 | FEL2 = Field(
        ...,
        description="An instance of FELBase representing the FEL.",
    )

    class Config:
        slots = True
        # frozen = True

    def to_fel0(
            self,
    ) -> "TextMeta":
        """Convert the FEL1 or FEL2 instance to a FEL0 instance."""
        return TextMeta(text=self.text, meta=self.meta.to_fel0())

    def distance(
            self,
            rhs: "TextMeta",
    ) -> "TextMeta":
        pref = random.choice(
            [
                "that are within a distance of",
                "that are within",
                "that are in the range of",
            ],
        )
        dist = int(random.uniform(0, 100) * 10.0) / 10.0
        unit = random.choice(["meters", "kilometers", "feet", "miles"])
        text = " ".join([self.text, pref, str(dist), unit, "of", rhs.text])
        return TextMeta(
            text=text,
            meta=FEL2(
                layer1=self.meta.layer,
                where1=self.meta.where,
                layer2=rhs.meta.layer,
                where2=rhs.meta.where,
                relation="withinDistance",
                distance=dist,
                unit=unit,
            ))

    def contain(
            self,
            rhs: "TextMeta",
    ) -> "TextMeta":
        text = " ".join([
            self.text,
            random.choice(["containing", "that contain"]),
            rhs.text])
        fel2 = FEL2(
            layer1=self.meta.layer,
            where1=self.meta.where,
            layer2=rhs.meta.layer,
            where2=rhs.meta.where,
            relation="contains",
            distance=0.0,
            unit="",
        )
        return TextMeta(text=text, meta=fel2)

    def intersect(
            self,
            rhs: "TextMeta",
    ) -> "TextMeta":
        text = " ".join([
            self.text,
            random.choice(["intersecting", "that intersect"]),
            rhs.text])
        fel2 = FEL2(
            layer1=self.meta.layer,
            where1=self.meta.where,
            layer2=rhs.meta.layer,
            where2=rhs.meta.where,
            relation="intersect",
            distance=0.0,
            unit="",
        )
        return TextMeta(text=text, meta=fel2)

    def within(
            self,
            rhs: "TextMeta",
    ) -> "TextMeta":
        text = " ".join(
            [
                self.text,
                random.choice(
                    [
                        "that are within",
                        "that are inside",
                        "that are in",
                    ],
                ),
                rhs.text,
            ],
        )
        fel2 = FEL2(
            layer1=self.meta.layer,
            where1=self.meta.where,
            layer2=rhs.meta.layer,
            where2=rhs.meta.where,
            relation="within",
            distance=0.0,
            unit="",
        )
        return TextMeta(text=text, meta=fel2)

    @staticmethod
    def load(
            filename: str,
    ) -> List["TextMeta"]:
        """Static method to load a JSON file into a list of TextMeta instances.

        Use this to load a JSON file and get a list of either FEL0, FEL1, or FEL2 instances.
        For example:
            text_fel0_list = TextMeta.load_cache("~/Documents/ArcGIS/Projects/NorthSea/NorthSea0.json")
            text_fel1_list = TextMeta.load_cache("~/Documents/ArcGIS/Projects/NorthSea/NorthSea1.json")
            text_fel2_list = TextMeta.load_cache("~/Documents/ArcGIS/Projects/NorthSea/NorthSea2.json")

        Supports:
        - local files
        - file:// URLs
        - S3 URLs (s3://)
        - Google cloud storage (gcs://)
        - Azure (az://)

        :param filename: The filename to load.
        """
        filename = os.path.expanduser(filename)
        filesystem = get_filesystem(filename)
        with filesystem.open(
                filename,
                mode="r",
                encoding="UTF-8",
        ) as fp:
            return [TextMeta.model_validate(entry) for entry in json.load(fp)]

    @classmethod
    @lru_cache(typed=False)
    def load_cache(
            cls,
            filename: str,
    ) -> List[Self]:
        """Static method to load a JSON file and cache it.

        Use TextMeta.load_cache.cache_clear() to clear the cache.

        :param filename: The filename to load.
        """
        return cls.load(filename)
