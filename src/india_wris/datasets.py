"""Dataset registry — every WRIS endpoint as a Dataset object.

14 admin-hierarchy endpoints (state + district)
13 basin-hierarchy endpoints (basin + tributary, no groundwater)
= 27 total endpoints, all sharing the same POST envelope.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

Hierarchy = Literal["admin", "basin"]


@dataclass(frozen=True)
class Dataset:
    slug: str               # CLI / API identifier, e.g. "groundwater-level"
    name: str               # Human-readable, e.g. "Ground Water Level"
    path: str               # WRIS endpoint path, e.g. "/Dataset/Ground Water Level"
    hierarchy: Hierarchy
    default_agencies: tuple[str, ...]

    @property
    def geo_field(self) -> str:
        return "stateName" if self.hierarchy == "admin" else "basinName"

    @property
    def sub_geo_field(self) -> str:
        return "districtName" if self.hierarchy == "admin" else "tributaryName"


# NOTE: path suffixes here are *exact* WRIS endpoint segments — including
# trailing spaces and inconsistent capitalization. Verified against
# https://indiawris.gov.in/v3/api-docs. Do not "tidy" these strings.
_ADMIN_PARAMS: list[tuple[str, str, str, tuple[str, ...]]] = [
    # (slug, name, path-suffix, default agencies)
    ("groundwater-level",     "Ground Water Level",   "Ground Water Level",     ("CGWB",)),
    ("rainfall",              "Rainfall",             "RainFall",               ("CWC", "IMD")),
    ("temperature",           "Temperature",          "Temperature",            ("CWC", "IMD")),
    ("relative-humidity",     "Relative Humidity",    "Relative Humidity",      ("CWC", "IMD")),
    ("wind-direction",        "Wind Direction",       "Wind Direction",         ("CWC", "IMD")),
    ("snowfall",              "Snowfall",             "SnowFall",               ("CWC", "IMD")),
    ("atmospheric-pressure",  "Atmospheric Pressure", "Atmospheric Pressure",   ("CWC", "IMD")),
    ("solar-radiation",       "Solar Radiation",      "Solar Radiation",        ("CWC", "IMD")),
    ("evapotranspiration",    "Evapo-Transpiration",  "Evapo Transpiration",    ("IMD-NHP",)),
    ("soil-moisture",         "Soil Moisture",        "Soil Moisture",          ("IMD-NHP",)),
    ("river-water-level",     "River Water Level",    "River Water Level",      ("CWC",)),
    ("river-water-discharge", "River Water Discharge","River Water Discharge",  ("CWC",)),
    ("suspended-sediment",    "Suspended Sediment",   "Suspended Sediment ",    ("CWC",)),  # trailing space is real
    ("reservoir",             "Reservoir",            "Reservoir",              ("CWC",)),
]

# Basin hierarchy = same parameters minus Ground Water Level, with two path quirks:
# - "River Water Level" -> "River WaterLevel" (no space)  [admin uses the spaced form]
# - "Suspended Sediment " keeps its trailing space
_BASIN_PATH_OVERRIDES: dict[str, str] = {
    "river-water-level": "River WaterLevel",
}

_BASIN_PARAMS = [p for p in _ADMIN_PARAMS if p[0] != "groundwater-level"]


def _build_registry() -> dict[str, Dataset]:
    out: dict[str, Dataset] = {}
    for slug, name, suffix, agencies in _ADMIN_PARAMS:
        out[slug] = Dataset(
            slug=slug,
            name=name,
            path=f"/Dataset/{suffix}",
            hierarchy="admin",
            default_agencies=agencies,
        )
    for slug, name, suffix, agencies in _BASIN_PARAMS:
        basin_slug = f"{slug}-basin"
        basin_suffix = _BASIN_PATH_OVERRIDES.get(slug, suffix)
        out[basin_slug] = Dataset(
            slug=basin_slug,
            name=f"{name} (Basin)",
            path=f"/Dataset/Basin/{basin_suffix}",
            hierarchy="basin",
            default_agencies=agencies,
        )
    return out


DATASETS: dict[str, Dataset] = _build_registry()


def get_dataset(slug: str) -> Dataset:
    try:
        return DATASETS[slug]
    except KeyError:
        raise KeyError(
            f"Unknown dataset '{slug}'. Run `wris list-datasets` to see available slugs."
        ) from None


def list_datasets(hierarchy: Hierarchy | None = None) -> list[Dataset]:
    items = list(DATASETS.values())
    if hierarchy:
        items = [d for d in items if d.hierarchy == hierarchy]
    return items
