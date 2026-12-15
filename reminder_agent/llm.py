from __future__ import annotations

import os
from functools import lru_cache

import anthropic

MODEL = os.environ.get("REMINDER_MODEL", "claude-opus-5-5")
FALLBACK = {"fallbacks": "default", "betas": ["server-side-fallback-2026-07-01"]}


@lru_cache
def client() -> anthropic.Anthropic:
    return anthropic.Anthropic()


def structured(system: str, user: str, schema):
    r = client().beta.messages.parse(
        model=MODEL, max_tokens=4096, system=system,
        messages=[{"role": "user", "content": user}], output_format=schema, **FALLBACK,
    )
    if r.stop_reason == "refusal":
        raise RuntimeError("model refused")
    return r.parsed_output


def text(system: str, user: str) -> str:
    r = client().beta.messages.create(
        model=MODEL, max_tokens=1024, system=system,
        messages=[{"role": "user", "content": user}], **FALLBACK,
    )
    return "".join(b.text for b in r.content if b.type == "text")
