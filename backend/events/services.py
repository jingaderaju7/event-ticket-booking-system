from datetime import datetime, time
from decimal import Decimal, InvalidOperation

from django.db import transaction
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.utils.dateparse import parse_date, parse_datetime
from rest_framework.exceptions import ValidationError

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

    @staticmethod
    def _parse_date_bound(raw_value, field_name, end_of_day=False):
        """Parse an ISO date or datetime string into a timezone-aware datetime."""
        value = raw_value.strip()
        try:
            # Check date-only format first so end_date covers the entire calendar day.
            parsed_date = parse_date(value)
            if parsed_date is not None:
                bound_time = time.max if end_of_day else time.min
                combined = datetime.combine(parsed_date, bound_time)
                return timezone.make_aware(combined, timezone.get_current_timezone())

            parsed_dt = parse_datetime(value)
            if parsed_dt is not None:
                if timezone.is_naive(parsed_dt):
                    return timezone.make_aware(parsed_dt, timezone.get_current_timezone())
                return parsed_dt
        except ValueError:
            pass

        raise ValidationError(
            {field_name: [f"Invalid date format for '{field_name}'. Use YYYY-MM-DD or ISO 8601."]}
        )

    @staticmethod
    def _parse_price(raw_value, field_name):
        """Parse a non-negative decimal price string."""
        try:
            amount = Decimal(raw_value.strip())
        except (InvalidOperation, ValueError):
            amount = None

        if amount is None or not amount.is_finite() or amount < 0:
            raise ValidationError(
                {field_name: [f"Invalid price format for '{field_name}'. Must be a non-negative number."]}
            )
        return amount

    def search_events(self, filters):
        """Filter upcoming events by name, venue, category, date range, and price range."""
        queryset = self.list_upcoming_events()
        errors = {}

        name = filters.get("name", "").strip()
        if name:
            queryset = queryset.filter(name__icontains=name)

        venue = filters.get("venue", "").strip()
        if venue:
            queryset = queryset.filter(venue__icontains=venue)

        category = filters.get("category", "").strip()
        if category:
            queryset = queryset.filter(category__iexact=category)

        for param_name, lookup, end_of_day in (
            ("start_date", "date_time__gte", False),
            ("end_date", "date_time__lte", True),
        ):
            raw_date = filters.get(param_name)
            if raw_date not in (None, ""):
                try:
                    parsed = self._parse_date_bound(raw_date, param_name, end_of_day=end_of_day)
                    queryset = queryset.filter(**{lookup: parsed})
                except ValidationError as exc:
                    errors.update(exc.detail)

        for param_name, lookup in (
            ("min_price", "ticket_price__gte"),
            ("max_price", "ticket_price__lte"),
        ):
            raw_price = filters.get(param_name)
            if raw_price not in (None, ""):
                try:
                    parsed = self._parse_price(raw_price, param_name)
                    queryset = queryset.filter(**{lookup: parsed})
                except ValidationError as exc:
                    errors.update(exc.detail)

        if errors:
            raise ValidationError(errors)

        return queryset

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
