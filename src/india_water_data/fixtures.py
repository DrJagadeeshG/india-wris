"""Known-good test fixtures for endpoint diagnostics.

Each entry is a (geo, sub_geo, agency, days_back) probe known to return data
at the time of writing. WRIS data availability shifts, so these are best-effort.
PRs welcome to expand or correct.
"""

from __future__ import annotations

# dataset-slug -> (geo, sub_geo, agency, days_back_for_window)
TEST_FIXTURES: dict[str, tuple[str, str, str, int]] = {
    # admin hierarchy
    "groundwater-level":     ("Karnataka",   "Bengaluru Urban", "CGWB",   3650),
    "rainfall":              ("Maharashtra", "Pune",            "CWC",    365),
    "river-water-level":     ("Maharashtra", "Pune",            "CWC",    365),
    "river-water-discharge": ("Maharashtra", "Pune",            "CWC",    365),
    "reservoir":             ("Maharashtra", "Pune",            "CWC",    365),
    "temperature":           ("Maharashtra", "Pune",            "CWC",    365),
    "relative-humidity":     ("Maharashtra", "Pune",            "CWC",    365),
    "wind-direction":        ("Maharashtra", "Pune",            "CWC",    365),
    "atmospheric-pressure":  ("Maharashtra", "Pune",            "CWC",    365),
    "solar-radiation":       ("Maharashtra", "Pune",            "CWC",    365),
    "snowfall":              ("Himachal Pradesh", "Shimla",     "IMD",    365),
    "suspended-sediment":    ("Maharashtra", "Pune",            "CWC",    365),
    "evapotranspiration":    ("Maharashtra", "Pune",            "IMD-NHP", 365),
    "soil-moisture":         ("Maharashtra", "Pune",            "IMD-NHP", 365),

    # basin hierarchy
    "rainfall-basin":              ("Krishna", "Bhima",   "CWC", 365),
    "temperature-basin":           ("Krishna", "Bhima",   "CWC", 365),
    "relative-humidity-basin":     ("Krishna", "Bhima",   "CWC", 365),
    "wind-direction-basin":        ("Krishna", "Bhima",   "CWC", 365),
    "snowfall-basin":              ("Indus",   "Jhelum",  "IMD", 365),
    "atmospheric-pressure-basin":  ("Krishna", "Bhima",   "CWC", 365),
    "solar-radiation-basin":       ("Krishna", "Bhima",   "CWC", 365),
    "evapotranspiration-basin":    ("Krishna", "Bhima",   "IMD-NHP", 365),
    "soil-moisture-basin":         ("Krishna", "Bhima",   "IMD-NHP", 365),
    "river-water-level-basin":     ("Krishna", "Bhima",   "CWC", 365),
    "river-water-discharge-basin": ("Krishna", "Bhima",   "CWC", 365),
    "suspended-sediment-basin":    ("Krishna", "Bhima",   "CWC", 365),
    "reservoir-basin":             ("Krishna", "Bhima",   "CWC", 365),
}
