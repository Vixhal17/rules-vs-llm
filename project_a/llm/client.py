from __future__ import annotations

import hashlib
import json
import os
import time
from pathlib import Path
from typing import Any

import requests
from dotenv import load_dotenv

load_dotenv()

MODEL_NAME = "gemini-3.5-flash-lite"

_BASE_DIR = Path(__file__).resolve().parent
_CACHE_DIR = _BASE_DIR.parent.parent / "replay"
_LOG_FILE = _BASE_DIR / "logs" / "calls.jsonl"
_API_URL = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"


def call_gemini(
    prompt: str,
    run_number: int = 1,
    model: str = MODEL_NAME,
    max_retries: int = 5,
    initial_backoff_seconds: float = 2.0,
    response_schema: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Call Gemini with temperature 0, return parsed JSON, cache by (model, prompt, run_number), and log metrics."""
    _CACHE_DIR.mkdir(parents=True, exist_ok=True)
    _LOG_FILE.parent.mkdir(parents=True, exist_ok=True)

    cache_key = hashlib.sha256(
        json.dumps({"model": model, "prompt": prompt, "run_number": run_number}, sort_keys=True).encode("utf-8")
    ).hexdigest()
    cache_path = _CACHE_DIR / f"{cache_key}.json"

    if cache_path.exists():
        cached = json.loads(cache_path.read_text(encoding="utf-8"))
        return cached["parsed"]

    if os.getenv("REPLAY_ONLY", "").strip().lower() in ("1", "true", "yes"):
        raise RuntimeError(
            f"Replay cache miss for {cache_key[:12]} ({model}, run={run_number}). "
            "Run with --live and GEMINI_API_KEY set to fetch new responses."
        )

    live_log = os.getenv("LIVE_CALLS_LOG", "").strip()
    if live_log:
        Path(live_log).parent.mkdir(parents=True, exist_ok=True)
        with Path(live_log).open("a", encoding="utf-8") as lf:
            lf.write(f"{cache_key}\n")

    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key or api_key == "your_gemini_api_key_here":
        raise RuntimeError("GEMINI_API_KEY is missing or still set to the placeholder in .env")

    url = _API_URL.format(model=model)
    gen_config: dict[str, Any] = {
        "temperature": 0,
        "responseMimeType": "application/json",
    }
    if response_schema is not None:
        gen_config["responseSchema"] = response_schema

    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": gen_config,
    }

    last_error: Exception | None = None
    backoff = initial_backoff_seconds

    for attempt in range(max_retries + 1):
        start = time.perf_counter()
        response = requests.post(url, params={"key": api_key}, json=payload, timeout=60)
        latency_ms = round((time.perf_counter() - start) * 1000, 2)

        if response.status_code in (429, 503) or "RESOURCE_EXHAUSTED" in response.text:
            last_error = RuntimeError(f"Transient API error (HTTP {response.status_code}): {response.text[:300]}")
            if attempt < max_retries:
                time.sleep(backoff)
                backoff *= 2
                continue
            raise last_error

        if not response.ok:
            raise RuntimeError(f"Gemini API error (HTTP {response.status_code}): {response.text}")

        raw_response = response.json()
        usage = raw_response.get("usageMetadata", {})
        input_tokens = usage.get("promptTokenCount")
        output_tokens = usage.get("candidatesTokenCount")

        text = (
            raw_response.get("candidates", [{}])[0]
            .get("content", {})
            .get("parts", [{}])[0]
            .get("text", "")
        )
        parsed = json.loads(text)

        record = {
            "timestamp": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
            "model": model,
            "run_number": run_number,
            "cache_key": cache_key,
            "latency_ms": latency_ms,
            "input_tokens": input_tokens,
            "output_tokens": output_tokens,
            "raw_response": raw_response,
            "parsed": parsed,
        }
        cache_path.write_text(json.dumps(record, indent=2, ensure_ascii=False), encoding="utf-8")
        with _LOG_FILE.open("a", encoding="utf-8") as log_f:
            log_f.write(json.dumps(record, ensure_ascii=False) + "\n")

        return parsed

    raise last_error or RuntimeError("Gemini API call failed after retries")
