from collections.abc import Callable, Mapping
from datetime import datetime, time
from decimal import Decimal, InvalidOperation
from typing import Any

from django.db import transaction
from django.db.models import ProtectedError, QuerySet
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.utils.dateparse import parse_date, parse_datetime
from rest_framework.exceptions import ValidationError

from events.models import Event

_TEXT_FILTER_LOOKUPS: tuple[tuple[str, str], ...] = (
    ("name", "name__icontains"),
    ("venue", "venue__icontains"),
    ("category", "category__iexact"),
)


class EventService:
    """Application service encapsulating Event CRUD and search operations."""

    def __init__(
        self,
        model: type[Event] = Event,
        clock: Callable[[], datetime] = timezone.now,
    ) -> None:
        self._model = model
        self._clock = clock

    def list_upcoming_events(self) -> QuerySet[Event]:
        """Return all events scheduled strictly after the current time."""
        now = self._clock()
        return self._model.objects.filter(date_time__gt=now).order_by("date_time", "id")

    @staticmethod
    def _parse_date_bound(
        raw_value: str,
        field_name: str,
        *,
        end_of_day: bool = False,
    ) -> datetime:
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
    def _parse_price(raw_value: str, field_name: str) -> Decimal:
        """Parse a non-negative decimal price string."""
        try:
            amount = Decimal(raw_value.strip())
        except (InvalidOperation, ValueError):
            amount = None

        if amount is None or not amount.is_finite() or amount < 0:
            raise ValidationError(
                {
                    field_name: [
                        f"Invalid price format for '{field_name}'. Must be a non-negative number."
                    ]
                }
            )
        return amount

    @staticmethod
    def _apply_text_filters(
        queryset: QuerySet[Event],
        filters: Mapping[str, Any],
    ) -> QuerySet[Event]:
        """Apply case-insensitive text and category filters from query params."""
        for param_name, lookup in _TEXT_FILTER_LOOKUPS:
            raw_value = filters.get(param_name)
            value = raw_value.strip() if isinstance(raw_value, str) else ""
            if value:
                queryset = queryset.filter(**{lookup: value})
        return queryset

    @staticmethod
    def _apply_parsed_filters(
        queryset: QuerySet[Event],
        filters: Mapping[str, Any],
        specs: tuple[tuple[str, str, Callable[[str, str], Any]], ...],
        errors: dict[str, Any],
    ) -> QuerySet[Event]:
        """Parse and apply range filters, accumulating any validation errors."""
        for param_name, lookup, parser in specs:
            raw_value = filters.get(param_name)
            if raw_value in (None, ""):
                continue
            try:
                parsed = parser(str(raw_value), param_name)
                queryset = queryset.filter(**{lookup: parsed})
            except ValidationError as exc:
                errors.update(exc.detail)
        return queryset

    def search_events(self, filters: Mapping[str, Any]) -> QuerySet[Event]:
        """Filter upcoming events by name, venue, category, date range, and price range."""
        queryset = self._apply_text_filters(self.list_upcoming_events(), filters)
        errors: dict[str, Any] = {}

        date_specs: tuple[tuple[str, str, Callable[[str, str], datetime]], ...] = (
            ("start_date", "date_time__gte", lambda v, f: self._parse_date_bound(v, f, end_of_day=False)),
            ("end_date", "date_time__lte", lambda v, f: self._parse_date_bound(v, f, end_of_day=True)),
        )
        price_specs: tuple[tuple[str, str, Callable[[str, str], Decimal]], ...] = (
            ("min_price", "ticket_price__gte", self._parse_price),
            ("max_price", "ticket_price__lte", self._parse_price),
        )

        queryset = self._apply_parsed_filters(queryset, filters, date_specs, errors)
        queryset = self._apply_parsed_filters(queryset, filters, price_specs, errors)

        if errors:
            raise ValidationError(errors)

        return queryset

    def get_event(self, event_id: int) -> Event:
        """Fetch an event by primary key or raise Http404."""
        return get_object_or_404(self._model, pk=event_id)

    @transaction.atomic
    def create_event(self, validated_data: dict[str, Any]) -> Event:
        """Create and persist a new Event instance."""
        return self._model.objects.create(**validated_data)

    @transaction.atomic
    def update_event(self, event: Event, validated_data: dict[str, Any]) -> Event:
        """Update an existing Event instance with validated fields."""
        for field, value in validated_data.items():
            setattr(event, field, value)
        event.save()
        return event

    @transaction.atomic
    def add_seats(self, event_id: int, seats: int) -> Event:
        """Atomically increase available seats for an event using row-level locking."""
        event = get_object_or_404(self._model.objects.select_for_update(), pk=event_id)
        event.seats_available += seats
        event.save(update_fields=["seats_available", "updated_at"])
        return event

    @transaction.atomic
    def delete_event(self, event: Event) -> None:
        """Delete the given Event instance, converting ProtectedError into ValidationError."""
        try:
            event.delete()
        except ProtectedError as exc:
            raise ValidationError(
                {"detail": "Cannot delete this event because it has existing bookings."}
            ) from exc
