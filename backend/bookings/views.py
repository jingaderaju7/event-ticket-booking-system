from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from bookings.serializers import BookEventSerializer, BookingSerializer
from bookings.services import BookingService


class BookEventView(APIView):
    """Book tickets for an upcoming event for the authenticated user."""

    permission_classes = [IsAuthenticated]
    input_serializer_class = BookEventSerializer
    output_serializer_class = BookingSerializer
    service_class = BookingService

    def post(self, request: Request, pk: int) -> Response:
        """Create a confirmed ticket booking and decrement event seats atomically."""
        serializer = self.input_serializer_class(data=request.data)
        serializer.is_valid(raise_exception=True)
        booking = self.service_class().create_booking(
            user=request.user,
            event_id=pk,
            tickets=serializer.validated_data["tickets"],
        )
        return Response(
            self.output_serializer_class(booking).data,
            status=status.HTTP_201_CREATED,
        )
