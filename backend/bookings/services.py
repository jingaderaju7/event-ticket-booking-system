from collections.abc import Callable
from datetime import datetime
from decimal import Decimal

from django.contrib.auth.models import AbstractBaseUser
from django.db import transaction
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework.exceptions import ValidationError

from bookings.models import Booking
from events.models import Event


class BookingService:
    """Application service handling concurrency-safe ticket bookings."""

    def __init__(
        self,
        booking_model: type[Booking] = Booking,
        event_model: type[Event] = Event,
        clock: Callable[[], datetime] = timezone.now,
    ) -> None:
        self._booking_model = booking_model
        self._event_model = event_model
        self._clock = clock

    @transaction.atomic
    def create_booking(self, user: AbstractBaseUser, event_id: int, tickets: int) -> Booking:
        """Validate availability under row lock, decrement seats, and persist a booking."""
        event = get_object_or_404(self._event_model.objects.select_for_update(), pk=event_id)
        now = self._clock()

        if event.date_time <= now:
            raise ValidationError(
                {"detail": "Cannot book tickets for a past or expired event."}
            )

        if tickets > event.seats_available:
            raise ValidationError(
                {
                    "tickets": [
                        f"Not enough seats available. Only {event.seats_available} seats remaining."
                    ]
                }
            )

        event.seats_available -= tickets
        event.save(update_fields=["seats_available", "updated_at"])

        total_price = (event.ticket_price * Decimal(tickets)).quantize(Decimal("0.01"))
        return self._booking_model.objects.create(
            user=user,
            event=event,
            tickets=tickets,
            total_price=total_price,
            status=self._booking_model.Status.CONFIRMED,
        )
