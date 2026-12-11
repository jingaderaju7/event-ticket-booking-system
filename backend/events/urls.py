from django.urls import re_path

from events.views import EventDetailView, EventListCreateView

urlpatterns = [
    re_path(r"^events/?$", EventListCreateView.as_view(), name="event-list-create"),
    re_path(r"^events/(?P<pk>\d+)/?$", EventDetailView.as_view(), name="event-detail"),
]
