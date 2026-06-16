from rest_framework import status
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from .serializers import RouteRequestSerializer
from .services import build_route_plan


class RouteView(APIView):
    """Plan a US driving route with cost-effective fuel stops."""

    def post(self, request: Request) -> Response:
        serializer = RouteRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            result = build_route_plan(
                serializer.validated_data["start"],
                serializer.validated_data["finish"],
            )
        except ValueError as exc:
            return Response({"error": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        except Exception as exc:
            return Response(
                {"error": f"Route planning failed: {exc}"},
                status=status.HTTP_502_BAD_GATEWAY,
            )
        return Response(result)

    def get(self, request: Request) -> Response:
        serializer = RouteRequestSerializer(data=request.query_params)
        serializer.is_valid(raise_exception=True)
        try:
            result = build_route_plan(
                serializer.validated_data["start"],
                serializer.validated_data["finish"],
            )
        except ValueError as exc:
            return Response({"error": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        except Exception as exc:
            return Response(
                {"error": f"Route planning failed: {exc}"},
                status=status.HTTP_502_BAD_GATEWAY,
            )
        return Response(result)
