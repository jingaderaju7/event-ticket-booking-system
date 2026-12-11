from rest_framework import serializers

from bookings.models import Booking
from events.serializers import StrictPositiveIntegerField


class BookEventSerializer(serializers.Serializer):
    """Serializer validating ticket booking requests."""

    tickets = StrictPositiveIntegerField(field_label="tickets", required=True)


class BookingSerializer(serializers.ModelSerializer):
    """Serializer representing a confirmed or cancelled booking."""

    class Meta:
        model = Booking
        fields = [
            "id",
            "user",
            "event",
            "tickets",
            "total_price",
            "booked_at",
            "status",
        ]
        read_only_fields = fields
