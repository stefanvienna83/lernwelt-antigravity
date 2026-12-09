"""Clean LLM API client abstraction (starting with Google Gemini REST API).

Uses only Python standard library (urllib.request + json) so no pip install is needed.
Designed with a minimal interface (`generate_json`) so OpenAI/Anthropic adapters can
be added later without touching the workflow logic.
"""

from __future__ import annotations

import http.client
import json
import os
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

# Approximate Gemini 2.5 API list prices (USD per 1M tokens, <=200k context)
# Used for transparent cost estimation in reports; update anytime if pricing changes.
GEMINI_PRICING_USD_PER_1M: Dict[str, Dict[str, float]] = {
    "gemini-flash-latest": {"input": 0.30, "cached_input": 0.03, "output": 2.50},
    "gemini-flash-lite-latest": {"input": 0.10, "cached_input": 0.01, "output": 0.40},
    "gemini-pro-latest": {"input": 1.25, "cached_input": 0.125, "output": 10.00},
    "gemini-3": {"input": 0.30, "cached_input": 0.03, "output": 2.50},
    "gemini-2.5-flash": {"input": 0.30, "cached_input": 0.03, "output": 2.50},
    "gemini-2.5-flash-lite": {"input": 0.10, "cached_input": 0.01, "output": 0.40},
    "gemini-2.5-pro": {"input": 1.25, "cached_input": 0.125, "output": 10.00},
}


def load_dotenv(env_path: Path) -> None:
    """Load simple KEY=VALUE lines (or a bare AIza... Gemini key) from a local .env file."""
    if not env_path.exists():
        return
    for raw_line in env_path.read_text(encoding="utf-8-sig").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        if "=" not in line:
            cleaned = line.strip('"').strip("'").strip()
            if cleaned and " " not in cleaned and "GEMINI_API_KEY" not in os.environ:
                os.environ["GEMINI_API_KEY"] = cleaned
            continue
        k, v = line.split("=", 1)
        k = k.strip()
        v = v.strip().strip('"').strip("'")
        if k and k not in os.environ:
            os.environ[k] = v


def estimate_cost_usd(model: str, usage: Dict[str, int], is_batch: bool = False) -> float:
    """Estimate call cost in USD from Gemini usageMetadata."""
    # Match base model name if a version suffix is used
    rates = None
    for prefix, r in GEMINI_PRICING_USD_PER_1M.items():
        if model.startswith(prefix):
            rates = r
            break
    if not rates:
        return 0.0

    prompt_tokens = int(usage.get("promptTokenCount", 0))
    cached_tokens = int(usage.get("cachedContentTokenCount", 0))
    uncached_input = max(0, prompt_tokens - cached_tokens)
    output_tokens = int(usage.get("candidatesTokenCount", 0)) + int(
        usage.get("thoughtsTokenCount", 0)
    )

    batch_mult = 0.5 if is_batch else 1.0
    cost = (
        (uncached_input / 1_000_000) * rates["input"] * batch_mult
        + (cached_tokens / 1_000_000) * rates["cached_input"]
        + (output_tokens / 1_000_000) * rates["output"] * batch_mult
    )
    return cost


class GeminiClient:
    """Zero-dependency Google Gemini REST API client with Structured JSON Output."""

    API_BASE = "https://generativelanguage.googleapis.com/v1beta/models"

    def __init__(
        self,
        api_key: Optional[str] = None,
        timeout_seconds: int = 180,
        max_retries: int = 3,
    ) -> None:
        self.api_key = (api_key or os.environ.get("GEMINI_API_KEY", "")).strip()
        if not self.api_key:
            raise ValueError(
                "GEMINI_API_KEY fehlt. Bitte als Umgebungsvariable setzen oder in "
                "'produktions_workflow/.env' eintragen (Vorlage: .env.example)."
            )
        self.timeout_seconds = timeout_seconds
        self.max_retries = max_retries
        self.usage_totals: Dict[str, Dict[str, Any]] = {}
        self._lock = threading.Lock()

    def _record_usage(self, model: str, usage: Dict[str, int], is_batch: bool = False) -> float:
        cost = estimate_cost_usd(model, usage, is_batch=is_batch)
        with self._lock:
            bucket = self.usage_totals.setdefault(
                model,
                {
                    "calls": 0,
                    "prompt_tokens": 0,
                    "cached_tokens": 0,
                    "output_tokens": 0,
                    "thoughts_tokens": 0,
                    "estimated_cost_usd": 0.0,
                },
            )
            bucket["calls"] += 1
            bucket["prompt_tokens"] += int(usage.get("promptTokenCount", 0))
            bucket["cached_tokens"] += int(usage.get("cachedContentTokenCount", 0))
            bucket["output_tokens"] += int(usage.get("candidatesTokenCount", 0))
            bucket["thoughts_tokens"] += int(usage.get("thoughtsTokenCount", 0))
            bucket["estimated_cost_usd"] += cost
        return cost

    def create_cached_content(
        self,
        model: str,
        system_prompt: str,
        ttl_seconds: int = 3600,
    ) -> Optional[str]:
        """Create an explicit Gemini CachedContent for systemInstruction; returns cache name or None."""
        url = "https://generativelanguage.googleapis.com/v1beta/cachedContents"
        body = {
            "model": f"models/{model}",
            "systemInstruction": {"parts": [{"text": system_prompt}]},
            "ttl": f"{int(ttl_seconds)}s",
        }
        payload_bytes = json.dumps(body, ensure_ascii=False).encode("utf-8")
        req = urllib.request.Request(
            url,
            data=payload_bytes,
            method="POST",
            headers={
                "Content-Type": "application/json; charset=utf-8",
                "x-goog-api-key": self.api_key,
            },
        )
        try:
            with urllib.request.urlopen(req, timeout=self.timeout_seconds) as resp:
                raw = json.loads(resp.read().decode("utf-8"))
            return raw.get("name")
        except Exception as exc:
            print(f"    [Cache-Warnung] Explicit Caching für {model} fehlgeschlagen ({exc}); nutze Standard-Prompt.")
            return None

    def generate_json(
        self,
        model: str,
        system_prompt: str,
        user_prompt: str,
        schema: Dict[str, Any],
        temperature: float = 0.7,
        thinking_level: Optional[str] = None,
        cached_content: Optional[str] = None,
    ) -> Tuple[Dict[str, Any], Dict[str, Any]]:
        """Call Gemini generateContent with strict JSON schema and return (parsed_json, meta)."""
        url = f"{self.API_BASE}/{model}:generateContent"
        gen_cfg: Dict[str, Any] = {
            "temperature": temperature,
            "responseMimeType": "application/json",
            "responseJsonSchema": schema,
        }
        if thinking_level:
            gen_cfg["thinkingConfig"] = {"thinkingLevel": thinking_level.strip().upper()}
        body: Dict[str, Any] = {
            "contents": [
                {
                    "role": "user",
                    "parts": [{"text": user_prompt}],
                }
            ],
            "generationConfig": gen_cfg,
        }
        if cached_content:
            body["cachedContent"] = cached_content
        else:
            body["systemInstruction"] = {"parts": [{"text": system_prompt}]}
        payload_bytes = json.dumps(body, ensure_ascii=False).encode("utf-8")

        last_err: Optional[Exception] = None
        for attempt in range(1, self.max_retries + 1):
            req = urllib.request.Request(
                url,
                data=payload_bytes,
                method="POST",
                headers={
                    "Content-Type": "application/json; charset=utf-8",
                    "x-goog-api-key": self.api_key,
                },
            )
            try:
                with urllib.request.urlopen(req, timeout=self.timeout_seconds) as resp:
                    raw = json.loads(resp.read().decode("utf-8"))
                usage = raw.get("usageMetadata", {})
                cost = self._record_usage(model, usage)

                candidates = raw.get("candidates", [])
                if not candidates:
                    raise RuntimeError(f"Gemini returned no candidates: {raw}")
                parts = candidates[0].get("content", {}).get("parts", [])
                text_out = "".join(p.get("text", "") for p in parts if isinstance(p, dict)).strip()
                if not text_out:
                    raise RuntimeError(f"Gemini returned empty text: {raw}")

                parsed = json.loads(text_out)
                return parsed, {"model": model, "usage": usage, "estimated_cost_usd": round(cost, 6)}

            except urllib.error.HTTPError as e:
                err_body = e.read().decode("utf-8", errors="replace")
                last_err = RuntimeError(f"HTTP {e.code} from Gemini ({model}): {err_body[:500]}")
                # Retry on rate limit (429) or transient server errors (5xx)
                if e.code in {429, 500, 502, 503, 504} and attempt < self.max_retries:
                    time.sleep(2 ** attempt)
                    continue
                raise last_err
            except (
                urllib.error.URLError,
                http.client.HTTPException,
                OSError,
                TimeoutError,
                json.JSONDecodeError,
            ) as e:
                last_err = e
                if attempt < self.max_retries:
                    wait_s = 3 * attempt
                    print(f"    [Retry {attempt}/{self.max_retries - 1} nach {type(e).__name__}, warte {wait_s}s...]", flush=True)
                    time.sleep(wait_s)
                    continue
                raise

        raise RuntimeError(f"Gemini call failed after {self.max_retries} attempts: {last_err}")

    def _http_json(self, url: str, method: str = "GET", body: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        payload_bytes = json.dumps(body, ensure_ascii=False).encode("utf-8") if body is not None else None
        headers = {"x-goog-api-key": self.api_key}
        if payload_bytes is not None:
            headers["Content-Type"] = "application/json; charset=utf-8"

        last_err: Optional[Exception] = None
        for attempt in range(1, self.max_retries + 1):
            req = urllib.request.Request(url, data=payload_bytes, method=method, headers=headers)
            try:
                with urllib.request.urlopen(req, timeout=self.timeout_seconds) as resp:
                    return json.loads(resp.read().decode("utf-8"))
            except urllib.error.HTTPError as e:
                err_body = e.read().decode("utf-8", errors="replace")
                last_err = RuntimeError(f"HTTP {e.code} from Gemini ({url}): {err_body[:500]}")
                if e.code in {429, 500, 502, 503, 504} and attempt < self.max_retries:
                    time.sleep(2 ** attempt)
                    continue
                raise last_err
            except (urllib.error.URLError, http.client.HTTPException, OSError, TimeoutError) as e:
                last_err = e
                if attempt < self.max_retries:
                    time.sleep(3 * attempt)
                    continue
                raise
        raise RuntimeError(f"Gemini HTTP call failed after {self.max_retries} attempts: {last_err}")

    def generate_json_batch(
        self,
        model: str,
        requests: List[Dict[str, Any]],
        display_name: str = "lernwelt-batch",
        poll_interval: int = 15,
        max_wait_seconds: int = 3600,
    ) -> Dict[str, Tuple[Optional[Dict[str, Any]], Dict[str, Any]]]:
        """Submit inline requests to Gemini Batch API, poll until completion, and return {key: (parsed_json, meta)}."""
        if not requests:
            return {}

        inlined_requests = []
        for item in requests:
            inlined_requests.append({
                "request": {
                    "contents": [{"role": "user", "parts": [{"text": item["user_prompt"]}]}],
                    "systemInstruction": {"parts": [{"text": item["system_prompt"]}]},
                    "generationConfig": {
                        "temperature": item.get("temperature", 0.7),
                        "responseMimeType": "application/json",
                        "responseSchema": item["schema"],
                    },
                },
                "metadata": {"key": item["key"]},
            })

        create_url = f"{self.API_BASE}/{model}:batchGenerateContent"
        create_body = {
            "batch": {
                "displayName": display_name,
                "inputConfig": {"requests": {"requests": inlined_requests}},
            }
        }
        created = self._http_json(create_url, method="POST", body=create_body)
        batch_name = created.get("name", "")
        if not batch_name:
            raise RuntimeError(f"Batch creation did not return a job name: {created}")

        print(f"  [Batch] Gestartet: {batch_name} ({len(requests)} Requests, Modell={model})", flush=True)
        poll_url = f"https://generativelanguage.googleapis.com/v1beta/{batch_name}"
        terminal_states = {
            "JOB_STATE_SUCCEEDED", "BATCH_STATE_SUCCEEDED",
            "JOB_STATE_FAILED", "BATCH_STATE_FAILED",
            "JOB_STATE_CANCELLED", "BATCH_STATE_CANCELLED",
            "JOB_STATE_EXPIRED", "BATCH_STATE_EXPIRED",
        }
        start_ts = time.time()
        last_state = ""

        while True:
            status_obj = self._http_json(poll_url, method="GET")
            state = status_obj.get("metadata", {}).get("state") or status_obj.get("state") or ""
            if state != last_state:
                print(f"  [Batch] {batch_name} -> {state}", flush=True)
                last_state = state
            if state in terminal_states or status_obj.get("done") is True:
                break
            if time.time() - start_ts > max_wait_seconds:
                raise TimeoutError(f"Batch job {batch_name} timed out after {max_wait_seconds}s (last state: {state})")
            time.sleep(poll_interval)

        if state not in {"JOB_STATE_SUCCEEDED", "BATCH_STATE_SUCCEEDED"}:
            raise RuntimeError(f"Batch job {batch_name} ended with state {state}: {status_obj.get('error')}")

        inlined_responses = (
            status_obj.get("metadata", {})
            .get("output", {})
            .get("inlinedResponses", {})
            .get("inlinedResponses")
        )
        if inlined_responses is None:
            resp_block = status_obj.get("response", {}).get("inlinedResponses")
            if isinstance(resp_block, dict):
                inlined_responses = resp_block.get("inlinedResponses")
            elif isinstance(resp_block, list):
                inlined_responses = resp_block
        if inlined_responses is None:
            raise RuntimeError(f"Batch job {batch_name} succeeded but no inlinedResponses found: {list(status_obj.keys())}")

        results: Dict[str, Tuple[Optional[Dict[str, Any]], Dict[str, Any]]] = {}
        for idx, resp_item in enumerate(inlined_responses):
            key = resp_item.get("metadata", {}).get("key") or requests[idx]["key"]
            if resp_item.get("error"):
                results[key] = (None, {"model": model, "error": resp_item["error"], "batch": True})
                continue
            gen_resp = resp_item.get("response", {})
            usage = gen_resp.get("usageMetadata", {})
            cost = self._record_usage(model, usage, is_batch=True)
            candidates = gen_resp.get("candidates", [])
            if not candidates:
                results[key] = (None, {"model": model, "error": "No candidates", "batch": True})
                continue
            parts = candidates[0].get("content", {}).get("parts", [])
            text_out = "".join(p.get("text", "") for p in parts if isinstance(p, dict)).strip()
            try:
                parsed = json.loads(text_out)
                results[key] = (parsed, {"model": model, "usage": usage, "estimated_cost_usd": round(cost, 6), "batch": True})
            except json.JSONDecodeError as e:
                results[key] = (None, {"model": model, "error": f"JSONDecodeError: {e}", "batch": True})

        return results

    def summary(self) -> Dict[str, Any]:
        with self._lock:
            total_usd = sum(v["estimated_cost_usd"] for v in self.usage_totals.values())
            return {
                "by_model": {
                    m: {**v, "estimated_cost_usd": round(v["estimated_cost_usd"], 5)}
                    for m, v in self.usage_totals.items()
                },
                "total_estimated_cost_usd": round(total_usd, 5),
            }
