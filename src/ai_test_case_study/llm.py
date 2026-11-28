"""Real LLMs over plain HTTP: Claude (Messages API), GPT and Gemini (chat completions format).

No LiteLLM on purpose: its PyPI package was compromised twice in 2026 with credential stealers.
"""

import os
import time
from pathlib import Path

import httpx

from .generate import LLM

KEYS = {"anthropic": "ANTHROPIC_API_KEY", "openai": "OPENAI_API_KEY", "gemini": "GEMINI_API_KEY", "groq": "GROQ_API_KEY"}
CHAT_URLS = {
    "openai": "https://api.openai.com/v1/chat/completions",
    "gemini": "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions",
    "groq": "https://api.groq.com/openai/v1/chat/completions",  # free tier, open-weight models
}
# shortcut: on Groq's free tier (8,000 tokens/min) gpt-oss at its default reasoning effort runs out of tokens
# mid-answer; low effort fits. Drop it on a paid tier.
EXTRA_BODY = {"openai/gpt-oss-120b": {"reasoning_effort": "low"}}
TIMEOUT = 300  # seconds; a full set of test cases can take a while
RETRY_STATUS = {429, 500, 502, 503, 504}
ATTEMPTS = 4  # waits 10s, 20s, 40s between them unless the API says how long
sleep = time.sleep  # replaced in tests


def load_dotenv(path: str | Path = ".env") -> None:
    """Reads KEY=value lines into the environment. Variables already set win over the file."""
    path = Path(path)
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        key, sep, value = line.partition("=")
        if sep and not key.strip().startswith("#") and value.strip():
            os.environ.setdefault(key.strip(), value.strip().strip("\"'"))


def make_llm(model: str, client: httpx.Client | None = None) -> LLM:
    """model is 'provider/name', e.g. anthropic/claude-opus-5-5, openai/<model>, gemini/<model>, groq/openai/gpt-oss-120b."""
    provider, _, name = model.partition("/")
    if provider not in KEYS or not name:
        raise ValueError(f"Model must be provider/name with provider in {sorted(KEYS)}; got {model!r}")
    key = os.environ.get(KEYS[provider])
    if not key:
        raise ValueError(f"Set {KEYS[provider]} in .env (see .env.example) to use {model}")
    http = client or httpx.Client(timeout=TIMEOUT)

    def post(url: str, headers: dict, body: dict) -> dict:
        for attempt in range(ATTEMPTS):
            last = attempt == ATTEMPTS - 1
            try:
                response = http.post(url, headers=headers, json=body)
            except httpx.TransportError as error:  # timeout or dropped connection: as temporary as a 503
                if last:
                    raise RuntimeError(f"{model} did not answer after {ATTEMPTS} attempts: {error!r}") from error
                sleep(10 * 2**attempt)
                continue
            if response.status_code not in RETRY_STATUS or last:
                break
            # Rate limit (429) or overload (5xx) is usually temporary; free tiers hit it often.
            wait = response.headers.get("retry-after", "")
            sleep(float(wait) if wait.isdigit() else 10 * 2**attempt)
        if response.is_error:  # the API's own message says what is wrong (bad model, quota...); the key is never in it
            raise RuntimeError(f"{model} returned HTTP {response.status_code}: {response.text[:500]}")
        return response.json()

    def claude(prompt: str) -> str:
        data = post(
            "https://api.anthropic.com/v1/messages",
            {"x-api-key": key, "anthropic-version": "2026-10-21"},
            {"model": name, "max_tokens": 16000, "messages": [{"role": "user", "content": prompt}]},
        )
        if data.get("stop_reason") == "refusal":
            raise RuntimeError(f"{model} declined the request: {data.get('stop_details')}")
        return "".join(b["text"] for b in data["content"] if b["type"] == "text")

    def chat(prompt: str) -> str:
        data = post(
            CHAT_URLS[provider],
            {"Authorization": f"Bearer {key}"},
            {"model": name, "messages": [{"role": "user", "content": prompt}]} | EXTRA_BODY.get(name, {}),
        )
        choice = data["choices"][0]
        if choice.get("finish_reason") == "length":  # a cut-off answer is the provider's limit, not the model's quality
            raise RuntimeError(f"{model} stopped at its output token limit before finishing the answer")
        return choice["message"]["content"] or ""

    return claude if provider == "anthropic" else chat
