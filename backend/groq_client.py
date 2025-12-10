from __future__ import annotations

import os
from typing import List

from dotenv import load_dotenv
from groq import Groq


load_dotenv()


def get_client() -> Groq:
    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        raise RuntimeError("GROQ_API_KEY is not set. Add it to your environment or .env")
    return Groq(api_key=api_key)


def build_chat_completion(
    messages: List[dict], model: str = "llama3-8b-8192", temperature: float = 0.2
) -> str:
    client = get_client()
    completion = client.chat.completions.create(
        model=model, messages=messages, temperature=temperature
    )
    return completion.choices[0].message.content

