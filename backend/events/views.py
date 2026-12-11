from rest_framework import status
from rest_framework.permissions import BasePermission, IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from events.permissions import IsAdminRole
from events.serializers import AddSeatsSerializer, EventSerializer
from events.services import EventService


class BaseEventAPIView(APIView):
    """Base view providing shared serializer and EventService wiring."""

    serializer_class = EventSerializer
    service_class: type[EventService] = EventService

    def get_service(self) -> EventService:
        """Instantiate the configured event service."""
        return self.service_class()


class EventListCreateView(BaseEventAPIView):
    """Handle listing upcoming events and creating new events."""

    def get_permissions(self) -> list[BasePermission]:
        if self.request.method == "POST":
            return [IsAuthenticated(), IsAdminRole()]
        return [IsAuthenticated()]

    def get(self, request: Request) -> Response:
        """Return all upcoming events."""
        events = self.get_service().list_upcoming_events()
        serializer = self.serializer_class(events, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)

    def post(self, request: Request) -> Response:
        """Create a new event (admin only)."""
        serializer = self.serializer_class(data=request.data)
        serializer.is_valid(raise_exception=True)
        event = self.get_service().create_event(serializer.validated_data)
        return Response(self.serializer_class(event).data, status=status.HTTP_201_CREATED)


class EventSearchView(BaseEventAPIView):
    """Search and filter upcoming events for authenticated users."""

    permission_classes = [IsAuthenticated]

    def get(self, request: Request) -> Response:
        """Return upcoming events matching validated query parameters."""
        events = self.get_service().search_events(request.query_params)
        serializer = self.serializer_class(events, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)


class EventDetailView(BaseEventAPIView):
    """Handle retrieving, updating, and deleting a single event."""

    def get_permissions(self) -> list[BasePermission]:
        if self.request.method in ("PUT", "PATCH", "DELETE"):
            return [IsAuthenticated(), IsAdminRole()]
        return [IsAuthenticated()]

    def get(self, request: Request, pk: int) -> Response:
        """Retrieve a single event by ID."""
        event = self.get_service().get_event(pk)
        return Response(self.serializer_class(event).data, status=status.HTTP_200_OK)

    def _update(self, request: Request, pk: int, *, partial: bool = False) -> Response:
        service = self.get_service()
        event = service.get_event(pk)
        serializer = self.serializer_class(instance=event, data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)
        updated_event = service.update_event(event, serializer.validated_data)
        return Response(self.serializer_class(updated_event).data, status=status.HTTP_200_OK)

    def put(self, request: Request, pk: int) -> Response:
        """Fully update an existing event (admin only)."""
        return self._update(request, pk, partial=False)

    def patch(self, request: Request, pk: int) -> Response:
        """Partially update an existing event (admin only)."""
        return self._update(request, pk, partial=True)

    def delete(self, request: Request, pk: int) -> Response:
        """Delete an existing event (admin only)."""
        service = self.get_service()
        event = service.get_event(pk)
        service.delete_event(event)
        return Response(status=status.HTTP_204_NO_CONTENT)


class EventAddSeatsView(BaseEventAPIView):
    """Add seats to an existing event (admin only)."""

    permission_classes = [IsAuthenticated, IsAdminRole]
    input_serializer_class = AddSeatsSerializer

    def post(self, request: Request, pk: int) -> Response:
        """Atomically increment available seats for the specified event."""
        serializer = self.input_serializer_class(data=request.data)
        serializer.is_valid(raise_exception=True)
        event = self.get_service().add_seats(
            event_id=pk,
            seats=serializer.validated_data["seats"],
        )
        return Response(self.serializer_class(event).data, status=status.HTTP_200_OK)
