import requests
import json
import os
from typing import Optional
from rag.prompt_builder import build_prompt

OLLAMA_URL = os.getenv("OLLAMA_URL", "http://127.0.0.1:11434/api/generate")
MODEL = os.getenv("OLLAMA_MODEL", "mistral")


def stream_llm_answer(question: str, provisions: list, intent_type: Optional[str] = None):
    prompt = build_prompt(question, provisions, intent_type=intent_type)

    try:
        with requests.post(
            OLLAMA_URL,
            json={
                "model": MODEL,
                "prompt": prompt,
                "stream": True,
                "options": {
                    "temperature": 0.0,
                    "top_p": 0.8
                }
            },
            stream=True,
            timeout=120
        ) as response:

            response.raise_for_status()

            for line in response.iter_lines(decode_unicode=True):
                if not line:
                    continue

                try:
                    data = json.loads(line)
                except json.JSONDecodeError:
                    continue

                if data.get("done"):
                    yield "[DONE]"
                    break

                token = data.get("response")
                if token:
                    yield token

    except Exception as e:
        yield "\n[AI service unavailable]\n"
        yield "[DONE]"
