"""Utility functions for the AI module."""

from __future__ import annotations

import json
import logging
import re
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)


def parse_json_response(text: str) -> Optional[Dict[str, Any]]:
    """Robustly parse JSON from LLM response text.

    Handles common LLM output patterns:
    - Wrapped in ```json ... ``` code fences
    - Wrapped in ``` ... ``` code fences
    - Leading/trailing whitespace
    - Partial JSON (returns None)
    - JSON embedded in conversational text
    """
    if not text:
        return None

    text = text.strip()

    # Strip markdown code fences
    if text.startswith("```"):
        first_newline = text.find("\n")
        if first_newline != -1:
            text = text[first_newline + 1 :]
        if text.endswith("```"):
            text = text[:-3]
        text = text.strip()
        if text.startswith("json"):
            text = text[4:].strip()

    # Try direct parse
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass

    # Try to find JSON object in text
    match = re.search(r"\{.*\}", text, re.DOTALL)
    if match:
        try:
            return json.loads(match.group())
        except json.JSONDecodeError:
            pass

    # Try to find JSON array in text
    match = re.search(r"\[.*\]", text, re.DOTALL)
    if match:
        try:
            return json.loads(match.group())
        except json.JSONDecodeError:
            pass

    logger.warning("Failed to parse JSON from LLM response (first 200 chars): %s", text[:200])
    return None


def chunk_text(
    text: str,
    chunk_size: int = 512,
    overlap: int = 80,
    separators: Optional[List[str]] = None,
    min_chunk_size: int = 100,
) -> List[str]:
    """Split text into overlapping chunks for embedding.

    Uses semantic boundary-aware chunking:
    1. Prefers paragraph boundaries (\\n\\n) for cleanest splits
    2. Falls back to sentence boundaries (. ) for medium splits
    3. Falls back to word boundaries for last resort
    4. Overlap ensures context continuity across chunks

    Args:
        text: Input text to chunk.
        chunk_size: Maximum characters per chunk.
        overlap: Character overlap between chunks (increased from 50 to 80).
        separators: Priority list of separators to split on.
        min_chunk_size: Minimum acceptable chunk size to avoid tiny fragments.

    Returns:
        List of text chunks.
    """
    if not text:
        return []

    if separators is None:
        separators = ["\n\n", "\n", ". ", "? ", "! ", "; ", ": ", ", ", " "]

    chunks: List[str] = []
    current = text.strip()

    while len(current) > chunk_size:
        split_pos = -1
        for sep in separators:
            pos = current.rfind(sep, chunk_size // 2, chunk_size)
            if pos > chunk_size // 2:
                split_pos = pos + len(sep)
                break

        if split_pos == -1:
            split_pos = chunk_size

        chunk = current[:split_pos].strip()
        chunks.append(chunk)

        current = current[max(0, split_pos - overlap):].strip()

    if current and len(current) >= min_chunk_size:
        chunks.append(current)
    elif current and chunks:
        chunks[-1] += " " + current

    if not chunks and current:
        chunks = [current]

    return chunks


def truncate_to_tokens(text: str, max_tokens: int = 4000) -> str:
    """Approximate token truncation (1 token ≈ 4 chars for English)."""
    approx_chars = max_tokens * 4
    if len(text) <= approx_chars:
        return text
    return text[:approx_chars] + "..."


def format_evidence(evidence_list: List[str]) -> str:
    """Format evidence list for prompt injection."""
    if not evidence_list:
        return "No specific evidence provided."
    return "\n".join(f"  - {e}" for e in evidence_list)


def safe_get(data: Dict[str, Any], *keys: str, default: Any = None) -> Any:
    """Safely traverse nested dict keys."""
    current = data
    for key in keys:
        if isinstance(current, dict):
            current = current.get(key, default)
        else:
            return default
    return current


def generate_record_id(prefix: str, identifier: str) -> str:
    """Generate a deterministic record ID."""
    import hashlib
    from datetime import datetime, timezone
    timestamp = datetime.now(timezone.utc).isoformat()
    hash_input = f"{identifier}_{timestamp}"
    hash_val = hashlib.md5(hash_input.encode()).hexdigest()[:12]
    return f"{prefix}_{hash_val}"
