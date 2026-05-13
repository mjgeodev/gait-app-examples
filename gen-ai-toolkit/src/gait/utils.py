from __future__ import annotations

import base64
import importlib
import inspect
import os
import random
import re
import string
import types
import typing
from dataclasses import dataclass
from io import BytesIO
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Type
from urllib.parse import urlparse

import requests
from PIL import Image
from fsspec import AbstractFileSystem
from pydantic import BaseModel

from .scratchpad import __SCRATCHPAD__
from .types import MessageRole, MessageType


_DISTANCE_UNITS: dict[str, str] = {
    "km": "kilometers",
    "m": "meters",
    "y": "yards",
    "yd": "yards",
    "ft": "feet",
    "mi": "miles",
    "nm": "nautical miles",
    "nmi": "nautical miles",
    "in": "inches",
    "inch": "inches",
    "mm": "millimeters",
    "cm": "centimeters",
    "dm": "decimeters",
}

_OVERLAP_TYPES: dict[str, tuple[str, str]] = {
    "notIntersects": ("INVERT", "INTERSECT"),
    "withinDistance": ("NOT_INVERT", "WITHIN_A_DISTANCE_GEODESIC"),
    "notWithinDistance": ("INVERT", "WITHIN_A_DISTANCE_GEODESIC"),
    "contains": ("NOT_INVERT", "CONTAINS"),
    "notContains": ("INVERT", "CONTAINS"),
    "within": ("NOT_INVERT", "WITHIN"),
    "notWithin": ("INVERT", "WITHIN"),
    "near": ("NOT_INVERT", "WITHIN_A_DISTANCE_GEODESIC"),
}
_OVERLAP_DEFAULT: tuple[str, str] = ("NOT_INVERT", "INTERSECT")


def get_overlap_type(
        relation: str | None,
) -> tuple[str, str]:
    """Map semantic relation names to ArcPy spatial relation parameters.

    :param relation: Semantic relation name (e.g. "intersects", "notContains", "near").
    :type relation: str | None
    :return: Tuple of (invert_flag, spatial_relation_type).
    :rtype: tuple[str, str]
    """
    return _OVERLAP_TYPES.get(relation, _OVERLAP_DEFAULT)


def get_search_distance(
        distance: float,
        units: str,
) -> str:
    """Format distance and unit for ArcPy spatial operations.

    :param distance: Distance value
    :type distance: float
    :param units: Unit of measurement
    :type units: str
    :return: Formatted distance string (e.g., "100 Meters") or empty string
    :rtype: str
    """
    units = units.lower() if units else "Meters"
    dist_unit = _DISTANCE_UNITS.get(units, units)
    return f"{distance} {dist_unit.capitalize()}" if distance > 0.0 else ""


def image_to_url(
        image_or_path: Image.Image | str,
        image_format="JPEG",
        quality: int = 95,
        timeout: float = 30,
) -> str:
    """Convert image to base64 for usage with the function i_message.

    :param image_or_path: PIL image or path of the image to encode.
    :type image_or_path: str | PIL.Image
    :param image_format: The image format to encode. Defaults to JPEG.
    :type image_format: str
    :param quality: The image quality. Defaults to 95.
    :type quality: int
    :param timeout: The image request timeout. Defaults to 30.
    :type timeout: float
    :return: The base64 encoding of the image.
    """
    if isinstance(image_or_path, str):
        if image_or_path.startswith(("http://", "https://")):
            try:
                response = requests.get(image_or_path, timeout=timeout)
                response.raise_for_status()

                if not response.content:
                    raise ValueError(f"Empty response received from URL: {image_or_path}")

                image = Image.open(BytesIO(response.content))
            except requests.exceptions.Timeout:
                raise ValueError(f"Timeout occurred while fetching image from URL: {image_or_path}")
            except requests.exceptions.ConnectionError:
                raise ValueError(f"Connection error while fetching image from URL: {image_or_path}")
            except requests.exceptions.HTTPError as e:
                raise ValueError(f"HTTP error {e.response.status_code} while fetching image from URL: {image_or_path}")
            except requests.exceptions.RequestException as e:
                raise ValueError(f"Request error while fetching image from URL: {image_or_path} - {str(e)}")
            except Exception as e:
                raise ValueError(f"Failed to open image from URL {image_or_path}: {str(e)}")
        else:
            try:
                image = Image.open(image_or_path)
            except FileNotFoundError:
                raise ValueError(f"Image file not found: {image_or_path}")
            except Exception as e:
                raise ValueError(f"Failed to open image file {image_or_path}: {str(e)}")
    else:
        image = image_or_path

    if image.mode != "RGB":
        image = image.convert("RGB")

    bytes_io = BytesIO()
    image.save(bytes_io, format=image_format, quality=quality)
    image_base64 = base64.b64encode(bytes_io.getvalue()).decode("utf-8")
    return f"data:image/{image_format.lower()};base64,{image_base64}"


def s_message(
        content: str,
) -> MessageType:
    """Create a system message.

    :param content: The content of the message.
    :return: A system message.
    """
    return dict(role=MessageRole.SYSTEM.value, content=content)


def u_message(
        content: Any,
) -> MessageType:
    """Create a user message.

    :param content: The content of the message.
    :return: A user message.
    """
    return dict(role=MessageRole.USER.value, content=content)


def a_message(
        content: Any,
) -> MessageType:
    """Create an assistant message.

    :param content: The content of the message.
    :return: An assistant message.
    """
    return dict(role=MessageRole.ASSISTANT.value, content=content)


def t_message(
        content: str,
        name: str,
        tool_call_id: str,
) -> MessageType:
    """Create a tool message.

    :param content: The content of the message.
    :param name: The name of the tool.
    :param tool_call_id: The tool call ID.
    :return: A tool message.
    """
    return dict(role=MessageRole.TOOL.value, content=content, name=name, tool_call_id=tool_call_id)


def i_message(
        image_url: str,
        text: str = None,
        mime_type=None,
) -> MessageType:
    """Create a user message with image content.
    https://docs.litellm.ai/docs/completion/vision

    :param image_url: The url of the image.
    :param text: Optional The text content of the message.
    :param mime_type: The mime-type of the image. Default is None.
    """
    content = [
        {
            "type": "image_url",
            "image_url": {
                "url": image_url,
                "format": mime_type,
            } if mime_type is not None else image_url,
        }
    ]
    if text is not None:
        content.append({"type": "text", "text": text})
    return dict(role=MessageRole.USER.value, content=content)


def _annotation_to_type(
        t: type,
) -> dict:
    if t == str:
        return {"type": "string"}
    elif t == int:
        return {"type": "integer"}
    elif t == float or t == int | float:
        return {"type": "number"}
    elif t == bool:
        return {"type": "boolean"}
    elif t == type(None):
        return {"type": "null"}
    elif t == list or t == List:
        return {"type": "array", "items": {}}
    elif t == dict or t == Dict:
        return {"type": "object", "additionalProperties": False}
    elif type(t) == types.GenericAlias or hasattr(t, '__origin__'):
        if t.__origin__ == list:
            return {"type": "array", "items": _annotation_to_type(t.__args__[0])}
        elif t.__origin__ == dict:
            if t.__args__[0] != str:
                raise ValueError(f"Unsupported type (JSON keys must be strings): {t}")
            return {
                "type": "object",
                "patternProperties": {".*": _annotation_to_type(t.__args__[1])},
            }
        elif t.__origin__ == typing.Union:
            # Handle Optional[T] which is Union[T, None]
            non_none_args = [arg for arg in t.__args__ if arg is not type(None)]
            if len(non_none_args) == 1:
                return _annotation_to_type(non_none_args[0])
            else:
                raise ValueError(f"Unsupported type (Union with multiple non-None types): {t}")
        else:
            raise ValueError(f"Unsupported type: {t}")
    elif type(t) == typing._LiteralGenericAlias:
        for arg in t.__args__:
            if type(arg) != type(t.__args__[0]):
                raise ValueError(f"Unsupported type (definite type is required): {t}")
        return {**_annotation_to_type(type(t.__args__[0])), "enum": t.__args__}
    else:
        raise ValueError(f"Unsupported type: {t}")


@dataclass(slots=True, frozen=True)
class FuncParameter:
    """Data class to represent a function parameter.
    """

    name: str
    annotation: Type[Any]
    description: Optional[str] = None
    required: bool = True
    default: Optional[any] = None

    def to_property(
            self,
    ) -> Dict[str, Any]:
        description = (
            self.description if self.description else self.name.replace("_", " ")
        )
        type_desc = _annotation_to_type(self.annotation)
        params = {"description": description, **type_desc}
        if self.default is not None:
            params["default"] = self.default
        return params


_PARAM_KEY: str = ":param"
_TYPE_KEY: str = ":type"
_RETURN_KEY: str = ":return"
_DESCRIPTION_RE = re.compile(rf"(?s)(.*?)(?=\n{_PARAM_KEY}|\n{_RETURN_KEY}|$)")
_PARAMS_RE = re.compile(rf"(?s)({_PARAM_KEY} .*?: .*?)(?=\n{_PARAM_KEY}|\n{_TYPE_KEY}|\n{_RETURN_KEY}|$)")


def function_to_tool(
        a_callable: Callable,
        strict: bool = True,
        required: bool = True,
) -> Dict:
    """Convert a callable to a JSON-serializable dictionary that adhere to OpenAI tool description.

    :param a_callable: The function to be converted.
    :param strict: Whether to enforce strict typing. Default is True.
    :param required: Whether to mark ALL parameters as required. Default is True.
    """
    doc = inspect.getdoc(a_callable)
    sig = inspect.signature(a_callable)

    if hasattr(a_callable, "__name__"):
        func_name = a_callable.__name__
    elif hasattr(a_callable, "__class__") and hasattr(a_callable.__class__, "__name__"):
        func_name = a_callable.__class__.__name__
    else:
        raise ValueError(
            "The provided callable does not have a valid name. "
            "Please ensure it is a function or a class instance with a __call__ function.",
        )
    description = (_DESCRIPTION_RE.match(doc).group(1).replace("\n", " ").strip()
                   if doc
                   else "")
    if not description:
        description = func_name.replace("_", " ")

    params = (
        [param.group().strip() for param in _PARAMS_RE.finditer(doc)]
        if doc
        else []
    )
    name_desc = {}
    for param in params:
        param = param.replace(_PARAM_KEY, "").strip()
        name, desc = param.split(":")
        name_desc[name] = desc.strip()

    parameters = []
    for name, param in sig.parameters.items():
        if name not in ["self", "cls", __SCRATCHPAD__]:
            parameters.append(
                FuncParameter(
                    name,
                    param.annotation,
                    name_desc.get(name, name.replace("_", " ")),
                    param.default is inspect.Parameter.empty,
                    (
                        param.default
                        if param.default is not inspect.Parameter.empty
                        else None
                    ),
                ),
            )
    properties = {p.name: p.to_property() for p in parameters}
    parameters = {
        "properties": properties,
        "required": [p.name for p in parameters if p.required or required],
        "description": description,
        "type": "object",
        "additionalProperties": False,
    }
    function = {
        "name": func_name,
        "parameters": parameters,
    }
    if strict:
        function["strict"] = True
    return {
        "type": "function",
        "function": function,
    }


def pydantic_to_tool(
        base_model: BaseModel,
) -> Dict[str, Any]:
    """Convert a Pydantic model to a JSON-serializable dictionary that describes the model's schema.

    :param base_model: The Pydantic model to be converted.
    """
    schema = base_model.model_json_schema()
    return {
        "type": "function",
        "function": {
            "name": base_model.__name__,
            "description": base_model.__doc__ or base_model.__name__,
            "parameters": {
                "type": "object",
                "properties": schema["properties"],
                "required": schema["required"],
                "additionalProperties": False,
            },
            "strict": True,
        },
    }


def generate_small_uuid(
        length: int = 8,
) -> str:
    """Generate a small UUID-like string of specified length.

    :param length: The length of the UUID-like string. Default is 8.
    :return: A string containing random hex characters in lower case.
    """
    # Create hex string from random choices
    return ''.join(random.choices(string.hexdigits.lower(), k=length))


def get_filesystem(
        input_path: str | Path,
) -> AbstractFileSystem:
    """Fetches fsspec filesystem object based on path input and environment variables.

    :param input_path: The path of the filesystem to be fetched. Can be a string or Path object.
    """
    input_path = str(input_path)
    parsed_url = urlparse(input_path)
    url_prefix = parsed_url.scheme

    if url_prefix in ("gs", "gcs"):
        if not importlib.util.find_spec("gcsfs"):
            raise ImportError("gcsfs not found. Install it by doing 'pip install gcsfs'.")
        if "GOOGLE_APPLICATION_CREDENTIALS" not in os.environ:
            raise EnvironmentError("Missing GOOGLE_APPLICATION_CREDENTIALS.")
        from gcsfs import GCSFileSystem
        return GCSFileSystem(token=os.getenv("GOOGLE_APPLICATION_CREDENTIALS"))

    elif url_prefix == "s3":
        if not importlib.util.find_spec("s3fs"):
            raise ImportError("s3fs not found. Install it by doing 'pip install s3fs'.")
        if "AWS_ACCESS_KEY_ID" not in os.environ or "AWS_SECRET_ACCESS_KEY" not in os.environ:
            raise EnvironmentError("Missing AWS credentials.")
        from s3fs import S3FileSystem
        client_kwargs = {}
        if "AWS_REGION" in os.environ:
            client_kwargs["region_name"] = os.getenv("AWS_REGION")
        if "AWS_ENDPOINT_URL" in os.environ:
            client_kwargs["endpoint_url"] = os.getenv("AWS_ENDPOINT_URL")
        session_tok = os.getenv("AWS_SESSION_TOKEN")
        return S3FileSystem(
            key=os.getenv("AWS_ACCESS_KEY_ID"),
            secret=os.getenv("AWS_SECRET_ACCESS_KEY"),
            token=session_tok if session_tok else None,
            client_kwargs=client_kwargs,
            use_ssl=parsed_url.scheme == "https",
            anon=False,
        )

    elif url_prefix in ("az", "azure", "abfss", "abfs"):
        if not importlib.util.find_spec("adlfs"):
            raise ImportError("adlfs not found. Install it by doing 'pip install adlfs'.")
        if "AZURE_CONN_STR" not in os.environ:
            raise EnvironmentError("Missing AZURE_CONN_STR.")
        from adlfs import AzureBlobFileSystem
        return AzureBlobFileSystem(connection_string=os.getenv("AZURE_CONN_STR"))

    else:
        if not importlib.util.find_spec("fsspec"):
            raise ImportError("fsspec not found. Install it by doing 'pip install fsspec'.")
        from fsspec.implementations.local import LocalFileSystem
        return LocalFileSystem()
