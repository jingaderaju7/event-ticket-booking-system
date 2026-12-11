from collections.abc import Callable
from datetime import datetime
from decimal import Decimal

from django.contrib.auth.models import AbstractBaseUser
from django.db import transaction
from django.db.models import QuerySet
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework.exceptions import PermissionDenied, ValidationError

from bookings.models import Booking
from events.models import Event


class BookingService:
    """Application service handling concurrency-safe ticket bookings and cancellations."""

    def __init__(
        self,
        booking_model: type[Booking] = Booking,
        event_model: type[Event] = Event,
        clock: Callable[[], datetime] = timezone.now,
    ) -> None:
        self._booking_model = booking_model
        self._event_model = event_model
        self._clock = clock

    def list_user_bookings(self, user: AbstractBaseUser) -> QuerySet[Booking]:
        """Return all bookings belonging to the given user, ordered newest first."""
        return (
            self._booking_model.objects.filter(user=user)
            .select_related("event")
            .order_by("-booked_at", "-id")
        )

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

    @transaction.atomic
    def cancel_booking(self, booking_id: int, user: AbstractBaseUser) -> Booking:
        """Cancel a confirmed upcoming booking owned by user and restore event seats."""
        booking = get_object_or_404(
            self._booking_model.objects.select_for_update(),
            pk=booking_id,
        )

        if booking.user_id != user.id:
            raise PermissionDenied("You do not have permission to cancel this booking.")

        event = get_object_or_404(
            self._event_model.objects.select_for_update(),
            pk=booking.event_id,
        )

        if booking.status == self._booking_model.Status.CANCELLED:
            raise ValidationError({"detail": "Booking is already cancelled."})

        if event.date_time <= self._clock():
            raise ValidationError(
                {"detail": "Cannot cancel a booking after the event has started."}
            )

        booking.status = self._booking_model.Status.CANCELLED
        booking.save(update_fields=["status"])

        event.seats_available += booking.tickets
        event.save(update_fields=["seats_available", "updated_at"])

        booking.event = event
        return booking
