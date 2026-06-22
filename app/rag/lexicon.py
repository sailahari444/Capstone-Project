"""Query normalization using domain_lexicon.json.

Expected (flexible) JSON shape — any of these are handled:
  {"aliases": {"sev1": "Sev-1", "p1": "Sev-1", "ack": "acknowledgement"}}
  {"sev1": "Sev-1", "p1": "Sev-1"}                         # flat map
  {"Sev-1": ["sev1", "p1", "s1"]}                          # canonical -> variants

We build a single alias -> canonical lookup from whatever shape is provided.
"""
import json
import os
import re
from functools import lru_cache

from app.config import settings

# Sensible defaults so the app works even before the file is provided.
_DEFAULTS = {
    "sev1": "Sev-1", "p1": "Sev-1", "s1": "Sev-1",
    "sev2": "Sev-2", "p2": "Sev-2",
    "sev3": "Sev-3", "p3": "Sev-3",
    "ack": "acknowledgement", "sla": "service level agreement",
}


@lru_cache(maxsize=1)
def _alias_map() -> dict[str, str]:
    path = os.path.join(settings.data_dir, "domain_lexicon.json")
    alias_map: dict[str, str] = dict(_DEFAULTS)
    if not os.path.exists(path):
        return alias_map
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
    except (json.JSONDecodeError, OSError):
        return alias_map

    if isinstance(data, dict) and "aliases" in data and isinstance(data["aliases"], dict):
        data = data["aliases"]

    if isinstance(data, dict):
        for k, v in data.items():
            if isinstance(v, str):
                alias_map[k.lower()] = v  # alias -> canonical
            elif isinstance(v, list):
                for variant in v:  # canonical -> [variants]
                    alias_map[str(variant).lower()] = k
    return alias_map


def normalize(query: str) -> str:
    """Replace known aliases (whole words, case-insensitive) with canonical forms."""
    amap = _alias_map()
    out = query
    for alias, canonical in sorted(amap.items(), key=lambda kv: -len(kv[0])):
        out = re.sub(rf"\b{re.escape(alias)}\b", canonical, out, flags=re.IGNORECASE)
    return out
