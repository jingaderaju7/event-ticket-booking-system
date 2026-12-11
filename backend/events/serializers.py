from typing import Any

from rest_framework import serializers
from rest_framework.validators import UniqueValidator

from events.models import Event


class StrictPositiveIntegerField(serializers.Field):
    """Accept only JSON integers strictly greater than zero (rejects bool, float, str)."""

    def __init__(self, field_label: str = "value", **kwargs: Any) -> None:
        self.field_label = field_label
        super().__init__(**kwargs)

    def to_internal_value(self, data: Any) -> int:
        if isinstance(data, bool) or not isinstance(data, int):
            raise serializers.ValidationError(
                f"{self.field_label.capitalize()} must be a positive integer."
            )
        if data <= 0:
            raise serializers.ValidationError(
                f"{self.field_label.capitalize()} must be greater than zero."
            )
        return data

    def to_representation(self, value: int) -> int:
        return int(value)


class AddSeatsSerializer(serializers.Serializer):
    """Serializer validating seat addition requests."""

    seats = StrictPositiveIntegerField(field_label="seats", required=True)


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
