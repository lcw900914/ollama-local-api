"""
Ollama Local AI — Python Skill
Compatible with: LangChain, AutoGPT, CrewAI, and any OpenAI-SDK agent.
"""

import base64
import json
import requests
from typing import Optional

BASE_URL = "http://192.168.11.159:11434"
DEFAULT_MODEL = "qwen3-4b-fast"
VISION_MODEL = "qwen3-vl:4b"


def chat(prompt: str, think: bool = False, model: str = DEFAULT_MODEL) -> dict:
    """
    Send a text message to the local AI.

    Args:
        prompt: The message to send.
        think:  Enable Think mode (step-by-step reasoning).
        model:  Model name. Default: qwen3-4b-fast.

    Returns:
        dict with keys:
            - content  (str): Final answer.
            - reasoning (str): Thinking process (empty if think=False).
    """
    final_prompt = f"/think {prompt}" if think else prompt
    response = requests.post(
        f"{BASE_URL}/v1/chat/completions",
        json={
            "model": model,
            "messages": [{"role": "user", "content": final_prompt}],
            "stream": False,
        },
        timeout=120,
    )
    response.raise_for_status()
    message = response.json()["choices"][0]["message"]
    return {
        "content": message.get("content", ""),
        "reasoning": message.get("reasoning", ""),
    }


def vision_chat(
    image_path: Optional[str] = None,
    image_base64: Optional[str] = None,
    prompt: str = "Describe this image.",
    think: bool = False,
) -> dict:
    """
    Send an image + text to the local vision AI (qwen3-vl:4b).

    Args:
        image_path:   Path to a local image file (JPEG/PNG).
        image_base64: Base64-encoded image string (alternative to image_path).
        prompt:       Question or instruction about the image.
        think:        Enable Think mode for deeper analysis.

    Returns:
        dict with keys:
            - content  (str): Final answer.
            - reasoning (str): Thinking process (empty if think=False).
    """
    if image_path:
        with open(image_path, "rb") as f:
            image_base64 = base64.b64encode(f.read()).decode("utf-8")

    if not image_base64:
        raise ValueError("Either image_path or image_base64 must be provided.")

    final_prompt = f"/think {prompt}" if think else prompt
    content = [
        {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{image_base64}"}},
        {"type": "text", "text": final_prompt},
    ]

    response = requests.post(
        f"{BASE_URL}/v1/chat/completions",
        json={
            "model": VISION_MODEL,
            "messages": [{"role": "user", "content": content}],
            "stream": False,
        },
        timeout=120,
    )
    response.raise_for_status()
    message = response.json()["choices"][0]["message"]
    return {
        "content": message.get("content", ""),
        "reasoning": message.get("reasoning", ""),
    }


def chat_stream(prompt: str, think: bool = False, model: str = DEFAULT_MODEL):
    """
    Stream a response from the local AI.
    Yields dicts with 'type' ('thinking' or 'content') and 'text'.

    Usage:
        for chunk in chat_stream("Explain AI", think=True):
            if chunk["type"] == "thinking":
                print("[think]", chunk["text"], end="", flush=True)
            else:
                print(chunk["text"], end="", flush=True)
    """
    final_prompt = f"/think {prompt}" if think else prompt
    response = requests.post(
        f"{BASE_URL}/v1/chat/completions",
        json={
            "model": model,
            "messages": [{"role": "user", "content": final_prompt}],
            "stream": True,
        },
        stream=True,
        timeout=300,
    )
    response.raise_for_status()

    for line in response.iter_lines():
        if not line:
            continue
        line = line.decode("utf-8")
        if not line.startswith("data: ") or line == "data: [DONE]":
            continue
        try:
            chunk = json.loads(line[6:])
            delta = chunk["choices"][0]["delta"]
            if delta.get("reasoning"):
                yield {"type": "thinking", "text": delta["reasoning"]}
            if delta.get("content"):
                yield {"type": "content", "text": delta["content"]}
        except (json.JSONDecodeError, KeyError):
            continue


def list_models() -> list[str]:
    """Return a list of available model names."""
    response = requests.get(f"{BASE_URL}/api/tags", timeout=10)
    response.raise_for_status()
    return [m["name"] for m in response.json().get("models", [])]


def health_check() -> bool:
    """Return True if the Ollama server is reachable."""
    try:
        return requests.get(f"{BASE_URL}/", timeout=5).status_code == 200
    except requests.RequestException:
        return False


# ---------------------------------------------------------------------------
# LangChain Tool wrappers
# ---------------------------------------------------------------------------
try:
    from langchain.tools import tool

    @tool
    def langchain_chat(prompt: str) -> str:
        """Call local Qwen3 AI with Think mode for reasoning tasks."""
        result = chat(prompt, think=True)
        return result["content"]

    @tool
    def langchain_vision(image_path: str, prompt: str) -> str:
        """Analyze an image using local Qwen3-VL vision AI."""
        result = vision_chat(image_path=image_path, prompt=prompt, think=True)
        return result["content"]

except ImportError:
    pass  # LangChain not installed — tools skipped


# ---------------------------------------------------------------------------
# Quick test
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    print("Health:", health_check())
    print("Models:", list_models())
    print("\n--- Chat (Think mode) ---")
    for chunk in chat_stream("What is 1+1? Be brief.", think=True):
        prefix = "[think] " if chunk["type"] == "thinking" else "[reply] "
        print(prefix + chunk["text"], end="", flush=True)
    print()
