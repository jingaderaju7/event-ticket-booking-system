from django.urls import re_path

from events.views import (
    EventAddSeatsView,
    EventDetailView,
    EventListCreateView,
    EventSearchView,
)

urlpatterns = [
    re_path(r"^events/?$", EventListCreateView.as_view(), name="event-list-create"),
    re_path(r"^events/search/?$", EventSearchView.as_view(), name="event-search"),
    re_path(r"^events/(?P<pk>\d+)/?$", EventDetailView.as_view(), name="event-detail"),
    re_path(
        r"^events/(?P<pk>\d+)/add-seats/?$",
        EventAddSeatsView.as_view(),
        name="event-add-seats",
    ),
]
