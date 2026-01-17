from __future__ import annotations

import os
from pathlib import Path
from typing import Optional

import requests

DOC_API_VERSION = os.getenv("DOC_TRANSLATION_API_VERSION", "2024-05-01")


def translate_document_sync_to_file(
    *,
    base_url: str,
    input_path: Path,
    output_path: Path,
    target_language: str,
    source_language: Optional[str] = None,
    content_type: str = "application/octet-stream",
    timeout_s: int = 1200,
) -> None:
    """Translate one file using the local Translator container (sync document translation).

    Streams response body to output_path.
    """
    base_url = base_url.rstrip("/")
    url = f"{base_url}/translator/document:translate"

    params = {
        "api-version": DOC_API_VERSION,
        "targetLanguage": target_language,
    }
    if source_language:
        params["sourceLanguage"] = source_language

    output_path.parent.mkdir(parents=True, exist_ok=True)

    with open(input_path, "rb") as f:
        files = {
            "document": (input_path.name, f, content_type),
        }
        with requests.post(url, params=params, files=files, stream=True, timeout=timeout_s) as resp:
            if not resp.ok:
                # try to capture useful error
                try:
                    detail = resp.json()
                except Exception:
                    detail = resp.text
                raise RuntimeError(f"Translator error {resp.status_code}: {detail}")

            with open(output_path, "wb") as out:
                for chunk in resp.iter_content(chunk_size=1024 * 256):
                    if chunk:
                        out.write(chunk)


def ping_container_ready(base_url: str, timeout_s: int = 2) -> bool:
    """Basic readiness check. Many Foundry Tools containers expose /ready."""
    base_url = base_url.rstrip("/")
    try:
        r = requests.get(f"{base_url}/ready", timeout=timeout_s)
        return r.status_code == 200
    except Exception:
        return False
