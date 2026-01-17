from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

import requests

API_VERSION = os.getenv("DOC_TRANSLATION_API_VERSION", "2024-05-01")


@dataclass
class FormatsResult:
    ext_to_content_type: Dict[str, str]
    raw: object | None = None
    error: str | None = None


_FALLBACK_MAP = {
    ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    ".pptx": "application/vnd.openxmlformats-officedocument.presentationml.presentation",
    ".xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    ".pdf": "application/pdf",
    ".txt": "text/plain",
    ".md": "text/markdown",
    ".html": "text/html",
}


def _normalize_ext(ext: str) -> str:
    ext = ext.strip()
    if not ext:
        return ext
    if not ext.startswith("."):
        ext = "." + ext
    return ext.lower()


def fetch_supported_document_formats(base_url: str, timeout_s: int = 10) -> FormatsResult:
    """Query the Translator container for supported doc formats.

    We use the container endpoint (no key needed) rather than cloud.
    If it fails, fall back to a small conservative mapping.
    """
    base_url = base_url.rstrip("/")
    url = f"{base_url}/translator/document/formats"
    params = {"api-version": API_VERSION, "type": "document"}

    try:
        r = requests.get(url, params=params, timeout=timeout_s)
        r.raise_for_status()
        data = r.json()

        ext_map: Dict[str, str] = {}

        if isinstance(data, list):
            for item in data:
                if not isinstance(item, dict):
                    continue

                # Extensions may appear under several possible keys.
                exts = (
                    item.get("fileExtensions")
                    or item.get("fileExtension")
                    or item.get("extensions")
                    or item.get("extension")
                )

                # Content types may appear under several possible keys.
                ctypes = (
                    item.get("contentTypes")
                    or item.get("contentType")
                    or item.get("mimeTypes")
                    or item.get("mimeType")
                )

                # Normalize to lists
                if isinstance(exts, str):
                    exts_list = [exts]
                elif isinstance(exts, list):
                    exts_list = exts
                else:
                    exts_list = []

                if isinstance(ctypes, str):
                    ctypes_list = [ctypes]
                elif isinstance(ctypes, list):
                    ctypes_list = ctypes
                else:
                    ctypes_list = []

                chosen_ct = (ctypes_list[0] if ctypes_list else "application/octet-stream")

                for ext in exts_list:
                    if not isinstance(ext, str):
                        continue
                    ne = _normalize_ext(ext)
                    if ne:
                        # keep first seen content type for extension
                        ext_map.setdefault(ne, chosen_ct)

        if not ext_map:
            # Some tenants may restrict this API in certain contexts; keep the app usable.
            return FormatsResult(ext_to_content_type=dict(_FALLBACK_MAP), raw=data, error="Empty formats list; using fallback mapping.")

        return FormatsResult(ext_to_content_type=ext_map, raw=data)

    except Exception as e:
        return FormatsResult(ext_to_content_type=dict(_FALLBACK_MAP), raw=None, error=str(e))


def allowed_extensions(ext_to_content_type: Dict[str, str]) -> List[str]:
    """Return extensions without the dot, as required by Streamlit file_uploader."""
    exts = []
    for ext in sorted(ext_to_content_type.keys()):
        if ext.startswith(".") and len(ext) > 1:
            exts.append(ext[1:])
    return exts
