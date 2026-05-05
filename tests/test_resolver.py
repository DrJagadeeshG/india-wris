"""Resolver tests — fast path only (no live AI calls)."""

from india_water_data.aliases import resolve_district_alias, resolve_state_alias
from india_water_data.resolver import _detect_dataset, _detect_state, resolve


def test_alias_district_bangalore_to_bengaluru():
    assert resolve_district_alias("Bangalore") == "Bengaluru Urban"
    assert resolve_district_alias("BOMBAY") == "Mumbai City"
    assert resolve_district_alias("Mysore") == "Mysuru"


def test_alias_state_orissa_to_odisha():
    assert resolve_state_alias("Orissa") == "Odisha"
    assert resolve_state_alias("J&K") == "Jammu and Kashmir"


def test_detect_dataset_keyword():
    assert _detect_dataset("groundwater levels in Karnataka").slug == "groundwater-level"
    assert _detect_dataset("rainfall in Pune").slug == "rainfall"
    assert _detect_dataset("reservoir storage").slug == "reservoir"


def test_detect_dataset_basin_bias():
    # mentioning "basin" should pick the basin variant
    ds = _detect_dataset("rainfall in Krishna basin tributary Bhima")
    assert ds.slug == "rainfall-basin"


def test_detect_state():
    assert _detect_state("rainfall in Karnataka") == "Karnataka"
    assert _detect_state("data for andhra pradesh") == "Andhra Pradesh"


def test_resolve_fast_path_no_ai():
    rq = resolve("groundwater data for Bangalore", use_ai=False)
    assert rq.dataset_slug == "groundwater-level"
    assert rq.geo == "Karnataka"
    assert rq.sub_geo == "Bengaluru Urban"
    assert rq.hierarchy == "admin"


def test_resolve_basin_fast_path():
    rq = resolve("rainfall in Krishna basin", use_ai=False)
    assert rq.dataset_slug == "rainfall-basin"
    assert rq.hierarchy == "basin"
    assert rq.geo == "Krishna"
