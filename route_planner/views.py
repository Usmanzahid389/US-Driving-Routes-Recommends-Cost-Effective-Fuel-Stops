from rest_framework import status
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from .serializers import RouteRequestSerializer
from .services import build_route_plan


class RouteView(APIView):
    """Plan a US driving route with cost-effective fuel stops."""

    def _build_response(self, payload: dict) -> Response:
        serializer = RouteRequestSerializer(data=payload)
        serializer.is_valid(raise_exception=True)
        try:
            result = build_route_plan(
                serializer.validated_data["start"],
                serializer.validated_data["finish"],
                serializer.validated_data["include_geometry"],
            )
        except ValueError as exc:
            return Response({"error": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        except Exception as exc:
            return Response(
                {"error": f"Route planning failed: {exc}"},
                status=status.HTTP_502_BAD_GATEWAY,
            )
        return Response(result)

    def post(self, request: Request) -> Response:
        return self._build_response(dict(request.data))

    def get(self, request: Request) -> Response:
        return self._build_response(request.query_params.dict())
