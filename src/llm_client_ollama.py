"""This is the module for the OLLAMA client."""

import os
import json
import urllib.request

from dotenv import load_dotenv
from groq import Groq

load_dotenv()

# Set LLM_PROVIDER=ollama in .env to run locally. The default stays Groq.
OLLAMA_DEFAULT_URL = "http://localhost:11434"
OLLAMA_DEFAULT_MODEL = "llama3.1:8b"
OLLAMA_DEFAULT_NUM_CTX = 16384


class OllamaError(RuntimeError):
    """Ollama could not serve the request."""

    def __init__(self, message: str, status_code: int | None = None):
        super().__init__(message)
        self.status_code = status_code


def get_provider() -> str:
    provider = os.getenv("LLM_PROVIDER", "groq").strip().lower()

    if provider not in ("groq", "ollama"):
        raise ValueError("LLM_PROVIDER must be 'groq' or 'ollama'.")

    return provider


def get_active_model() -> str | None:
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

def generate_response(prompt: str) -> str:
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

    if get_provider() == "ollama":
        content = _ollama_chat(
            [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            temperature=0.1,
            max_tokens=3000,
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
        max_completion_tokens=3000,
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