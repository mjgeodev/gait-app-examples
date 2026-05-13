from __future__ import annotations

from pydantic import BaseModel, Field


class FieldDefinition(BaseModel):
    """Field definition matching ArcGIS REST API FeatureSet specification.

    Represents a field in an ArcGIS FeatureSet or RecordSet with explicit
    typing for better validation and type safety.

    See: https://developers.arcgis.com/rest/services-reference/enterprise/featureset-object/

    :var name: Field name (e.g., "OBJECTID", "Shape", "PopulationCount")
    :var type: ArcGIS field type (esriFieldTypeString, esriFieldTypeInteger, etc.)
    :var alias: Human-readable field alias
    :var length: Maximum length for string fields
    """
    name: str = Field(description="Field name")
    type: str = Field(
        description="ArcGIS field type: esriFieldTypeString, esriFieldTypeInteger, "
                    "esriFieldTypeSmallInteger, esriFieldTypeDouble, esriFieldTypeSingle, "
                    "esriFieldTypeDate, esriFieldTypeOID, esriFieldTypeGeometry, "
                    "esriFieldTypeBlob, esriFieldTypeRaster, esriFieldTypeGUID, "
                    "esriFieldTypeGlobalID, esriFieldTypeXML"
    )
    alias: str | None = Field(default=None, description="Human-readable field alias")
    length: int | None = Field(default=None, description="Maximum length for string fields")
