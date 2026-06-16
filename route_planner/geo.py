"""Geocoding and distance utilities."""

from __future__ import annotations

import math
import re
from dataclasses import dataclass
from functools import lru_cache

import requests

EARTH_RADIUS_MILES = 3958.8
NOMINATIM_URL = "https://nominatim.openstreetmap.org/search"
NOMINATIM_HEADERS = {"User-Agent": "FuelRouteOptimizer/1.0 (django-assessment)"}


@dataclass(frozen=True)
class Coordinates:
    lat: float
    lon: float
    display_name: str = ""


def haversine_miles(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2) ** 2
    return 2 * EARTH_RADIUS_MILES * math.asin(math.sqrt(a))


def geocode_us_location(location: str) -> Coordinates:
    """Geocode a US location using Nominatim (OpenStreetMap)."""
    normalized_location = " ".join(location.strip().split())
    return _cached_geocode(normalized_location)


@lru_cache(maxsize=1024)
def _cached_geocode(location: str) -> Coordinates:
    params = {
        "q": location,
        "countrycodes": "us",
        "format": "json",
        "limit": 1,
        "addressdetails": 1,
    }
    response = requests.get(NOMINATIM_URL, params=params, headers=NOMINATIM_HEADERS, timeout=15)
    response.raise_for_status()
    results = response.json()
    if not results:
        raise ValueError(f"Could not geocode location: {location}")
    result = results[0]
    return Coordinates(
        lat=float(result["lat"]),
        lon=float(result["lon"]),
        display_name=result.get("display_name", location),
    )


def normalize_city_name(name: str) -> str:
    return re.sub(r"[^a-z0-9]", "", name.lower())
