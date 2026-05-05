"""Free-text → exact WRIS query parameters.

Two-tier strategy:
  1. Fast path  — alias dict + rapidfuzz against canonical states/districts
                 and dataset slugs/names. No AI call needed for clear inputs.
  2. AI fallback — when the fast path can't confidently resolve everything,
                  ask the configured LLM to return structured JSON.

The result is a ResolvedQuery dataclass that maps directly onto the params
`Collector.collect_one()` and the `wris collect` CLI need.
"""

from __future__ import annotations

import logging
import re
from dataclasses import asdict, dataclass
from datetime import datetime
from typing import Literal

from india_water_data.aliases import resolve_district_alias, resolve_state_alias
from india_water_data.basins import MAJOR_BASINS
from india_water_data.datasets import DATASETS, Dataset
from india_water_data.locations import DISTRICTS, STATES_AND_UTS

logger = logging.getLogger(__name__)

Hierarchy = Literal["admin", "basin"]


@dataclass
class ResolvedQuery:
    dataset_slug: str
    hierarchy: Hierarchy
    geo: str            # state name (admin) or basin name (basin)
    sub_geo: str | None # district / tributary
    agency: str | None = None
    start_date: str | None = None
    end_date: str | None = None
    confidence: str = "low"   # high | medium | low
    notes: str = ""

    def to_dict(self) -> dict:
        return asdict(self)


# ----- Fast path helpers --------------------------------------------------

def _normalize(s: str) -> str:
    return re.sub(r"[^a-z0-9 ]+", " ", s.lower()).strip()


def _all_districts() -> list[str]:
    out: list[str] = []
    for ds in DISTRICTS.values():
        out.extend(ds)
    return out


def _fuzzy_pick(text: str, choices: list[str], min_score: int = 85) -> str | None:
    """Best-effort fuzzy match. Returns canonical choice or None.

    Lazy-imports rapidfuzz so the package still imports without [ai] extra
    (we degrade to alias-dict-only matching).
    """
    try:
        from rapidfuzz import fuzz, process
    except ImportError:
        return None
    norm_choices = {c: _normalize(c) for c in choices}
    norm_text = _normalize(text)
    best = process.extractOne(
        norm_text,
        norm_choices,
        scorer=fuzz.WRatio,
    )
    if best and best[1] >= min_score:
        # process.extractOne returns (matched_value, score, matched_key)
        return best[2]
    return None


def _prefer_basin(slug: str, norm: str) -> Dataset:
    """If text mentions basin/tributary and a basin variant exists, return that."""
    if slug.endswith("-basin"):
        return DATASETS[slug]
    if "basin" in norm or "tributary" in norm:
        basin_slug = f"{slug}-basin"
        if basin_slug in DATASETS:
            return DATASETS[basin_slug]
    return DATASETS[slug]


def _detect_dataset(text: str) -> Dataset | None:
    """Match the user's text against dataset slugs and names."""
    norm = _normalize(text)
    # 1. slug match (e.g. user typed "groundwater-level")
    for slug, ds in DATASETS.items():
        if slug in norm or _normalize(ds.name) in norm:
            return _prefer_basin(slug, norm)
    # 2. keyword match
    keyword_map = {
        "groundwater": "groundwater-level",
        "ground water": "groundwater-level",
        "rainfall": "rainfall",
        "rain": "rainfall",
        "reservoir": "reservoir",
        "river discharge": "river-water-discharge",
        "discharge": "river-water-discharge",
        "river level": "river-water-level",
        "river water level": "river-water-level",
        "soil moisture": "soil-moisture",
        "evapotranspiration": "evapotranspiration",
        "et": "evapotranspiration",
        "snowfall": "snowfall",
        "snow": "snowfall",
        "temperature": "temperature",
        "humidity": "relative-humidity",
        "wind": "wind-direction",
        "pressure": "atmospheric-pressure",
        "solar": "solar-radiation",
        "sediment": "suspended-sediment",
    }
    for kw, slug in keyword_map.items():
        if kw in norm:
            return _prefer_basin(slug, norm)
    return None


def _state_for_district(district: str) -> str | None:
    """Reverse lookup: which state contains this district?"""
    for state, ds in DISTRICTS.items():
        if district in ds:
            return state
    return None


def _detect_state(text: str) -> str | None:
    norm = _normalize(text)
    # exact state mention
    for state in STATES_AND_UTS:
        if _normalize(state) in norm:
            return state
    # alias (orissa -> odisha)
    for word in norm.split():
        canon = resolve_state_alias(word)
        if canon:
            return canon
    # fuzzy
    return _fuzzy_pick(text, STATES_AND_UTS)


def _detect_district(text: str, state: str | None = None) -> str | None:
    norm = _normalize(text)
    # alias first (bombay -> mumbai city)
    for token in norm.split():
        canon = resolve_district_alias(token)
        if canon:
            return canon
    # multi-word aliases (e.g. "bangalore urban")
    for alias_phrase in ("bangalore urban", "bangalore rural"):
        if alias_phrase in norm:
            return resolve_district_alias(alias_phrase)
    # canonical district list (limited to selected state if known)
    candidates = DISTRICTS.get(state, []) if state else _all_districts()
    if not candidates:
        return None
    for d in candidates:
        if _normalize(d) in norm:
            return d
    return _fuzzy_pick(text, candidates)


def _detect_basin(text: str) -> str | None:
    norm = _normalize(text)
    for basin in MAJOR_BASINS:
        if _normalize(basin) in norm:
            return basin
    return _fuzzy_pick(text, MAJOR_BASINS)


# ----- Public API ---------------------------------------------------------

def resolve(text: str, *, use_ai: bool = True) -> ResolvedQuery:
    """Resolve a free-text query into structured WRIS parameters.

    If `use_ai=False` or no AI is configured, only the fast path runs and
    confidence may be 'low' for ambiguous inputs.
    """
    ds = _detect_dataset(text)
    is_basin = ds is not None and ds.hierarchy == "basin"

    geo: str | None = None
    sub_geo: str | None = None
    if is_basin:
        geo = _detect_basin(text)
    else:
        geo = _detect_state(text)
        sub_geo = _detect_district(text, geo)
        # If alias gave us a district but no state, infer state from district
        if sub_geo and not geo:
            geo = _state_for_district(sub_geo)

    confidence = "high" if (ds and geo and sub_geo) else "medium" if (ds and geo) else "low"
    notes = ""

    needs_ai = use_ai and (ds is None or geo is None or sub_geo is None)
    if needs_ai:
        try:
            from india_water_data.ai import AIClient  # lazy import
            ai = AIClient()
            payload = _ai_resolve(ai, text)
            ds = ds or DATASETS.get(payload.get("dataset_slug") or "")
            geo = geo or payload.get("state") or payload.get("basin")
            sub_geo = sub_geo or payload.get("district") or payload.get("tributary")
            confidence = payload.get("confidence", confidence)
            notes = payload.get("notes", "")
        except Exception as exc:
            logger.warning("AI fallback failed: %s", exc)
            notes = f"AI fallback failed: {exc}"

    if ds is None:
        raise ValueError(f"Could not determine dataset from: {text!r}")
    if geo is None:
        raise ValueError(f"Could not determine location from: {text!r}")

    return ResolvedQuery(
        dataset_slug=ds.slug,
        hierarchy=ds.hierarchy,
        geo=geo,
        sub_geo=sub_geo,
        confidence=confidence,
        notes=notes,
    )


# ----- AI fallback prompt -------------------------------------------------

_AI_SYSTEM = """You parse natural-language queries about Indian water-resource data into structured JSON for the India-WRIS API.

You must pick from these exact dataset slugs:
{dataset_slugs}

States must be one of (exact spelling):
{states}

Districts must be valid for the chosen state (use Indian post-rename spellings: Bengaluru not Bangalore, Mumbai not Bombay, Mysuru not Mysore, etc.).

Basins must be one of:
{basins}

Return JSON with these keys (omit any you cannot determine):
{{
  "dataset_slug": "<slug>",
  "hierarchy": "admin" | "basin",
  "state": "<state>" | null,
  "district": "<district>" | null,
  "basin": "<basin>" | null,
  "tributary": "<tributary>" | null,
  "agency": "<CWC | CGWB | IMD | IMD-NHP>" | null,
  "start_date": "YYYY-MM-DD" | null,
  "end_date": "YYYY-MM-DD" | null,
  "confidence": "high" | "medium" | "low",
  "notes": "<one short sentence on assumptions>"
}}

Today's date is {today}. Resolve relative dates ("last year", "past 3 months") accordingly.
"""


def _ai_resolve(ai, text: str) -> dict:
    system = _AI_SYSTEM.format(
        dataset_slugs=", ".join(sorted(DATASETS.keys())),
        states=", ".join(STATES_AND_UTS),
        basins=", ".join(MAJOR_BASINS),
        today=datetime.now().strftime("%Y-%m-%d"),
    )
    return ai.json_completion(text, system=system)
