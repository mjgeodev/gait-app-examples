# -*- coding: utf-8 -*-
"""Application settings loader."""

import json
import logging
import os
from collections import ChainMap
from functools import lru_cache

from gait import get_filesystem
from models import Settings

logger = logging.getLogger(__name__)

def _get_env_bool(name: str, default: bool) -> bool:
     """Parse a boolean environment variable safely."""
     value = os.environ.get(name)
     if value is None:
         return default
     value_normalized = value.strip().lower()
     if value_normalized in {"1", "true", "yes", "on"}:
         return True
     if value_normalized in {"0", "false", "no", "off", ""}:
         return False
     # Fallback to default for unrecognized values to avoid surprises.
     return default

def _get_portal_urls() -> list[dict]:
    """Build the auth portals list from environment variables.

    Supports GAIT_AUTH_URLS (comma-separated) with fallback to GAIT_AUTH_URL.
    Group IDs can be set per-portal via GAIT_AUTH_GROUP_IDS (comma-separated,
    positionally matched) or a single GAIT_AUTH_GROUP_ID applied to all.
    """
    urls_env = os.environ.get("GAIT_AUTH_URLS", "")
    group_ids_env = os.environ.get("GAIT_AUTH_GROUP_IDS", "")

    if urls_env:
        urls = [u.strip().rstrip("/") for u in urls_env.split(",") if u.strip()]

    if not urls_env or not urls:
        single = os.environ.get("GAIT_AUTH_URL", "").strip().rstrip("/")
        urls = [single] if single else ["https://www.arcgis.com"]

    if group_ids_env:
        gids = [g.strip() or None for g in group_ids_env.split(",")]
    else:
        single_gid = (os.environ.get("GAIT_AUTH_GROUP_ID") or "").strip() or None
        gids = [single_gid] * len(urls)

    return [
        {"portal_url": url, "group_id": gids[i] if i < len(gids) else None}
        for i, url in enumerate(urls)
    ]

@lru_cache
def get_settings() -> Settings:
    """Get GAIT settings from environment variables and configuration files."""
    defaults = {
        "title": os.environ.get("TITLE", "GeoAgent"),
        "version": os.environ.get("VERSION", "0.1"),
        "llm_model_name": os.environ.get("LLM_MODEL_NAME", "azure/gpt-4.1"),
        "emb_model_name": os.environ.get("EMB_MODEL_NAME", "multi-qa-mpnet-base-cos-v1"),
        "num_fel0": int(os.environ.get("NUM_FEL0", 5)),
        "num_fel1": int(os.environ.get("NUM_FEL1", 5)),
        "num_fel2": int(os.environ.get("NUM_FEL2", 5)),
        "disable_auth": _get_env_bool("GAIT_AUTH_DISABLED", True),
        "auth_portals": _get_portal_urls(),
        "feedback_provider": os.environ.get("FEEDBACK_PROVIDER", "sqlite"),
        "feedback_kwargs": {},
    }
    settings_json = os.path.expanduser(os.environ.get("SETTINGS_JSON", "settings.json"))
    fs = get_filesystem(settings_json)
    if fs.exists(settings_json):
        with fs.open(settings_json, mode="r", encoding="utf-8") as fp:
            settings_doc = json.load(fp)
            # Migrate legacy settings to auth_portals list
            if "auth_portals" not in settings_doc:
                portal_url = settings_doc.pop("auth_portal_url", None)
                portal_urls = settings_doc.pop("auth_portal_urls", None)
                group_id = settings_doc.pop("auth_group_id", None)
                if portal_urls:
                    settings_doc["auth_portals"] = [
                        {"portal_url": u, "group_id": group_id} for u in portal_urls
                    ]
                elif portal_url:
                    settings_doc["auth_portals"] = [
                        {"portal_url": portal_url, "group_id": group_id}
                    ]
            else:
                settings_doc.pop("auth_portal_url", None)
                settings_doc.pop("auth_portal_urls", None)
                settings_doc.pop("auth_group_id", None)
            overrides = {k: v for k, v in settings_doc.items() if k in defaults}
    else:
        logger.warning(
            "Settings file %s does not exist; using defaults.",
            settings_json,
        )
        overrides = {}
    return Settings(**ChainMap(overrides, defaults))
