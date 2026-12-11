from datetime import timedelta
from decimal import Decimal

import pytest
from django.contrib.auth import get_user_model
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APIClient

from bookings.models import Booking
from events.models import Event

pytestmark = pytest.mark.django_db

MY_BOOKINGS_URL = "/api/bookings/me"


def cancel_booking_url(booking_id: int) -> str:
    return f"/api/bookings/{booking_id}/cancel"


def _extract_results(data):
    if isinstance(data, dict) and "results" in data:
        return data["results"]
    return data


def _assert_clear_error(data, expected_keywords):
    assert data, "Expected a clear error payload."
    text = str(data).lower()
    assert any(kw in text for kw in expected_keywords), (
        f"Expected clear error message containing one of {expected_keywords}, got: {data}"
    )


@pytest.fixture
def api_client():
    return APIClient()


@pytest.fixture
def primary_user():
    User = get_user_model()
    return User.objects.create_user(
        username="primaryuser",
        email="primary@example.com",
        password="PrimaryPassword123!",
    )


@pytest.fixture
def other_user():
    User = get_user_model()
    return User.objects.create_user(
        username="otheruser",
        email="other@example.com",
        password="OtherPassword123!",
    )


@pytest.fixture
def admin_user():
    User = get_user_model()
    return User.objects.create_superuser(
        username="bookingsadmin",
        email="bookingsadmin@example.com",
        password="AdminPassword123!",
    )


@pytest.fixture
def primary_client(primary_user):
    client = APIClient()
    client.force_authenticate(user=primary_user)
    return client


@pytest.fixture
def other_client(other_user):
    client = APIClient()
    client.force_authenticate(user=other_user)
    return client


@pytest.fixture
def admin_client(admin_user):
    client = APIClient()
    client.force_authenticate(user=admin_user)
    return client


@pytest.fixture
def upcoming_event():
    return Event.objects.create(
        event_code="EVT-MB-UP-001",
        name="Summer Jazz Live",
        venue="Symphony Hall",
        category="concert",
        date_time=timezone.now() + timedelta(days=5),
        ticket_price=Decimal("80.00"),
        seats_available=25,
    )


@pytest.fixture
def started_event():
    return Event.objects.create(
        event_code="EVT-MB-PAST-001",
        name="Started Tech Expo",
        venue="Expo Center",
        category="conference",
        date_time=timezone.now() - timedelta(minutes=30),
        ticket_price=Decimal("120.00"),
        seats_available=10,
    )


class TestMyBookings:
    def test_unauthenticated_my_bookings_returns_401(self, api_client):
        response = api_client.get(MY_BOOKINGS_URL)
        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    def test_returns_only_own_bookings_ordered_newest_first_with_fields(
        self, primary_client, primary_user, other_user, upcoming_event, started_event
    ):
        now = timezone.now()

        oldest_confirmed_upcoming = Booking.objects.create(
            user=primary_user,
            event=upcoming_event,
            tickets=2,
            total_price=Decimal("160.00"),
            status=Booking.Status.CONFIRMED,
        )
        middle_cancelled_upcoming = Booking.objects.create(
            user=primary_user,
            event=upcoming_event,
            tickets=1,
            total_price=Decimal("80.00"),
            status=Booking.Status.CANCELLED,
        )
        newest_confirmed_past = Booking.objects.create(
            user=primary_user,
            event=started_event,
            tickets=3,
            total_price=Decimal("360.00"),
            status=Booking.Status.CONFIRMED,
        )
        other_users_booking = Booking.objects.create(
            user=other_user,
            event=upcoming_event,
            tickets=4,
            total_price=Decimal("320.00"),
            status=Booking.Status.CONFIRMED,
        )

        # Set deterministic timestamps so newest-first ordering is unambiguous.
        Booking.objects.filter(pk=oldest_confirmed_upcoming.pk).update(
            booked_at=now - timedelta(hours=3)
        )
        Booking.objects.filter(pk=middle_cancelled_upcoming.pk).update(
            booked_at=now - timedelta(hours=2)
        )
        Booking.objects.filter(pk=newest_confirmed_past.pk).update(
            booked_at=now - timedelta(hours=1)
        )

        response = primary_client.get(MY_BOOKINGS_URL)

        assert response.status_code == status.HTTP_200_OK
        results = _extract_results(response.data)
        assert isinstance(results, list)

        returned_ids = [item["id"] for item in results]
        assert other_users_booking.id not in returned_ids
        assert returned_ids == [
            newest_confirmed_past.id,
            middle_cancelled_upcoming.id,
            oldest_confirmed_upcoming.id,
        ]

        by_id = {item["id"]: item for item in results}

        past_item = by_id[newest_confirmed_past.id]
        assert past_item["event"] == started_event.id
        assert past_item["tickets"] == 3
        assert Decimal(str(past_item["total_price"])) == Decimal("360.00")
        assert past_item["status"] == "confirmed"
        assert past_item["booked_at"] is not None
        assert past_item["can_cancel"] is False
        assert past_item["event_details"]["event_code"] == started_event.event_code
        assert past_item["event_details"]["name"] == started_event.name
        assert past_item["event_details"]["venue"] == started_event.venue
        assert past_item["event_details"]["category"] == started_event.category
        assert past_item["event_details"]["date_time"] is not None
        assert Decimal(str(past_item["event_details"]["ticket_price"])) == Decimal("120.00")

        cancelled_item = by_id[middle_cancelled_upcoming.id]
        assert cancelled_item["status"] == "cancelled"
        assert cancelled_item["can_cancel"] is False

        upcoming_item = by_id[oldest_confirmed_upcoming.id]
        assert upcoming_item["event"] == upcoming_event.id
        assert upcoming_item["status"] == "confirmed"
        assert upcoming_item["can_cancel"] is True
        assert upcoming_item["event_details"]["event_code"] == upcoming_event.event_code

    def test_user_with_no_bookings_returns_empty_list(self, other_client, primary_user, upcoming_event):
        Booking.objects.create(
            user=primary_user,
            event=upcoming_event,
            tickets=1,
            total_price=Decimal("80.00"),
            status=Booking.Status.CONFIRMED,
        )

        response = other_client.get(MY_BOOKINGS_URL)

        assert response.status_code == status.HTTP_200_OK
        assert _extract_results(response.data) == []


class TestCancelBooking:
    def test_unauthenticated_cancel_returns_401(self, api_client, primary_user, upcoming_event):
        booking = Booking.objects.create(
            user=primary_user,
            event=upcoming_event,
            tickets=2,
            total_price=Decimal("160.00"),
            status=Booking.Status.CONFIRMED,
        )

        response = api_client.post(cancel_booking_url(booking.id))

        assert response.status_code == status.HTTP_401_UNAUTHORIZED
        booking.refresh_from_db()
        assert booking.status == Booking.Status.CONFIRMED

    def test_owner_cancels_confirmed_upcoming_booking_restores_seats(
        self, primary_client, primary_user, upcoming_event
    ):
        booking = Booking.objects.create(
            user=primary_user,
            event=upcoming_event,
            tickets=3,
            total_price=Decimal("240.00"),
            status=Booking.Status.CONFIRMED,
        )
        initial_seats = upcoming_event.seats_available

        response = primary_client.post(cancel_booking_url(booking.id))

        assert response.status_code == status.HTTP_200_OK
        assert response.data["id"] == booking.id
        assert response.data["status"] == "cancelled"
        assert response.data["can_cancel"] is False

        booking.refresh_from_db()
        assert booking.status == Booking.Status.CANCELLED

        upcoming_event.refresh_from_db()
        assert upcoming_event.seats_available == initial_seats + 3

    def test_other_user_cannot_cancel_another_users_booking(
        self, other_client, primary_user, upcoming_event
    ):
        booking = Booking.objects.create(
            user=primary_user,
            event=upcoming_event,
            tickets=2,
            total_price=Decimal("160.00"),
            status=Booking.Status.CONFIRMED,
        )
        initial_seats = upcoming_event.seats_available

        response = other_client.post(cancel_booking_url(booking.id))

        assert response.status_code == status.HTTP_403_FORBIDDEN
        booking.refresh_from_db()
        assert booking.status == Booking.Status.CONFIRMED
        upcoming_event.refresh_from_db()
        assert upcoming_event.seats_available == initial_seats

    def test_admin_who_did_not_make_booking_gets_403(
        self, admin_client, primary_user, upcoming_event
    ):
        booking = Booking.objects.create(
            user=primary_user,
            event=upcoming_event,
            tickets=2,
            total_price=Decimal("160.00"),
            status=Booking.Status.CONFIRMED,
        )
        initial_seats = upcoming_event.seats_available

        response = admin_client.post(cancel_booking_url(booking.id))

        assert response.status_code == status.HTTP_403_FORBIDDEN
        booking.refresh_from_db()
        assert booking.status == Booking.Status.CONFIRMED
        upcoming_event.refresh_from_db()
        assert upcoming_event.seats_available == initial_seats

    def test_cannot_cancel_booking_after_event_started(
        self, primary_client, primary_user, started_event
    ):
        booking = Booking.objects.create(
            user=primary_user,
            event=started_event,
            tickets=2,
            total_price=Decimal("240.00"),
            status=Booking.Status.CONFIRMED,
        )
        initial_seats = started_event.seats_available

        response = primary_client.post(cancel_booking_url(booking.id))

        assert response.status_code == status.HTTP_400_BAD_REQUEST
        _assert_clear_error(response.data, ("started", "past", "already", "cancel", "event"))
        booking.refresh_from_db()
        assert booking.status == Booking.Status.CONFIRMED
        started_event.refresh_from_db()
        assert started_event.seats_available == initial_seats

    def test_cannot_cancel_already_cancelled_booking_twice(
        self, primary_client, primary_user, upcoming_event
    ):
        booking = Booking.objects.create(
            user=primary_user,
            event=upcoming_event,
            tickets=2,
            total_price=Decimal("160.00"),
            status=Booking.Status.CANCELLED,
        )
        initial_seats = upcoming_event.seats_available

        response = primary_client.post(cancel_booking_url(booking.id))

        assert response.status_code == status.HTTP_400_BAD_REQUEST
        _assert_clear_error(response.data, ("already", "cancelled", "cancel"))
        booking.refresh_from_db()
        assert booking.status == Booking.Status.CANCELLED
        upcoming_event.refresh_from_db()
        assert upcoming_event.seats_available == initial_seats

    def test_cancel_nonexistent_booking_returns_404(self, primary_client):
        response = primary_client.post(cancel_booking_url(999999))
        assert response.status_code == status.HTTP_404_NOT_FOUND
