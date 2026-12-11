from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from bookings.serializers import BookEventSerializer, BookingSerializer
from bookings.services import BookingService


class BaseBookingAPIView(APIView):
    """Base view providing shared authentication, serializer, and BookingService wiring."""

    permission_classes = [IsAuthenticated]
    output_serializer_class = BookingSerializer
    service_class: type[BookingService] = BookingService

    def get_service(self) -> BookingService:
        """Instantiate the configured booking service."""
        return self.service_class()


class BookEventView(BaseBookingAPIView):
    """Book tickets for an upcoming event for the authenticated user."""

    input_serializer_class = BookEventSerializer

    def post(self, request: Request, pk: int) -> Response:
        """Create a confirmed ticket booking and decrement event seats atomically."""
        serializer = self.input_serializer_class(data=request.data)
        serializer.is_valid(raise_exception=True)
        booking = self.get_service().create_booking(
            user=request.user,
            event_id=pk,
            tickets=serializer.validated_data["tickets"],
        )
        return Response(
            self.output_serializer_class(booking).data,
            status=status.HTTP_201_CREATED,
        )


class MyBookingsView(BaseBookingAPIView):
    """List all bookings owned by the authenticated user."""

    def get(self, request: Request) -> Response:
        """Return the current user's bookings ordered newest first."""
        bookings = self.get_service().list_user_bookings(request.user)
        serializer = self.output_serializer_class(bookings, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)


class CancelBookingView(BaseBookingAPIView):
    """Cancel a confirmed booking owned by the authenticated user."""

    def post(self, request: Request, pk: int) -> Response:
        """Cancel the specified booking and restore its tickets to event seats."""
        booking = self.get_service().cancel_booking(booking_id=pk, user=request.user)
        return Response(
            self.output_serializer_class(booking).data,
            status=status.HTTP_200_OK,
        )
