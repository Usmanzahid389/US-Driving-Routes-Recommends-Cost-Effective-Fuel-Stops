"""OSRM routing client."""

from __future__ import annotations

from dataclasses import dataclass

import requests

from .geo import Coordinates, haversine_miles

OSRM_BASE_URL = "https://router.project-osrm.org/route/v1/driving"


@dataclass(frozen=True)
class RoutePoint:
    lat: float 
    lon: float
    distance_miles: float


@dataclass(frozen=True)
class RouteResult:
    geometry: dict
    total_distance_miles: float
    duration_seconds: float
    points: tuple[RoutePoint, ...]


def get_route(start: Coordinates, finish: Coordinates) -> RouteResult:
    """Fetch driving route from OSRM (single external API call)."""
    coordinates = f"{start.lon},{start.lat};{finish.lon},{finish.lat}"
    url = f"{OSRM_BASE_URL}/{coordinates}"
    params = {"overview": "full", "geometries": "geojson", "steps": "false"}
    response = requests.get(url, params=params, timeout=30)
    response.raise_for_status()
    payload = response.json()
    if payload.get("code") != "Ok" or not payload.get("routes"):
        message = payload.get("message", "Unable to calculate route")
        raise ValueError(message)

    route = payload["routes"][0]
    coords = route["geometry"]["coordinates"]
    points: list[RoutePoint] = []
    cumulative = 0.0
    for index, (lon, lat) in enumerate(coords):
        if index > 0:
            prev = points[-1]
            cumulative += haversine_miles(prev.lat, prev.lon, lat, lon)
        points.append(RoutePoint(lat=lat, lon=lon, distance_miles=cumulative))

    return RouteResult(
        geometry=route["geometry"],
        total_distance_miles=route["distance"] / 1609.344,
        duration_seconds=route["duration"],
        points=tuple(points),
    )
