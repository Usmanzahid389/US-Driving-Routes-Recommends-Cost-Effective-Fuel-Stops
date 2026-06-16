# Fuel Route Optimizer API

Django REST API that plans US driving routes and recommends cost-effective fuel stops using real truck-stop prices from `fuel-prices-for-be-assessment.csv`.

## Features

- Start/finish locations anywhere in the USA
- Route geometry (GeoJSON) for map rendering
- Greedy fuel-stop optimization using 8,000+ truck-stop prices
- 500-mile vehicle range and 10 MPG fuel efficiency
- Fast responses with only 3 external API calls per request

## Quick Start

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver
```

Server: `http://127.0.0.1:8000`

## API

**Endpoint:** `POST /api/route/` or `GET /api/route/?start=...&finish=...`

**Request body:**

```json
{
  "start": "New York, NY",
  "finish": "Los Angeles, CA",
  "include_geometry": true
}
```

**Example:**

```bash
curl -X POST http://127.0.0.1:8000/api/route/ \
  -H "Content-Type: application/json" \
  -d '{"start": "Chicago, IL", "finish": "Denver, CO"}'
```

**Response highlights:**

- `route.geometry` — GeoJSON `LineString` for map display
- `fuel_stops` — recommended refueling locations with prices and costs
- `summary.total_fuel_cost_usd` — total fuel spend at 10 MPG
- `summary.total_fuel_gallons` — gallons consumed for the trip

## External APIs (3 calls per request)

| Call | Service | Purpose |
|------|---------|---------|
| 1–2 | [Nominatim](https://nominatim.org/) (parallel) | Geocode start and finish |
| 3 | [OSRM](https://project-osrm.org/) | Driving route + geometry |

Fuel station coordinates are resolved offline from the CSV using `geonamescache` (no per-request geocoding).

## Performance Notes

- In-memory caching for geocoding, route results, and full route-plan responses
- Startup warmup preloads fuel stations in background
- Route points are sampled for fuel optimization on very long trips
- Set `include_geometry=false` when testing latency without map payload

## Fuel Optimization

1. Load deduplicated truck stops from CSV (lowest price per station ID)
2. Match stations to the route corridor (within 50 miles)
3. Greedy algorithm: within reachable range, pick the cheapest station; tie-break by driving farther on cheap fuel
4. Simulate tank levels and compute per-stop and total fuel cost

## Project Structure

```
fuel_route_api/          # Django settings
route_planner/           # API app
  fuel_loader.py         # CSV + offline geocoding
  fuel_optimizer.py      # Fuel stop planning
  geo.py                 # Nominatim geocoding
  routing.py             # OSRM client
  services.py            # Request orchestration
  views.py               # API endpoint
fuel-prices-for-be-assessment.csv
```
