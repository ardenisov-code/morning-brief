"""Bounded editorial calls shared by the two personal briefings."""
import json
import os

import requests


def edit_json(instructions, data, limit):
    key = os.getenv("DEEPSEEK_API_KEY")
    if not key:
        raise RuntimeError("DEEPSEEK_API_KEY missing")
    response = requests.post(
        "https://api.deepseek.com/v1/chat/completions",
        headers={"Authorization": f"Bearer {key}"},
        json={
            "model": "deepseek-flash",
            "thinking": {"type": "disabled"},
            "response_format": {"type": "json_object"},
            "messages": [
                {"role": "system", "content": instructions},
                {"role": "user", "content": json.dumps(data, ensure_ascii=False)},
            ],
            "max_tokens": limit,
        },
        timeout=(10, 90),
    )
    response.raise_for_status()
    payload = json.loads(response.json()["choices"][0]["message"]["content"])
    if not isinstance(payload, dict):
        raise ValueError("Empty editorial result")
    return payload


EDITOR_ERRORS = (requests.RequestException, RuntimeError, ValueError, TypeError, KeyError, IndexError)
