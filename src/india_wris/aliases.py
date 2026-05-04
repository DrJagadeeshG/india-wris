"""Common aliases / pre-rename names for Indian places.

The WRIS API expects post-rename names (Bengaluru not Bangalore, Mumbai not
Bombay). Users almost always type the colloquial / older name. This dict
catches the easy cases without an AI call.

Keys are lowercased; values are the canonical name as the WRIS API accepts.
"""

from __future__ import annotations

# City / district renames
DISTRICT_ALIASES: dict[str, str] = {
    # Karnataka
    "bangalore": "Bengaluru Urban",
    "bangalore urban": "Bengaluru Urban",
    "bangalore rural": "Bengaluru Rural",
    "mysore": "Mysuru",
    "mangalore": "Dakshina Kannada",
    "mangaluru": "Dakshina Kannada",
    "belgaum": "Belagavi",
    "gulbarga": "Kalaburagi",
    "bijapur": "Vijayapura",
    "bellary": "Ballari",
    "chikmagalur": "Chikkamagaluru",
    "chickballapur": "Chikkaballapur",
    "tumkur": "Tumakuru",
    "shimoga": "Shivamogga",
    # Maharashtra
    "bombay": "Mumbai City",
    "mumbai": "Mumbai City",
    "poona": "Pune",
    # Tamil Nadu
    "madras": "Chennai",
    # West Bengal
    "calcutta": "Kolkata",
    # Uttar Pradesh
    "allahabad": "Prayagraj",
    "faizabad": "Ayodhya",
    "banaras": "Varanasi",
    "benares": "Varanasi",
    # Odisha (state was Orissa pre-2011; districts kept names)
    # Kerala
    "trivandrum": "Thiruvananthapuram",
    "calicut": "Kozhikode",
    # Telangana / AP carve-out
    "kadapa": "YSR Kadapa",
}

# State renames
STATE_ALIASES: dict[str, str] = {
    "orissa": "Odisha",
    "uttaranchal": "Uttarakhand",
    "pondicherry": "Puducherry",
    "j&k": "Jammu and Kashmir",
    "jk": "Jammu and Kashmir",
}


def resolve_district_alias(text: str) -> str | None:
    return DISTRICT_ALIASES.get(text.strip().lower())


def resolve_state_alias(text: str) -> str | None:
    return STATE_ALIASES.get(text.strip().lower())
