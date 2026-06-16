from threading import Thread

from django.apps import AppConfig


class RoutePlannerConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "route_planner"

    def ready(self) -> None:
        # Warm CSV cache in background so first request avoids cold-load penalty.
        def warm_cache() -> None:
            from .fuel_loader import load_fuel_stations

            load_fuel_stations()

        Thread(target=warm_cache, daemon=True).start()
