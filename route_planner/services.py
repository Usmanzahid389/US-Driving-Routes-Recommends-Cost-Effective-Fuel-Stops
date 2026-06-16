"""Orchestrates geocoding, routing, and fuel optimization."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
from copy import deepcopy

from django.conf import settings

from .fuel_loader import load_fuel_stations
from .fuel_optimizer import plan_fuel_stops
from .geo import geocode_us_location
from .routing import get_route


def _sample_route_points(route_points: tuple, total_distance_miles: float) -> tuple:
    if not route_points:
        return route_points
    if total_distance_miles <= 700:
        return route_points
    stride = max(1, getattr(settings, "ROUTE_OPTIMIZATION_POINT_STRIDE", 8))
    sampled = route_points[::stride]
    if sampled[-1] != route_points[-1]:
        sampled = sampled + (route_points[-1],)
    return sampled


def build_route_plan(start_location: str, finish_location: str, include_geometry: bool = True) -> dict:
    normalized_start = " ".join(start_location.strip().split())
    normalized_finish = " ".join(finish_location.strip().split())
    result = deepcopy(_cached_route_plan(normalized_start, normalized_finish))
    if not include_geometry:
        result["route"]["geometry"] = None
    return result


@lru_cache(maxsize=256)
def _cached_route_plan(start_location: str, finish_location: str) -> dict:
    with ThreadPoolExecutor(max_workers=2) as executor:
        start_future = executor.submit(geocode_us_location, start_location)
        finish_future = executor.submit(geocode_us_location, finish_location)
        start = start_future.result()
        finish = finish_future.result()

    route = get_route(start, finish)
    stations = load_fuel_stations()
    optimization_points = _sample_route_points(route.points, route.total_distance_miles)
    fuel_plan = plan_fuel_stops(optimization_points, route.total_distance_miles, stations)

    return {
        "start": {
            "input": start_location,
            "name": start.display_name,
            "coordinates": {"lat": start.lat, "lon": start.lon},
        },
        "finish": {
            "input": finish_location,
            "name": finish.display_name,
            "coordinates": {"lat": finish.lat, "lon": finish.lon},
        },
        "route": {
            "geometry": route.geometry,
            "distance_miles": round(route.total_distance_miles, 2),
            "duration_seconds": round(route.duration_seconds, 1),
        },
        "fuel_stops": [
            {
                "stop_number": stop.stop_number,
                "station_id": stop.station.station_id,
                "name": stop.station.name,
                "address": stop.station.address,
                "city": stop.station.city,
                "state": stop.station.state,
                "coordinates": {"lat": stop.station.lat, "lon": stop.station.lon},
                "fuel_price_per_gallon": round(stop.station.price, 4),
                "distance_from_start_miles": stop.distance_from_start_miles,
                "gallons_to_refuel": stop.gallons_to_refuel,
                "cost_at_stop": stop.cost_at_stop,
            }
            for stop in fuel_plan.stops
        ],
        "summary": {
            "total_distance_miles": round(route.total_distance_miles, 2),
            "total_fuel_gallons": fuel_plan.total_fuel_gallons,
            "total_fuel_cost_usd": fuel_plan.total_fuel_cost_usd,
            "vehicle_mpg": settings.VEHICLE_MPG,
            "vehicle_range_miles": settings.VEHICLE_RANGE_MILES,
            "external_api_calls": 3,
        },
    }
