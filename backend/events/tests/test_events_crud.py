from datetime import timedelta
from decimal import Decimal

import pytest
from django.contrib.auth import get_user_model
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APIClient

from events.models import Event

pytestmark = pytest.mark.django_db

EVENTS_URL = "/api/events"


def event_detail_url(event_id):
    return f"{EVENTS_URL}/{event_id}"


def _extract_results(data):
    if isinstance(data, dict) and "results" in data:
        return data["results"]
    return data


def _assert_duplicate_event_code_error(data):
    assert data, "Expected a clear error payload for duplicate event_code."
    if isinstance(data, dict) and "event_code" in data:
        messages = data["event_code"]
        text = " ".join(str(m).lower() for m in (messages if isinstance(messages, list) else [messages]))
    else:
        text = str(data).lower()
    assert any(
        keyword in text for keyword in ("exist", "unique", "duplicate", "already")
    ), f"Expected clear duplicate error message, got: {data}"


@pytest.fixture
def api_client():
    return APIClient()


@pytest.fixture
def admin_user():
    User = get_user_model()
    return User.objects.create_superuser(
        username="adminuser",
        email="admin@example.com",
        password="AdminPassword123!",
    )


@pytest.fixture
def regular_user():
    User = get_user_model()
    return User.objects.create_user(
        username="regularuser",
        email="user@example.com",
        password="UserPassword123!",
    )


@pytest.fixture
def admin_client(admin_user):
    client = APIClient()
    client.force_authenticate(user=admin_user)
    return client


@pytest.fixture
def user_client(regular_user):
    client = APIClient()
    client.force_authenticate(user=regular_user)
    return client


@pytest.fixture
def upcoming_event():
    return Event.objects.create(
        event_code="EVT-UP-001",
        name="Annual Tech Conference",
        venue="Convention Center",
        category="conference",
        date_time=timezone.now() + timedelta(days=7),
        ticket_price=Decimal("149.99"),
        seats_available=200,
    )


@pytest.fixture
def second_upcoming_event():
    return Event.objects.create(
        event_code="EVT-UP-002",
        name="City Symphony Night",
        venue="Grand Concert Hall",
        category="concert",
        date_time=timezone.now() + timedelta(days=14),
        ticket_price=Decimal("75.00"),
        seats_available=120,
    )


@pytest.fixture
def past_event():
    return Event.objects.create(
        event_code="EVT-PAST-001",
        name="Yesterday Theatre Show",
        venue="Royal Playhouse",
        category="theatre",
        date_time=timezone.now() - timedelta(days=1),
        ticket_price=Decimal("50.00"),
        seats_available=80,
    )


def _valid_event_payload(**overrides):
    payload = {
        "event_code": "EVT-NEW-001",
        "name": "Championship Finals",
        "venue": "National Stadium",
        "category": "sports",
        "date_time": (timezone.now() + timedelta(days=10)).isoformat(),
        "ticket_price": "120.50",
        "seats_available": 500,
    }
    payload.update(overrides)
    return payload


class TestEventsUnauthenticated:
    def test_get_events_unauthenticated_returns_401(self, api_client, upcoming_event):
        response = api_client.get(EVENTS_URL)
        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    def test_post_events_unauthenticated_returns_401(self, api_client):
        response = api_client.post(EVENTS_URL, _valid_event_payload(), format="json")
        assert response.status_code == status.HTTP_401_UNAUTHORIZED
        assert Event.objects.count() == 0

    def test_put_event_unauthenticated_returns_401(self, api_client, upcoming_event):
        payload = _valid_event_payload(event_code=upcoming_event.event_code, name="Updated Name")
        response = api_client.put(event_detail_url(upcoming_event.id), payload, format="json")
        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    def test_delete_event_unauthenticated_returns_401(self, api_client, upcoming_event):
        response = api_client.delete(event_detail_url(upcoming_event.id))
        assert response.status_code == status.HTTP_401_UNAUTHORIZED
        assert Event.objects.filter(id=upcoming_event.id).exists()


class TestCreateEvent:
    @pytest.mark.parametrize("category", ["concert", "conference", "sports", "theatre"])
    def test_admin_can_create_event_for_all_valid_categories(self, admin_client, category):
        event_code = f"EVT-{category.upper()}-01"
        future_dt = timezone.now() + timedelta(days=5)
        payload = _valid_event_payload(
            event_code=event_code,
            name=f"Sample {category.title()} Event",
            venue="Main Arena",
            category=category,
            date_time=future_dt.isoformat(),
            ticket_price="89.95",
            seats_available=300,
        )

        response = admin_client.post(EVENTS_URL, payload, format="json")

        assert response.status_code == status.HTTP_201_CREATED
        assert response.data["event_code"] == event_code
        assert response.data["name"] == payload["name"]
        assert response.data["venue"] == payload["venue"]
        assert response.data["category"] == category
        assert Decimal(str(response.data["ticket_price"])) == Decimal("89.95")
        assert response.data["seats_available"] == 300
        assert "id" in response.data

        created = Event.objects.get(event_code=event_code)
        assert created.name == payload["name"]
        assert created.venue == payload["venue"]
        assert created.category == category
        assert created.ticket_price == Decimal("89.95")
        assert created.seats_available == 300

    def test_regular_user_cannot_create_event(self, user_client):
        payload = _valid_event_payload()

        response = user_client.post(EVENTS_URL, payload, format="json")

        assert response.status_code == status.HTTP_403_FORBIDDEN
        assert not Event.objects.filter(event_code=payload["event_code"]).exists()

    def test_create_event_with_duplicate_event_code_returns_400(self, admin_client, upcoming_event):
        payload = _valid_event_payload(event_code=upcoming_event.event_code)

        response = admin_client.post(EVENTS_URL, payload, format="json")

        assert response.status_code == status.HTTP_400_BAD_REQUEST
        _assert_duplicate_event_code_error(response.data)
        assert Event.objects.filter(event_code=upcoming_event.event_code).count() == 1

    def test_create_event_with_invalid_category_returns_400(self, admin_client):
        payload = _valid_event_payload(category="workshop")

        response = admin_client.post(EVENTS_URL, payload, format="json")

        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert not Event.objects.filter(event_code=payload["event_code"]).exists()


class TestListEvents:
    def test_regular_user_can_list_upcoming_events_excluding_past(
        self, user_client, upcoming_event, second_upcoming_event, past_event
    ):
        just_passed_event = Event.objects.create(
            event_code="EVT-JUST-PAST",
            name="Just Passed Show",
            venue="Small Stage",
            category="theatre",
            date_time=timezone.now() - timedelta(seconds=1),
            ticket_price=Decimal("30.00"),
            seats_available=40,
        )

        response = user_client.get(EVENTS_URL)

        assert response.status_code == status.HTTP_200_OK
        results = _extract_results(response.data)
        assert isinstance(results, list)

        returned_codes = {item["event_code"] for item in results}
        assert upcoming_event.event_code in returned_codes
        assert second_upcoming_event.event_code in returned_codes
        assert past_event.event_code not in returned_codes
        assert just_passed_event.event_code not in returned_codes
        assert len(returned_codes) == 2

    def test_admin_can_list_upcoming_events_excluding_past(
        self, admin_client, upcoming_event, past_event
    ):
        response = admin_client.get(EVENTS_URL)

        assert response.status_code == status.HTTP_200_OK
        results = _extract_results(response.data)
        returned_codes = {item["event_code"] for item in results}
        assert returned_codes == {upcoming_event.event_code}


class TestUpdateEvent:
    def test_admin_can_update_event_keeping_own_event_code(self, admin_client, upcoming_event):
        new_date_time = timezone.now() + timedelta(days=21)
        payload = {
            "event_code": upcoming_event.event_code,
            "name": "Updated Tech Conference",
            "venue": "New Convention Hall",
            "category": "conference",
            "date_time": new_date_time.isoformat(),
            "ticket_price": "199.00",
            "seats_available": 350,
        }

        response = admin_client.put(event_detail_url(upcoming_event.id), payload, format="json")

        assert response.status_code == status.HTTP_200_OK
        assert response.data["event_code"] == upcoming_event.event_code
        assert response.data["name"] == "Updated Tech Conference"
        assert response.data["venue"] == "New Convention Hall"
        assert Decimal(str(response.data["ticket_price"])) == Decimal("199.00")
        assert response.data["seats_available"] == 350

        upcoming_event.refresh_from_db()
        assert upcoming_event.event_code == payload["event_code"]
        assert upcoming_event.name == "Updated Tech Conference"
        assert upcoming_event.venue == "New Convention Hall"
        assert upcoming_event.ticket_price == Decimal("199.00")
        assert upcoming_event.seats_available == 350

    def test_admin_can_update_event_to_new_unique_event_code(self, admin_client, upcoming_event):
        payload = _valid_event_payload(
            event_code="EVT-RENAMED-001",
            name="Renamed Conference",
            category="conference",
        )

        response = admin_client.put(event_detail_url(upcoming_event.id), payload, format="json")

        assert response.status_code == status.HTTP_200_OK
        upcoming_event.refresh_from_db()
        assert upcoming_event.event_code == "EVT-RENAMED-001"
        assert upcoming_event.name == "Renamed Conference"

    def test_admin_cannot_update_event_to_another_events_code(
        self, admin_client, upcoming_event, second_upcoming_event
    ):
        original_code = upcoming_event.event_code
        payload = _valid_event_payload(
            event_code=second_upcoming_event.event_code,
            name="Conflicting Update",
        )

        response = admin_client.put(event_detail_url(upcoming_event.id), payload, format="json")

        assert response.status_code == status.HTTP_400_BAD_REQUEST
        _assert_duplicate_event_code_error(response.data)

        upcoming_event.refresh_from_db()
        assert upcoming_event.event_code == original_code
        assert upcoming_event.name != "Conflicting Update"

    def test_regular_user_cannot_update_event(self, user_client, upcoming_event):
        original_name = upcoming_event.name
        payload = _valid_event_payload(
            event_code=upcoming_event.event_code,
            name="Unauthorized Update",
        )

        response = user_client.put(event_detail_url(upcoming_event.id), payload, format="json")

        assert response.status_code == status.HTTP_403_FORBIDDEN
        upcoming_event.refresh_from_db()
        assert upcoming_event.name == original_name


class TestDeleteEvent:
    def test_admin_can_delete_event(self, admin_client, upcoming_event):
        response = admin_client.delete(event_detail_url(upcoming_event.id))

        assert response.status_code == status.HTTP_204_NO_CONTENT
        assert not Event.objects.filter(id=upcoming_event.id).exists()

    def test_regular_user_cannot_delete_event(self, user_client, upcoming_event):
        response = user_client.delete(event_detail_url(upcoming_event.id))

        assert response.status_code == status.HTTP_403_FORBIDDEN
        assert Event.objects.filter(id=upcoming_event.id).exists()
