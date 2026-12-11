import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  AlertCircle,
  Calendar,
  CheckCircle2,
  Loader2,
  MapPin,
  RotateCcw,
  Search,
  SlidersHorizontal,
  Ticket,
  Users,
  X,
} from "lucide-react";
import apiClient, { extractApiError } from "../api/client";
import BookingModal from "../components/BookingModal";
import {
  EVENT_CATEGORIES,
  extractListPayload,
  formatCurrency,
  formatDateTime,
  getCategoryBadgeClass,
} from "../utils/formatters";

const INITIAL_FILTERS = {
  name: "",
  venue: "",
  category: "",
  start_date: "",
  end_date: "",
  min_price: "",
  max_price: "",
};

function buildSearchParams(filters) {
  const params = {};
  Object.entries(filters).forEach(([key, value]) => {
    const trimmed = typeof value === "string" ? value.trim() : value;
    if (trimmed !== "" && trimmed !== null && trimmed !== undefined) {
      params[key] = trimmed;
    }
  });
  return params;
}

export default function EventsDashboard() {
  const [events, setEvents] = useState([]);
  const [filters, setFilters] = useState(INITIAL_FILTERS);
  const [activeFilters, setActiveFilters] = useState(INITIAL_FILTERS);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState("");
  const [successMessage, setSuccessMessage] = useState("");
  const [selectedEvent, setSelectedEvent] = useState(null);

  const loadEvents = useCallback(async (filterValues = INITIAL_FILTERS) => {
    setIsLoading(true);
    setError("");
    try {
      const params = buildSearchParams(filterValues);
      const hasParams = Object.keys(params).length > 0;
      const response = hasParams
        ? await apiClient.get("/api/events/search", { params })
        : await apiClient.get("/api/events");
      setEvents(extractListPayload(response.data));
    } catch (err) {
      setError(extractApiError(err, "Failed to load upcoming events."));
    } finally {
      setIsLoading(false);
    }
  }, []);

  useEffect(() => {
    loadEvents(INITIAL_FILTERS);
  }, [loadEvents]);

  const handleFilterChange = (field) => (e) => {
    setFilters((prev) => ({ ...prev, [field]: e.target.value }));
  };

  const handleSearchSubmit = (e) => {
    e.preventDefault();
    setActiveFilters(filters);
    loadEvents(filters);
  };

  const handleResetFilters = () => {
    setFilters(INITIAL_FILTERS);
    setActiveFilters(INITIAL_FILTERS);
    loadEvents(INITIAL_FILTERS);
  };

  const handleBookingSuccess = (bookingData, bookedEvent) => {
    setSelectedEvent(null);
    setSuccessMessage(
      `Booked ${bookingData.tickets} ticket${bookingData.tickets > 1 ? "s" : ""} for "${bookedEvent.name}" (${formatCurrency(bookingData.total_price)}).`
    );
    loadEvents(activeFilters);
  };

  const hasActiveFilters = Object.keys(buildSearchParams(activeFilters)).length > 0;

  return (
    <main className="mx-auto max-w-7xl px-4 py-8 sm:px-6 lg:px-8">
      <div className="mb-6 flex flex-col gap-2 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <h1 className="text-3xl font-bold tracking-tight text-slate-900">
            Upcoming Events
          </h1>
          <p className="mt-1 text-sm text-slate-600">
            Discover concerts, conferences, sports, and live theatre near you.
          </p>
        </div>
        <span className="text-sm font-medium text-slate-500">
          {!isLoading && `${events.length} event${events.length === 1 ? "" : "s"} found`}
        </span>
      </div>

      {successMessage && (
        <div
          role="status"
          className="mb-6 flex items-center justify-between gap-3 rounded-2xl border border-emerald-200 bg-emerald-50 px-4 py-3.5 text-sm text-emerald-900 shadow-xs"
        >
          <div className="flex items-center gap-2.5">
            <CheckCircle2 className="h-5 w-5 shrink-0 text-emerald-600" />
            <span>
              {successMessage}{" "}
              <Link to="/my-bookings" className="font-semibold underline hover:text-emerald-700">
                View My Bookings
              </Link>
            </span>
          </div>
          <button
            type="button"
            onClick={() => setSuccessMessage("")}
            aria-label="Dismiss success message"
            className="rounded-lg p-1 text-emerald-700 hover:bg-emerald-100"
          >
            <X className="h-4 w-4" />
          </button>
        </div>
      )}

      <section
        aria-label="Search and filter events"
        className="mb-8 rounded-2xl border border-slate-200 bg-white p-5 shadow-sm"
      >
        <div className="mb-4 flex items-center gap-2 text-sm font-semibold text-slate-800">
          <SlidersHorizontal className="h-4 w-4 text-indigo-600" />
          <span>Search & Filter Events</span>
        </div>

        <form onSubmit={handleSearchSubmit} className="space-y-4">
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
            <div>
              <label htmlFor="filter-name" className="mb-1 block text-xs font-medium text-slate-600">
                Event Name
              </label>
              <div className="relative">
                <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
                <input
                  id="filter-name"
                  type="text"
                  value={filters.name}
                  onChange={handleFilterChange("name")}
                  placeholder="Search by name..."
                  className="w-full rounded-xl border border-slate-300 bg-white py-2 pl-9 pr-3 text-sm text-slate-900 placeholder:text-slate-400 focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-500/20"
                />
              </div>
            </div>

            <div>
              <label htmlFor="filter-venue" className="mb-1 block text-xs font-medium text-slate-600">
                Venue
              </label>
              <div className="relative">
                <MapPin className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
                <input
                  id="filter-venue"
                  type="text"
                  value={filters.venue}
                  onChange={handleFilterChange("venue")}
                  placeholder="Search by venue..."
                  className="w-full rounded-xl border border-slate-300 bg-white py-2 pl-9 pr-3 text-sm text-slate-900 placeholder:text-slate-400 focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-500/20"
                />
              </div>
            </div>

            <div>
              <label htmlFor="filter-category" className="mb-1 block text-xs font-medium text-slate-600">
                Category
              </label>
              <select
                id="filter-category"
                value={filters.category}
                onChange={handleFilterChange("category")}
                className="w-full rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm text-slate-900 focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-500/20"
              >
                {EVENT_CATEGORIES.map((cat) => (
                  <option key={cat.value || "all"} value={cat.value}>
                    {cat.label}
                  </option>
                ))}
              </select>
            </div>

            <div className="grid grid-cols-2 gap-2">
              <div>
                <label htmlFor="filter-min-price" className="mb-1 block text-xs font-medium text-slate-600">
                  Min Price ($)
                </label>
                <input
                  id="filter-min-price"
                  type="number"
                  min="0"
                  step="0.01"
                  value={filters.min_price}
                  onChange={handleFilterChange("min_price")}
                  placeholder="0"
                  className="w-full rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm text-slate-900 placeholder:text-slate-400 focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-500/20"
                />
              </div>
              <div>
                <label htmlFor="filter-max-price" className="mb-1 block text-xs font-medium text-slate-600">
                  Max Price ($)
                </label>
                <input
                  id="filter-max-price"
                  type="number"
                  min="0"
                  step="0.01"
                  value={filters.max_price}
                  onChange={handleFilterChange("max_price")}
                  placeholder="500"
                  className="w-full rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm text-slate-900 placeholder:text-slate-400 focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-500/20"
                />
              </div>
            </div>
          </div>

          <div className="flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
            <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 sm:w-96">
              <div>
                <label htmlFor="filter-start-date" className="mb-1 block text-xs font-medium text-slate-600">
                  Start Date
                </label>
                <input
                  id="filter-start-date"
                  type="date"
                  value={filters.start_date}
                  onChange={handleFilterChange("start_date")}
                  className="w-full rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm text-slate-900 focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-500/20"
                />
              </div>
              <div>
                <label htmlFor="filter-end-date" className="mb-1 block text-xs font-medium text-slate-600">
                  End Date
                </label>
                <input
                  id="filter-end-date"
                  type="date"
                  value={filters.end_date}
                  onChange={handleFilterChange("end_date")}
                  className="w-full rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm text-slate-900 focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-500/20"
                />
              </div>
            </div>

            <div className="flex items-center gap-2.5">
              <button
                type="button"
                onClick={handleResetFilters}
                className="inline-flex items-center gap-1.5 rounded-xl border border-slate-300 bg-white px-4 py-2 text-sm font-medium text-slate-700 transition-colors hover:bg-slate-50"
              >
                <RotateCcw className="h-4 w-4" />
                Reset Filters
              </button>
              <button
                type="submit"
                className="inline-flex items-center gap-1.5 rounded-xl bg-indigo-600 px-5 py-2 text-sm font-semibold text-white shadow-sm transition-colors hover:bg-indigo-700"
              >
                <Search className="h-4 w-4" />
                Apply Filters
              </button>
            </div>
          </div>
        </form>
      </section>

      {error && (
        <div
          role="alert"
          className="mb-6 flex items-start gap-2.5 rounded-2xl border border-rose-200 bg-rose-50 p-4 text-sm text-rose-800"
        >
          <AlertCircle className="mt-0.5 h-5 w-5 shrink-0 text-rose-600" />
          <span>{error}</span>
        </div>
      )}

      {isLoading ? (
        <div className="flex min-h-[260px] flex-col items-center justify-center rounded-2xl border border-slate-200 bg-white p-12 text-slate-500">
          <Loader2 className="h-8 w-8 animate-spin text-indigo-600" />
          <p className="mt-3 text-sm font-medium">Loading upcoming events...</p>
        </div>
      ) : events.length === 0 ? (
        <div className="flex flex-col items-center justify-center rounded-2xl border border-dashed border-slate-300 bg-white p-12 text-center">
          <Ticket className="h-10 w-10 text-slate-300" />
          <h2 className="mt-3 text-lg font-semibold text-slate-900">No matching events found</h2>
          <p className="mt-1 max-w-md text-sm text-slate-600">
            {hasActiveFilters
              ? "Try adjusting or resetting your search filters to see more upcoming events."
              : "There are no upcoming events scheduled at the moment."}
          </p>
          {hasActiveFilters && (
            <button
              type="button"
              onClick={handleResetFilters}
              className="mt-4 inline-flex items-center gap-1.5 rounded-xl bg-indigo-600 px-4 py-2 text-sm font-semibold text-white hover:bg-indigo-700"
            >
              <RotateCcw className="h-4 w-4" />
              Reset Filters
            </button>
          )}
        </div>
      ) : (
        <div className="grid grid-cols-1 gap-6 md:grid-cols-2 lg:grid-cols-3">
          {events.map((event) => {
            const isSoldOut = event.seats_available === 0;
            const hasStarted = new Date(event.date_time) <= new Date();
            const isBookDisabled = isSoldOut || hasStarted;

            return (
              <article
                key={event.id}
                className="flex flex-col justify-between rounded-2xl border border-slate-200 bg-white p-6 shadow-sm transition-shadow hover:shadow-md"
              >
                <div>
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <span
                      className={`inline-flex items-center rounded-full border px-2.5 py-0.5 text-xs font-semibold capitalize ${getCategoryBadgeClass(
                        event.category
                      )}`}
                    >
                      {event.category}
                    </span>

                    <div className="flex items-center gap-2">
                      {isSoldOut && (
                        <span className="inline-flex items-center rounded-full bg-rose-100 px-2.5 py-0.5 text-xs font-bold uppercase tracking-wide text-rose-700">
                          Sold Out
                        </span>
                      )}
                      <span className="rounded-md bg-slate-100 px-2 py-0.5 font-mono text-xs font-medium text-slate-600">
                        {event.event_code}
                      </span>
                    </div>
                  </div>

                  <h2 className="mt-3 text-lg font-bold text-slate-900">{event.name}</h2>

                  <div className="mt-3 space-y-2 text-sm text-slate-600">
                    <p className="flex items-center gap-2">
                      <MapPin className="h-4 w-4 shrink-0 text-slate-400" />
                      <span>{event.venue}</span>
                    </p>
                    <p className="flex items-center gap-2">
                      <Calendar className="h-4 w-4 shrink-0 text-slate-400" />
                      <span>{formatDateTime(event.date_time)}</span>
                    </p>
                    <p className="flex items-center gap-2">
                      <Users className="h-4 w-4 shrink-0 text-slate-400" />
                      <span
                        className={
                          isSoldOut
                            ? "font-semibold text-rose-600"
                            : "font-medium text-slate-700"
                        }
                      >
                        {isSoldOut
                          ? "0 seats available"
                          : `${event.seats_available} seats available`}
                      </span>
                    </p>
                  </div>
                </div>

                <div className="mt-6 flex items-center justify-between border-t border-slate-100 pt-4">
                  <div>
                    <span className="block text-xs text-slate-500">Ticket Price</span>
                    <span className="text-xl font-bold text-slate-900">
                      {formatCurrency(event.ticket_price)}
                    </span>
                  </div>

                  <button
                    type="button"
                    disabled={isBookDisabled}
                    onClick={() => setSelectedEvent(event)}
                    className={`inline-flex items-center gap-2 rounded-xl px-4 py-2.5 text-sm font-semibold transition-colors ${
                      isBookDisabled
                        ? "cursor-not-allowed bg-slate-100 text-slate-400"
                        : "bg-indigo-600 text-white shadow-sm hover:bg-indigo-700"
                    }`}
                  >
                    <Ticket className="h-4 w-4" />
                    {isSoldOut ? "Sold Out" : hasStarted ? "Started" : "Book"}
                  </button>
                </div>
              </article>
            );
          })}
        </div>
      )}

      <BookingModal
        event={selectedEvent}
        onClose={() => setSelectedEvent(null)}
        onSuccess={handleBookingSuccess}
      />
    </main>
  );
}
