"""Client LLM minimal untuk text-to-SQL (OpenAI-compatible)."""
import json

import httpx

from app.config import settings


class LLMError(RuntimeError):
    pass


def _parse_content(body: str) -> str:
    """9Router bisa mengirim beberapa objek JSON berurutan (NDJSON).

    Ambil konten dari chunk terakhir yang punya choices[].message.content.
    """
    body = body.strip()
    content = ""
    # 9Router menempelkan penanda SSE "data: [DONE]" di akhir body JSON.
    if "data: [DONE]" in body:
        body = body.split("data: [DONE]")[0].strip()
    try:
        data = json.loads(body)
        chunks = data if isinstance(data, list) else [data]
    except json.JSONDecodeError:
        chunks = []
        for line in body.splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                chunks.append(json.loads(line))
            except json.JSONDecodeError:
                continue
    for chunk in chunks:
        try:
            piece = chunk["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError):
            continue
        if piece:
            content = piece
    if not content:
        raise LLMError("Format respons LLM tidak dikenali")
    return content


def generate_sql(prompt: str) -> str:
    if not settings.llm_base_url or not settings.llm_api_key:
        raise LLMError("LLM belum dikonfigurasi (LLM_BASE_URL / LLM_API_KEY)")
    payload = {
        "model": settings.llm_model,
        "messages": [
            {"role": "system", "content": "Kamu generator SQL. Balas hanya SQL."},
            {"role": "user", "content": prompt},
        ],
        "temperature": 0,
        "max_tokens": 300,
    }
    headers = {"Authorization": f"Bearer {settings.llm_api_key}"}
    with httpx.Client(timeout=90) as client:
        r = client.post(f"{settings.llm_base_url.rstrip('/')}/chat/completions",
                        json=payload, headers=headers)
    if r.status_code >= 400:
        raise LLMError(f"LLM error {r.status_code}: {r.text[:200]}")
    return _parse_content(r.text)
