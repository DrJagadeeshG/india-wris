"""Basin / tributary seed data for the basin-hierarchy endpoints.

Stub: lists India's major river basins. Tributary lists are empty — users
must currently pass --tributary explicitly. Community contributions welcome.
"""

from __future__ import annotations

MAJOR_BASINS: list[str] = [
    "Indus",
    "Ganga",
    "Brahmaputra",
    "Barak",
    "Godavari",
    "Krishna",
    "Cauvery",
    "Mahanadi",
    "Narmada",
    "Tapi",
    "Pennar",
    "Sabarmati",
    "Mahi",
    "Subarnarekha",
    "Brahmani-Baitarani",
    "West Flowing Rivers from Tapi to Tadri",
    "West Flowing Rivers from Tadri to Kanyakumari",
    "East Flowing Rivers between Mahanadi and Pennar",
    "East Flowing Rivers between Pennar and Kanyakumari",
    "Area of Inland Drainage in Rajasthan Desert",
    "Minor Rivers Draining into Myanmar (Burma) and Bangladesh",
]

TRIBUTARIES: dict[str, list[str]] = {}


def tributaries_for(basin: str) -> list[str]:
    return TRIBUTARIES.get(basin, [])
