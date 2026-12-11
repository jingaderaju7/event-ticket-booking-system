from django.db import transaction
from django.shortcuts import get_object_or_404
from django.utils import timezone

from events.models import Event


class EventService:
    """Application service encapsulating Event CRUD and query operations."""

    def __init__(self, model=Event, clock=timezone.now):
        self._model = model
        self._clock = clock

    def list_upcoming_events(self):
        """Return all events scheduled strictly after the current time."""
        now = self._clock()
        return self._model.objects.filter(date_time__gt=now).order_by("date_time", "id")

    def get_event(self, event_id):
        """Fetch an event by primary key or raise Http404."""
        return get_object_or_404(self._model, pk=event_id)

    @transaction.atomic
    def create_event(self, validated_data):
        """Create and persist a new Event instance."""
        return self._model.objects.create(**validated_data)

    @transaction.atomic
    def update_event(self, event, validated_data):
        """Update an existing Event instance with validated fields."""
        for field, value in validated_data.items():
            setattr(event, field, value)
        event.save()
        return event

    @transaction.atomic
    def delete_event(self, event):
        """Delete the given Event instance."""
        event.delete()
