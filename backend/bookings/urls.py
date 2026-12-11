from django.urls import re_path

from bookings.views import BookEventView, CancelBookingView, MyBookingsView

urlpatterns = [
    re_path(r"^events/(?P<pk>\d+)/book/?$", BookEventView.as_view(), name="event-book"),
    re_path(r"^bookings/me/?$", MyBookingsView.as_view(), name="my-bookings"),
    re_path(r"^bookings/(?P<pk>\d+)/cancel/?$", CancelBookingView.as_view(), name="booking-cancel"),
]
