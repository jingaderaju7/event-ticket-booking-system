from datetime import timedelta
from decimal import Decimal

import pytest
from django.contrib.auth import get_user_model
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APIClient

from events.models import Event

pytestmark = pytest.mark.django_db

SEARCH_URL = "/api/events/search"


def _extract_results(data):
    if isinstance(data, dict) and "results" in data:
        return data["results"]
    return data


def _assert_invalid_param_error(data, param_name):
    assert data, f"Expected a clear error payload for invalid '{param_name}'."
    text = str(data).lower()
    assert any(
        kw in text for kw in (param_name.lower(), "invalid", "valid", "format", "number", "date")
    ), f"Expected clear error message for '{param_name}', got: {data}"


@pytest.fixture
def api_client():
    return APIClient()


@pytest.fixture
def regular_user():
    User = get_user_model()
    return User.objects.create_user(
        username="searchuser",
        email="searchuser@example.com",
        password="SearchPassword123!",
    )


@pytest.fixture
def auth_client(regular_user):
    client = APIClient()
    client.force_authenticate(user=regular_user)
    return client


@pytest.fixture
def sample_events():
    base_date = (timezone.now() + timedelta(days=10)).replace(
        hour=18, minute=0, second=0, microsecond=0
    )
    return {
        "rock": Event.objects.create(
            event_code="EVT-SRCH-001",
            name="Summer Rock Festival",
            venue="Madison Square Garden",
            category="concert",
            date_time=base_date,
            ticket_price=Decimal("120.00"),
            seats_available=200,
        ),
        "jazz": Event.objects.create(
            event_code="EVT-SRCH-002",
            name="Midnight Jazz Night",
            venue="Blue Note Arena",
            category="concert",
            date_time=base_date + timedelta(days=5),
            ticket_price=Decimal("60.00"),
            seats_available=100,
        ),
        "tech": Event.objects.create(
            event_code="EVT-SRCH-003",
            name="Global Tech Conference",
            venue="Grand Convention Center",
            category="conference",
            date_time=base_date + timedelta(days=10),
            ticket_price=Decimal("250.00"),
            seats_available=500,
        ),
        "finals": Event.objects.create(
            event_code="EVT-SRCH-004",
            name="National Finals Cup",
            venue="Olympic Arena",
            category="sports",
            date_time=base_date + timedelta(days=15),
            ticket_price=Decimal("90.00"),
            seats_available=1000,
        ),
        "hamlet": Event.objects.create(
            event_code="EVT-SRCH-005",
            name="Hamlet Modern Staging",
            venue="Royal Theatre Hall",
            category="theatre",
            date_time=base_date + timedelta(days=20),
            ticket_price=Decimal("45.00"),
            seats_available=150,
        ),
    }


class TestEventSearchAuth:
    def test_unauthenticated_search_returns_401(self, api_client, sample_events):
        response = api_client.get(SEARCH_URL)
        assert response.status_code == status.HTTP_401_UNAUTHORIZED


class TestEventSearchFilters:
    @pytest.mark.parametrize("query_name", ["rock", "ROCK", "Fest"])
    def test_search_by_name_case_insensitive_partial(self, auth_client, sample_events, query_name):
        response = auth_client.get(SEARCH_URL, {"name": query_name})

        assert response.status_code == status.HTTP_200_OK
        results = _extract_results(response.data)
        returned_codes = [item["event_code"] for item in results]
        assert returned_codes == [sample_events["rock"].event_code]

    @pytest.mark.parametrize("query_venue", ["arena", "ARENA", "blue note"])
    def test_search_by_venue_case_insensitive_partial(self, auth_client, sample_events, query_venue):
        response = auth_client.get(SEARCH_URL, {"venue": query_venue})

        assert response.status_code == status.HTTP_200_OK
        results = _extract_results(response.data)
        returned_codes = {item["event_code"] for item in results}
        if query_venue == "blue note":
            assert returned_codes == {sample_events["jazz"].event_code}
        else:
            assert returned_codes == {
                sample_events["jazz"].event_code,
                sample_events["finals"].event_code,
            }

    @pytest.mark.parametrize("category_query", ["concert", "CONCERT", "Concert"])
    def test_filter_by_category_case_insensitive(self, auth_client, sample_events, category_query):
        response = auth_client.get(SEARCH_URL, {"category": category_query})

        assert response.status_code == status.HTTP_200_OK
        results = _extract_results(response.data)
        returned_codes = {item["event_code"] for item in results}
        assert returned_codes == {
            sample_events["rock"].event_code,
            sample_events["jazz"].event_code,
        }

    def test_filter_by_start_date_only(self, auth_client, sample_events):
        start_date = sample_events["tech"].date_time.date().isoformat()
        response = auth_client.get(SEARCH_URL, {"start_date": start_date})

        assert response.status_code == status.HTTP_200_OK
        results = _extract_results(response.data)
        returned_codes = {item["event_code"] for item in results}
        assert returned_codes == {
            sample_events["tech"].event_code,
            sample_events["finals"].event_code,
            sample_events["hamlet"].event_code,
        }

    def test_filter_by_end_date_only(self, auth_client, sample_events):
        end_date = sample_events["jazz"].date_time.date().isoformat()
        response = auth_client.get(SEARCH_URL, {"end_date": end_date})

        assert response.status_code == status.HTTP_200_OK
        results = _extract_results(response.data)
        returned_codes = {item["event_code"] for item in results}
        assert returned_codes == {
            sample_events["rock"].event_code,
            sample_events["jazz"].event_code,
        }

    def test_filter_by_date_range_start_and_end(self, auth_client, sample_events):
        start_date = sample_events["jazz"].date_time.date().isoformat()
        end_date = sample_events["finals"].date_time.date().isoformat()

        response = auth_client.get(
            SEARCH_URL,
            {"start_date": start_date, "end_date": end_date},
        )

        assert response.status_code == status.HTTP_200_OK
        results = _extract_results(response.data)
        returned_codes = {item["event_code"] for item in results}
        assert returned_codes == {
            sample_events["jazz"].event_code,
            sample_events["tech"].event_code,
            sample_events["finals"].event_code,
        }

    def test_filter_by_min_price_only(self, auth_client, sample_events):
        response = auth_client.get(SEARCH_URL, {"min_price": "120.00"})

        assert response.status_code == status.HTTP_200_OK
        results = _extract_results(response.data)
        returned_codes = {item["event_code"] for item in results}
        assert returned_codes == {
            sample_events["rock"].event_code,
            sample_events["tech"].event_code,
        }

    def test_filter_by_max_price_only(self, auth_client, sample_events):
        response = auth_client.get(SEARCH_URL, {"max_price": "60.00"})

        assert response.status_code == status.HTTP_200_OK
        results = _extract_results(response.data)
        returned_codes = {item["event_code"] for item in results}
        assert returned_codes == {
            sample_events["jazz"].event_code,
            sample_events["hamlet"].event_code,
        }

    def test_filter_by_price_range_min_and_max(self, auth_client, sample_events):
        response = auth_client.get(
            SEARCH_URL,
            {"min_price": "60.00", "max_price": "120.00"},
        )

        assert response.status_code == status.HTTP_200_OK
        results = _extract_results(response.data)
        returned_codes = {item["event_code"] for item in results}
        assert returned_codes == {
            sample_events["rock"].event_code,
            sample_events["jazz"].event_code,
            sample_events["finals"].event_code,
        }

    def test_combine_multiple_filters(self, auth_client, sample_events):
        response = auth_client.get(
            SEARCH_URL,
            {
                "category": "CONCERT",
                "min_price": "50",
                "max_price": "100",
                "venue": "arena",
            },
        )

        assert response.status_code == status.HTTP_200_OK
        results = _extract_results(response.data)
        returned_codes = [item["event_code"] for item in results]
        assert returned_codes == [sample_events["jazz"].event_code]

    def test_no_matching_events_returns_empty_list(self, auth_client, sample_events):
        response = auth_client.get(
            SEARCH_URL,
            {"name": "NonExistentEventXYZ", "min_price": "9999"},
        )

        assert response.status_code == status.HTTP_200_OK
        results = _extract_results(response.data)
        assert results == []


class TestEventSearchValidation:
    @pytest.mark.parametrize(
        "param_name,bad_value",
        [
            ("start_date", "not-a-date"),
            ("start_date", "2026-99-99"),
            ("end_date", "invalid-date"),
            ("min_price", "abc"),
            ("max_price", "12.34.56"),
        ],
    )
    def test_invalid_date_or_price_params_return_400(
        self, auth_client, sample_events, param_name, bad_value
    ):
        response = auth_client.get(SEARCH_URL, {param_name: bad_value})

        assert response.status_code == status.HTTP_400_BAD_REQUEST
        _assert_invalid_param_error(response.data, param_name)
