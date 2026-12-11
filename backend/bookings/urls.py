from django.urls import re_path

from bookings.views import BookEventView

urlpatterns = [
    re_path(r"^events/(?P<pk>\d+)/book/?$", BookEventView.as_view(), name="event-book"),
]
