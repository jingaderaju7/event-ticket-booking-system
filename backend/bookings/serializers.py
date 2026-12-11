from django.utils import timezone
from rest_framework import serializers

from bookings.models import Booking
from events.models import Event
from events.serializers import StrictPositiveIntegerField


class BookEventSerializer(serializers.Serializer):
    """Serializer validating ticket booking requests."""

    tickets = StrictPositiveIntegerField(field_label="tickets", required=True)


class BookingEventDetailsSerializer(serializers.ModelSerializer):
    """Read-only nested summary of the event associated with a booking."""

    class Meta:
        model = Event
        fields = [
            "event_code",
            "name",
            "venue",
            "category",
            "date_time",
            "ticket_price",
        ]
        read_only_fields = fields


class BookingSerializer(serializers.ModelSerializer):
    """Serializer representing a confirmed or cancelled booking."""

    event_details = BookingEventDetailsSerializer(source="event", read_only=True)
    can_cancel = serializers.SerializerMethodField()

    class Meta:
        model = Booking
        fields = [
            "id",
            "user",
            "event",
            "event_details",
            "tickets",
            "total_price",
            "booked_at",
            "status",
            "can_cancel",
        ]
        read_only_fields = fields

    def get_can_cancel(self, obj: Booking) -> bool:
        """Return True only when the booking is confirmed and the event has not started."""
        return (
            obj.status == Booking.Status.CONFIRMED
            and obj.event.date_time > timezone.now()
        )
