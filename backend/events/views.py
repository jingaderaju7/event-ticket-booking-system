from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from events.permissions import IsAdminRole
from events.serializers import EventSerializer
from events.services import EventService


class EventListCreateView(APIView):
    """Handle listing upcoming events and creating new events."""

    serializer_class = EventSerializer
    service_class = EventService

    def get_service(self):
        return self.service_class()

    def get_permissions(self):
        if self.request.method == "POST":
            return [IsAuthenticated(), IsAdminRole()]
        return [IsAuthenticated()]

    def get(self, request):
        events = self.get_service().list_upcoming_events()
        serializer = self.serializer_class(events, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)

    def post(self, request):
        serializer = self.serializer_class(data=request.data)
        serializer.is_valid(raise_exception=True)
        event = self.get_service().create_event(serializer.validated_data)
        return Response(self.serializer_class(event).data, status=status.HTTP_201_CREATED)


class EventSearchView(APIView):
    """Search and filter upcoming events for authenticated users."""

    permission_classes = [IsAuthenticated]
    serializer_class = EventSerializer
    service_class = EventService

    def get(self, request):
        events = self.service_class().search_events(request.query_params)
        serializer = self.serializer_class(events, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)


class EventDetailView(APIView):
    """Handle retrieving, updating, and deleting a single event."""

    serializer_class = EventSerializer
    service_class = EventService

    def get_service(self):
        return self.service_class()

    def get_permissions(self):
        if self.request.method in ("PUT", "PATCH", "DELETE"):
            return [IsAuthenticated(), IsAdminRole()]
        return [IsAuthenticated()]

    def get(self, request, pk):
        event = self.get_service().get_event(pk)
        return Response(self.serializer_class(event).data, status=status.HTTP_200_OK)

    def _update(self, request, pk, partial=False):
        service = self.get_service()
        event = service.get_event(pk)
        serializer = self.serializer_class(instance=event, data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)
        updated_event = service.update_event(event, serializer.validated_data)
        return Response(self.serializer_class(updated_event).data, status=status.HTTP_200_OK)

    def put(self, request, pk):
        return self._update(request, pk, partial=False)

    def patch(self, request, pk):
        return self._update(request, pk, partial=True)

    def delete(self, request, pk):
        service = self.get_service()
        event = service.get_event(pk)
        service.delete_event(event)
        return Response(status=status.HTTP_204_NO_CONTENT)
