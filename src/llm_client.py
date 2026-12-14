import os
import json
import urllib.error
import urllib.request

from dotenv import load_dotenv
from groq import Groq

load_dotenv()

# Set LLM_PROVIDER=ollama in .env to run locally. The default stays Groq.
OLLAMA_DEFAULT_URL = "http://localhost:11434"
OLLAMA_DEFAULT_MODEL = "llama3.1:8b"
OLLAMA_DEFAULT_NUM_CTX = 16384


class ProviderError(RuntimeError):
    """A non-Groq provider could not serve the request."""

    def __init__(self, message: str, status_code: int | None = None):
        super().__init__(message)
        self.status_code = status_code


class OllamaError(ProviderError):
    pass


class GeminiError(ProviderError):
    pass


GEMINI_DEFAULT_URL = "https://generativelanguage.googleapis.com/v1beta"
GEMINI_DEFAULT_MODEL = "gemini-3.5-flash"


def get_provider() -> str:
    provider = os.getenv("LLM_PROVIDER", "groq").strip().lower()

    if provider not in ("groq", "ollama", "gemini"):
        raise ValueError("LLM_PROVIDER must be 'groq', 'ollama' or 'gemini'.")

    return provider


def get_active_model() -> str | None:
    if get_provider() == "gemini":
        return os.getenv("GEMINI_MODEL", GEMINI_DEFAULT_MODEL)
    if get_provider() == "ollama":
        return os.getenv("OLLAMA_MODEL", OLLAMA_DEFAULT_MODEL)
    return os.getenv("GROQ_MODEL")


def get_num_ctx() -> int:
    return int(os.getenv("OLLAMA_NUM_CTX", OLLAMA_DEFAULT_NUM_CTX))


def _ollama_request(path: str, payload: dict | None = None) -> dict:
    url = os.getenv("OLLAMA_URL", OLLAMA_DEFAULT_URL).rstrip("/") + path
    request = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8") if payload else None,
        headers={"Content-Type": "application/json"},
    )

    try:
        with urllib.request.urlopen(request, timeout=900) as response:
            return json.loads(response.read().decode("utf-8"))
    except OSError as error:
        raise OllamaError(f"Ollama request to {url} failed: {error}") from error


def check_ollama() -> None:
    """Fail early if Ollama is not running or the model is not downloaded."""
    model = get_active_model()
    names = [item["name"] for item in _ollama_request("/api/tags")["models"]]

    if model not in names and f"{model}:latest" not in names:
        raise OllamaError(f"Model '{model}' not found. Run: ollama pull {model}")


def _ollama_chat(
    messages: list[dict],
    temperature: float,
    max_tokens: int,
    schema: dict | None = None,
) -> str:
    num_ctx = get_num_ctx()

    # Ollama silently drops text that does not fit, so refuse instead.
    # 4 characters per token is a rough estimate.
    estimated = sum(len(m["content"]) for m in messages) // 4
    if estimated + max_tokens > num_ctx:
        raise OllamaError(
            f"Prompt (~{estimated} tokens) does not fit num_ctx={num_ctx}.",
            status_code=413,
        )

    payload = {
        "model": get_active_model(),
        "messages": messages,
        "stream": False,
        "options": {
            "temperature": temperature,
            "num_ctx": num_ctx,
            "num_predict": max_tokens,
        },
    }

    if schema is not None:
        payload["format"] = schema

    return _ollama_request("/api/chat", payload)["message"]["content"]

def create_groq_client():
    api_key = os.getenv("GROQ_API_KEY")

    if not api_key:
        raise ValueError(
            "Your GROQ key is not found in the .env file, check it."
            )

    return Groq(api_key=api_key)

def get_model_name() -> str:
    model_name = os.getenv("GROQ_MODEL")

    if not model_name:
        raise ValueError(
            "Groq model was not found, check the .env file"
        )

    return model_name

def _gemini_generate(
    prompt: str,
    system_prompt: str | None = None,
    schema: dict | None = None,
) -> str:
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise GeminiError("GEMINI_API_KEY is not set.")

    # Thinking tokens count against maxOutputTokens, so leave headroom.
    config = {
        "maxOutputTokens": 8192,
        "thinkingConfig": {"thinkingLevel": "low"},
    }
    if schema is not None:
        config["responseMimeType"] = "application/json"
        config["responseJsonSchema"] = schema

    payload = {
        "contents": [{"role": "user", "parts": [{"text": prompt}]}],
        "generationConfig": config,
    }
    if system_prompt:
        payload["systemInstruction"] = {"parts": [{"text": system_prompt}]}

    base = os.getenv("GEMINI_URL", GEMINI_DEFAULT_URL)
    request = urllib.request.Request(
        f"{base}/models/{get_active_model()}:generateContent",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json", "x-goog-api-key": api_key},
    )

    try:
        with urllib.request.urlopen(request, timeout=300) as response:
            data = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as error:
        detail = error.read().decode("utf-8", errors="replace")[:1500]
        raise GeminiError(
            f"Gemini HTTP {error.code}: {detail}", status_code=error.code
        ) from error
    except OSError as error:
        raise GeminiError(f"Gemini request failed: {error}") from error

    candidate = (data.get("candidates") or [{}])[0]
    parts = candidate.get("content", {}).get("parts", [])
    text = "".join(p.get("text", "") for p in parts if not p.get("thought"))

    if not text:
        raise ValueError(
            f"Gemini returned no text ({candidate.get('finishReason')})."
        )

    return text


def check_gemini() -> None:
    """One tiny call, so a bad key or model name fails before the run."""
    _gemini_generate(
        "Return ok set to true.",
        schema={
            "type": "object",
            "properties": {"ok": {"type": "boolean"}},
            "required": ["ok"],
        },
    )


def generate_response(prompt: str) -> str:
    if get_provider() == "gemini":
        return _gemini_generate(prompt)

    if get_provider() == "ollama":
        return _ollama_chat(
            [{"role": "user", "content": prompt}],
            temperature=0.2,
            max_tokens=1200,
        )

    client = create_groq_client()
    model_name = get_model_name()

    response = client.chat.completions.create(
        model=model_name,
        messages=[
            {
                "role": "user",
                "content": prompt,
            }
        ],
        temperature=0.2,
        max_completion_tokens=1200,
    )

    return response.choices[0].message.content


import json


def generate_structured_response(
    system_prompt: str,
    user_prompt: str,
    schema: dict,
) -> dict:

    if get_provider() == "gemini":
        return json.loads(_gemini_generate(user_prompt, system_prompt, schema))

    if get_provider() == "ollama":
        content = _ollama_chat(
            [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            temperature=0.1,
            max_tokens=2000,
            schema=schema,
        )

        if not content:
            raise ValueError("Ollama returned an empty response.")

        return json.loads(content)

    client = create_groq_client()
    model_name = get_model_name()

    response = client.chat.completions.create(
        model=model_name,
        messages=[
            {
                "role": "system",
                "content": system_prompt,
            },
            {
                "role": "user",
                "content": user_prompt,
            },
        ],
        temperature=0.1,
        max_completion_tokens=2000,
        reasoning_effort="low",
        response_format={
            "type": "json_schema",
            "json_schema": {
                "name": "retrieval_quality_assessment",
                "strict": True,
                "schema": schema,
            },
        },
    )

    content = response.choices[0].message.content

    if not content:
        raise ValueError("Groq returned an empty response.")

    return json.loads(content)