from rest_framework import serializers
from rest_framework.validators import UniqueValidator

from events.models import Event


class EventSerializer(serializers.ModelSerializer):
    """Serializer for Event validation and representation."""

    event_code = serializers.CharField(
        max_length=50,
        validators=[
            UniqueValidator(
                queryset=Event.objects.all(),
                message="An event with this event_code already exists.",
            )
        ],
    )

    class Meta:
        model = Event
        fields = [
            "id",
            "event_code",
            "name",
            "venue",
            "category",
            "date_time",
            "ticket_price",
            "seats_available",
        ]
        read_only_fields = ["id"]
