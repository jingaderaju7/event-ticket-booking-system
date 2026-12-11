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


def book_url(event_id: int) -> str:
    return f"/api/events/{event_id}/book"


def add_seats_url(event_id: int) -> str:
    return f"/api/events/{event_id}/add-seats"


def event_detail_url(event_id: int) -> str:
    return f"/api/events/{event_id}"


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
def regular_user():
    User = get_user_model()
    return User.objects.create_user(
        username="bookinguser",
        email="bookinguser@example.com",
        password="BookingPassword123!",
    )


@pytest.fixture
def admin_user():
    User = get_user_model()
    return User.objects.create_superuser(
        username="bookingadmin",
        email="bookingadmin@example.com",
        password="AdminPassword123!",
    )


@pytest.fixture
def user_client(regular_user):
    client = APIClient()
    client.force_authenticate(user=regular_user)
    return client


@pytest.fixture
def admin_client(admin_user):
    client = APIClient()
    client.force_authenticate(user=admin_user)
    return client


@pytest.fixture
def upcoming_event():
    return Event.objects.create(
        event_code="EVT-BOOK-001",
        name="Rock Arena Live",
        venue="Grand Arena",
        category="concert",
        date_time=timezone.now() + timedelta(days=7),
        ticket_price=Decimal("100.00"),
        seats_available=20,
    )


@pytest.fixture
def past_event():
    return Event.objects.create(
        event_code="EVT-BOOK-PAST",
        name="Past Opera Night",
        venue="Old Theatre",
        category="theatre",
        date_time=timezone.now() - timedelta(hours=2),
        ticket_price=Decimal("75.00"),
        seats_available=15,
    )


class TestBookTickets:
    def test_unauthenticated_book_returns_401(self, api_client, upcoming_event):
        response = api_client.post(book_url(upcoming_event.id), {"tickets": 2}, format="json")

        assert response.status_code == status.HTTP_401_UNAUTHORIZED
        upcoming_event.refresh_from_db()
        assert upcoming_event.seats_available == 20
        assert Booking.objects.count() == 0

    def test_authenticated_user_books_valid_tickets(self, user_client, regular_user, upcoming_event):
        response = user_client.post(book_url(upcoming_event.id), {"tickets": 2}, format="json")

        assert response.status_code == status.HTTP_201_CREATED
        assert response.data["tickets"] == 2
        assert Decimal(str(response.data["total_price"])) == Decimal("200.00")
        assert response.data["status"] == "confirmed"
        assert "booked_at" in response.data

        upcoming_event.refresh_from_db()
        assert upcoming_event.seats_available == 18

        booking = Booking.objects.get(id=response.data["id"])
        assert booking.user == regular_user
        assert booking.event == upcoming_event
        assert booking.tickets == 2
        assert booking.total_price == Decimal("200.00")
        assert booking.booked_at is not None
        assert booking.status == "confirmed"

    def test_booking_exact_remaining_seats_leaves_zero(self, user_client, upcoming_event):
        upcoming_event.seats_available = 5
        upcoming_event.save()

        response = user_client.post(book_url(upcoming_event.id), {"tickets": 5}, format="json")

        assert response.status_code == status.HTTP_201_CREATED
        upcoming_event.refresh_from_db()
        assert upcoming_event.seats_available == 0
        assert Booking.objects.filter(event=upcoming_event, tickets=5).exists()

    def test_booking_preserves_price_snapshot_when_event_price_changes(
        self, user_client, admin_client, upcoming_event
    ):
        book_response = user_client.post(book_url(upcoming_event.id), {"tickets": 2}, format="json")
        assert book_response.status_code == status.HTTP_201_CREATED
        booking_id = book_response.data["id"]

        update_payload = {
            "event_code": upcoming_event.event_code,
            "name": upcoming_event.name,
            "venue": upcoming_event.venue,
            "category": upcoming_event.category,
            "date_time": upcoming_event.date_time.isoformat(),
            "ticket_price": "250.00",
            "seats_available": 18,
        }
        update_response = admin_client.put(
            event_detail_url(upcoming_event.id), update_payload, format="json"
        )
        assert update_response.status_code == status.HTTP_200_OK

        booking = Booking.objects.get(id=booking_id)
        assert booking.total_price == Decimal("200.00")

    @pytest.mark.parametrize(
        "payload",
        [
            {"tickets": 0},
            {"tickets": -2},
            {"tickets": 1.5},
            {"tickets": True},
            {"tickets": "two"},
            {"tickets": None},
            {},
        ],
    )
    def test_invalid_ticket_counts_rejected_with_400(self, user_client, upcoming_event, payload):
        initial_seats = upcoming_event.seats_available

        response = user_client.post(book_url(upcoming_event.id), payload, format="json")

        assert response.status_code == status.HTTP_400_BAD_REQUEST
        _assert_clear_error(
            response.data,
            ("ticket", "positive", "integer", "required", "valid", "greater", "boolean", "null"),
        )
        upcoming_event.refresh_from_db()
        assert upcoming_event.seats_available == initial_seats
        assert Booking.objects.count() == 0

    def test_booking_more_tickets_than_available_rejected_with_400(self, user_client, upcoming_event):
        upcoming_event.seats_available = 4
        upcoming_event.save()

        response = user_client.post(book_url(upcoming_event.id), {"tickets": 5}, format="json")

        assert response.status_code == status.HTTP_400_BAD_REQUEST
        _assert_clear_error(
            response.data,
            ("seat", "available", "enough", "insufficient", "exceed", "remain"),
        )
        upcoming_event.refresh_from_db()
        assert upcoming_event.seats_available == 4
        assert Booking.objects.count() == 0

    def test_booking_past_event_rejected_with_400(self, user_client, past_event):
        initial_seats = past_event.seats_available

        response = user_client.post(book_url(past_event.id), {"tickets": 1}, format="json")

        assert response.status_code == status.HTTP_400_BAD_REQUEST
        _assert_clear_error(response.data, ("past", "expired", "ended", "upcoming", "date"))
        past_event.refresh_from_db()
        assert past_event.seats_available == initial_seats
        assert Booking.objects.count() == 0

    def test_booking_nonexistent_event_returns_404(self, user_client):
        response = user_client.post(book_url(999999), {"tickets": 1}, format="json")
        assert response.status_code == status.HTTP_404_NOT_FOUND


class TestAddSeats:
    def test_unauthenticated_add_seats_returns_401(self, api_client, upcoming_event):
        response = api_client.post(add_seats_url(upcoming_event.id), {"seats": 50}, format="json")

        assert response.status_code == status.HTTP_401_UNAUTHORIZED
        upcoming_event.refresh_from_db()
        assert upcoming_event.seats_available == 20

    def test_regular_user_add_seats_returns_403(self, user_client, upcoming_event):
        response = user_client.post(add_seats_url(upcoming_event.id), {"seats": 50}, format="json")

        assert response.status_code == status.HTTP_403_FORBIDDEN
        upcoming_event.refresh_from_db()
        assert upcoming_event.seats_available == 20

    def test_admin_can_add_seats_returns_200(self, admin_client, upcoming_event):
        response = admin_client.post(add_seats_url(upcoming_event.id), {"seats": 50}, format="json")

        assert response.status_code == status.HTTP_200_OK
        assert response.data["seats_available"] == 70
        upcoming_event.refresh_from_db()
        assert upcoming_event.seats_available == 70

    @pytest.mark.parametrize(
        "payload",
        [
            {"seats": 0},
            {"seats": -10},
            {"seats": 2.5},
            {"seats": True},
            {"seats": "fifty"},
            {"seats": None},
            {},
        ],
    )
    def test_invalid_seat_counts_rejected_with_400(self, admin_client, upcoming_event, payload):
        initial_seats = upcoming_event.seats_available

        response = admin_client.post(add_seats_url(upcoming_event.id), payload, format="json")

        assert response.status_code == status.HTTP_400_BAD_REQUEST
        _assert_clear_error(
            response.data,
            ("seat", "positive", "integer", "required", "valid", "greater", "boolean", "null"),
        )
        upcoming_event.refresh_from_db()
        assert upcoming_event.seats_available == initial_seats

    def test_add_seats_nonexistent_event_returns_404(self, admin_client):
        response = admin_client.post(add_seats_url(999999), {"seats": 10}, format="json")
        assert response.status_code == status.HTTP_404_NOT_FOUND
