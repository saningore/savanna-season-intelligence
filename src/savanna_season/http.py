from __future__ import annotations

import time
from typing import Any

import requests

SESSION = requests.Session()
SESSION.headers.update({"User-Agent": "SAFI-savanna-season-intelligence/0.1 (research; non-commercial)"})


def get_json(url: str, params: dict[str, Any] | None = None, timeout: int = 180, retries: int = 5) -> Any:
    last_error: Exception | None = None
    for attempt in range(1, retries + 1):
        try:
            response = SESSION.get(url, params=params, timeout=timeout)
            if response.status_code == 429:
                raise RuntimeError(f"429 rate limit for {response.url}: {response.text[:200]}")
            if response.status_code in {500, 502, 503, 504}:
                raise requests.HTTPError(f"{response.status_code} for {response.url}")
            response.raise_for_status()
            payload = response.json()
            if isinstance(payload, dict) and payload.get("error"):
                raise RuntimeError(str(payload))
            return payload
        except (requests.RequestException, ValueError) as exc:
            last_error = exc
            time.sleep(min(2 ** attempt, 20))
    raise RuntimeError(f"Failed to download {url}: {last_error}") from last_error


def download_file(url: str, destination, timeout: int = 180, retries: int = 5) -> None:
    destination.parent.mkdir(parents=True, exist_ok=True)
    last_error: Exception | None = None
    for attempt in range(1, retries + 1):
        try:
            with SESSION.get(url, timeout=timeout, stream=True) as response:
                response.raise_for_status()
                tmp = destination.with_suffix(destination.suffix + ".part")
                with tmp.open("wb") as handle:
                    for chunk in response.iter_content(chunk_size=1024 * 256):
                        if chunk:
                            handle.write(chunk)
                tmp.replace(destination)
                return
        except requests.RequestException as exc:
            last_error = exc
            time.sleep(min(2 ** attempt, 20))
    raise RuntimeError(f"Failed to download {url}: {last_error}") from last_error
