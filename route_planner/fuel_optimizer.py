"""Greedy fuel-stop optimizer along a route."""

from __future__ import annotations

from dataclasses import dataclass

from django.conf import settings

from .fuel_loader import FuelStation
from .geo import haversine_miles
from .routing import RoutePoint

 
@dataclass(frozen=True)
class FuelStopPlan:
    stop_number: int
    station: FuelStation
    distance_from_start_miles: float
    gallons_to_refuel: float
    cost_at_stop: float


@dataclass(frozen=True)
class FuelPlan:
    stops: tuple[FuelStopPlan, ...]
    total_fuel_gallons: float
    total_fuel_cost_usd: float


def _station_route_position(station: FuelStation, route_points: tuple[RoutePoint, ...]) -> tuple[float, float] | None:
    """Return cumulative route miles and lateral detour miles for a station."""
    max_detour = settings.MAX_STATION_DETOUR_MILES
    best_distance = float("inf")
    best_route_miles = None

    for point in route_points:
        detour = haversine_miles(station.lat, station.lon, point.lat, point.lon)
        if detour < best_distance:
            best_distance = detour
            best_route_miles = point.distance_miles

    if best_route_miles is None or best_distance > max_detour:
        return None
    return best_route_miles, best_distance


def _stations_along_route(
    stations: tuple[FuelStation, ...],
    route_points: tuple[RoutePoint, ...],
) -> list[tuple[FuelStation, float]]:
    """Stations near the route with their position in route miles."""
    min_lat = min(point.lat for point in route_points) - 1.5
    max_lat = max(point.lat for point in route_points) + 1.5
    min_lon = min(point.lon for point in route_points) - 1.5
    max_lon = max(point.lon for point in route_points) + 1.5

    candidates: list[tuple[FuelStation, float]] = []
    for station in stations:
        if not (min_lat <= station.lat <= max_lat and min_lon <= station.lon <= max_lon):
            continue
        position = _station_route_position(station, route_points)
        if position is None:
            continue
        route_miles, _ = position
        candidates.append((station, route_miles))
    return candidates


def plan_fuel_stops(
    route_points: tuple[RoutePoint, ...],
    total_distance_miles: float,
    stations: tuple[FuelStation, ...],
) -> FuelPlan:
    vehicle_range = settings.VEHICLE_RANGE_MILES
    mpg = settings.VEHICLE_MPG
    tank_gallons = vehicle_range / mpg
    candidates = _stations_along_route(stations, route_points)

    if not candidates and total_distance_miles > vehicle_range:
        raise ValueError("No fuel stations found near this route.")

    stops: list[FuelStopPlan] = []
    current_mile = 0.0
    fuel_in_tank = tank_gallons
    total_cost = 0.0
    stop_number = 0

    while current_mile + fuel_in_tank * mpg < total_distance_miles - 0.01:
        max_reach = current_mile + fuel_in_tank * mpg
        reachable = [
            (station, route_mile)
            for station, route_mile in candidates
            if current_mile < route_mile <= max_reach
        ]
        if not reachable:
            raise ValueError(
                "No fuel stations found within vehicle range along this route segment."
            )

        min_price = min(station.price for station, _ in reachable)
        cheapest = [
            (station, route_mile)
            for station, route_mile in reachable
            if abs(station.price - min_price) < 0.0001
        ]
        station, route_mile = max(cheapest, key=lambda item: item[1])

        miles_driven = route_mile - current_mile
        fuel_in_tank -= miles_driven / mpg
        gallons_to_refuel = tank_gallons - fuel_in_tank
        cost_at_stop = round(gallons_to_refuel * station.price, 2)
        total_cost += cost_at_stop
        fuel_in_tank = tank_gallons

        stop_number += 1
        stops.append(
            FuelStopPlan(
                stop_number=stop_number,
                station=station,
                distance_from_start_miles=round(route_mile, 2),
                gallons_to_refuel=round(gallons_to_refuel, 2),
                cost_at_stop=cost_at_stop,
            )
        )
        current_mile = route_mile

    total_gallons = total_distance_miles / mpg
    if not stops:
        avg_price = min(station.price for station, _ in candidates) if candidates else 3.5
        total_cost = round(total_gallons * avg_price, 2)

    return FuelPlan(
        stops=tuple(stops),
        total_fuel_gallons=round(total_gallons, 2),
        total_fuel_cost_usd=round(total_cost, 2),
    )
