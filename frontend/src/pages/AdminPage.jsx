import { useCallback, useEffect, useState } from "react";
import {
  AlertCircle,
  Calendar,
  CheckCircle2,
  Edit3,
  Loader2,
  MapPin,
  Plus,
  PlusCircle,
  ShieldCheck,
  Trash2,
  X,
} from "lucide-react";
import apiClient, { extractApiError } from "../api/client";
import AddSeatsModal from "../components/AddSeatsModal";
import DeleteEventModal from "../components/DeleteEventModal";
import EventFormModal from "../components/EventFormModal";
import {
  extractListPayload,
  formatCurrency,
  formatDateTime,
  getCategoryBadgeClass,
} from "../utils/formatters";

export default function AdminPage() {
  const [events, setEvents] = useState([]);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState("");
  const [toast, setToast] = useState("");

  const [isFormOpen, setIsFormOpen] = useState(false);
  const [editingEvent, setEditingEvent] = useState(null);
  const [seatsEvent, setSeatsEvent] = useState(null);
  const [deletingEvent, setDeletingEvent] = useState(null);

  const loadEvents = useCallback(async () => {
    setIsLoading(true);
    setError("");
    try {
      const response = await apiClient.get("/api/events");
      setEvents(extractListPayload(response.data));
    } catch (err) {
      setError(extractApiError(err, "Failed to load events."));
    } finally {
      setIsLoading(false);
    }
  }, []);

  useEffect(() => {
    loadEvents();
  }, [loadEvents]);

  useEffect(() => {
    if (!toast) return undefined;
    const timer = setTimeout(() => setToast(""), 5000);
    return () => clearTimeout(timer);
  }, [toast]);

  const openCreateModal = () => {
    setEditingEvent(null);
    setIsFormOpen(true);
  };

  const openEditModal = (event) => {
    setEditingEvent(event);
    setIsFormOpen(true);
  };

  const handleFormSuccess = (savedEvent, wasEditing) => {
    setIsFormOpen(false);
    setEditingEvent(null);
    setToast(
      wasEditing
        ? `Updated event "${savedEvent.name}".`
        : `Created event "${savedEvent.name}" (${savedEvent.event_code}).`
    );
    loadEvents();
  };

  const handleAddSeatsSuccess = (updatedEvent, addedCount) => {
    setSeatsEvent(null);
    setToast(
      `Added ${addedCount} seats to "${updatedEvent.name}" (${updatedEvent.seats_available} available).`
    );
    loadEvents();
  };

  const handleDeleteSuccess = (deletedEvent) => {
    setDeletingEvent(null);
    setToast(`Deleted event "${deletedEvent.name}".`);
    loadEvents();
  };

  return (
    <main className="mx-auto max-w-7xl px-4 py-8 sm:px-6 lg:px-8">
      <div className="mb-6 flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <div className="flex items-center gap-2 text-indigo-600">
            <ShieldCheck className="h-5 w-5" />
            <span className="text-xs font-bold uppercase tracking-wider">Admin Management</span>
          </div>
          <h1 className="mt-1 text-3xl font-bold tracking-tight text-slate-900">
            Events Inventory
          </h1>
          <p className="mt-1 text-sm text-slate-600">
            Create events, update details, manage seat capacity, or remove events.
          </p>
        </div>

        <button
          type="button"
          onClick={openCreateModal}
          className="inline-flex items-center justify-center gap-2 rounded-xl bg-indigo-600 px-4 py-2.5 text-sm font-semibold text-white shadow-sm transition-colors hover:bg-indigo-700"
        >
          <Plus className="h-4 w-4" />
          Create New Event
        </button>
      </div>

      {toast && (
        <div
          role="status"
          className="mb-6 flex items-center justify-between gap-3 rounded-2xl border border-emerald-200 bg-emerald-50 px-4 py-3.5 text-sm text-emerald-900 shadow-xs"
        >
          <div className="flex items-center gap-2.5">
            <CheckCircle2 className="h-5 w-5 shrink-0 text-emerald-600" />
            <span>{toast}</span>
          </div>
          <button
            type="button"
            onClick={() => setToast("")}
            aria-label="Dismiss notification"
            className="rounded-lg p-1 text-emerald-700 hover:bg-emerald-100"
          >
            <X className="h-4 w-4" />
          </button>
        </div>
      )}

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
          <p className="mt-3 text-sm font-medium">Loading events inventory...</p>
        </div>
      ) : events.length === 0 ? (
        <div className="rounded-2xl border border-dashed border-slate-300 bg-white p-12 text-center">
          <h2 className="text-lg font-semibold text-slate-900">No upcoming events</h2>
          <p className="mt-1 text-sm text-slate-600">
            Create your first upcoming event to make it available for booking.
          </p>
          <button
            type="button"
            onClick={openCreateModal}
            className="mt-4 inline-flex items-center gap-2 rounded-xl bg-indigo-600 px-4 py-2 text-sm font-semibold text-white hover:bg-indigo-700"
          >
            <Plus className="h-4 w-4" />
            Create New Event
          </button>
        </div>
      ) : (
        <>
          <div className="hidden overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-sm md:block">
            <table className="min-w-full divide-y divide-slate-200">
              <thead className="bg-slate-50">
                <tr>
                  <th className="px-5 py-3.5 text-left text-xs font-semibold uppercase tracking-wider text-slate-600">
                    Event
                  </th>
                  <th className="px-5 py-3.5 text-left text-xs font-semibold uppercase tracking-wider text-slate-600">
                    Category
                  </th>
                  <th className="px-5 py-3.5 text-left text-xs font-semibold uppercase tracking-wider text-slate-600">
                    Schedule &amp; Venue
                  </th>
                  <th className="px-5 py-3.5 text-right text-xs font-semibold uppercase tracking-wider text-slate-600">
                    Price
                  </th>
                  <th className="px-5 py-3.5 text-right text-xs font-semibold uppercase tracking-wider text-slate-600">
                    Seats
                  </th>
                  <th className="px-5 py-3.5 text-right text-xs font-semibold uppercase tracking-wider text-slate-600">
                    Actions
                  </th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 bg-white">
                {events.map((event) => (
                  <tr key={event.id} className="hover:bg-slate-50/70">
                    <td className="px-5 py-4">
                      <div className="font-semibold text-slate-900">{event.name}</div>
                      <div className="mt-0.5 font-mono text-xs text-slate-500">
                        {event.event_code}
                      </div>
                    </td>
                    <td className="px-5 py-4">
                      <span
                        className={`inline-flex rounded-full border px-2.5 py-0.5 text-xs font-semibold capitalize ${getCategoryBadgeClass(
                          event.category
                        )}`}
                      >
                        {event.category}
                      </span>
                    </td>
                    <td className="px-5 py-4 text-sm text-slate-600">
                      <div>{formatDateTime(event.date_time)}</div>
                      <div className="text-xs text-slate-500">{event.venue}</div>
                    </td>
                    <td className="px-5 py-4 text-right text-sm font-semibold text-slate-900">
                      {formatCurrency(event.ticket_price)}
                    </td>
                    <td className="px-5 py-4 text-right text-sm">
                      {event.seats_available === 0 ? (
                        <span className="inline-flex rounded-full bg-rose-100 px-2.5 py-0.5 text-xs font-bold text-rose-700">
                          Sold Out (0)
                        </span>
                      ) : (
                        <span className="font-semibold text-slate-800">
                          {event.seats_available}
                        </span>
                      )}
                    </td>
                    <td className="px-5 py-4 text-right">
                      <div className="inline-flex items-center justify-end gap-2">
                        <button
                          type="button"
                          onClick={() => openEditModal(event)}
                          className="inline-flex items-center gap-1 rounded-lg border border-slate-200 bg-white px-2.5 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-100"
                        >
                          <Edit3 className="h-3.5 w-3.5" />
                          Edit
                        </button>
                        <button
                          type="button"
                          onClick={() => setSeatsEvent(event)}
                          className="inline-flex items-center gap-1 rounded-lg border border-emerald-200 bg-emerald-50 px-2.5 py-1.5 text-xs font-medium text-emerald-700 hover:bg-emerald-100"
                        >
                          <PlusCircle className="h-3.5 w-3.5" />
                          Add Seats
                        </button>
                        <button
                          type="button"
                          onClick={() => setDeletingEvent(event)}
                          className="inline-flex items-center gap-1 rounded-lg border border-rose-200 bg-rose-50 px-2.5 py-1.5 text-xs font-medium text-rose-700 hover:bg-rose-100"
                        >
                          <Trash2 className="h-3.5 w-3.5" />
                          Delete
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          <div className="space-y-4 md:hidden">
            {events.map((event) => (
              <article
                key={event.id}
                className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm"
              >
                <div className="flex items-center justify-between gap-2">
                  <span
                    className={`inline-flex rounded-full border px-2.5 py-0.5 text-xs font-semibold capitalize ${getCategoryBadgeClass(
                      event.category
                    )}`}
                  >
                    {event.category}
                  </span>
                  <span className="font-mono text-xs text-slate-500">{event.event_code}</span>
                </div>

                <h2 className="mt-2.5 text-lg font-bold text-slate-900">{event.name}</h2>

                <div className="mt-2 space-y-1 text-sm text-slate-600">
                  <p className="flex items-center gap-1.5">
                    <MapPin className="h-4 w-4 text-slate-400" />
                    {event.venue}
                  </p>
                  <p className="flex items-center gap-1.5">
                    <Calendar className="h-4 w-4 text-slate-400" />
                    {formatDateTime(event.date_time)}
                  </p>
                </div>

                <div className="mt-3 flex items-center justify-between text-sm">
                  <span className="font-bold text-slate-900">
                    {formatCurrency(event.ticket_price)}
                  </span>
                  <span
                    className={
                      event.seats_available === 0
                        ? "font-bold text-rose-600"
                        : "font-medium text-slate-700"
                    }
                  >
                    {event.seats_available} seats
                  </span>
                </div>

                <div className="mt-4 flex flex-wrap gap-2 border-t border-slate-100 pt-3">
                  <button
                    type="button"
                    onClick={() => openEditModal(event)}
                    className="inline-flex flex-1 items-center justify-center gap-1 rounded-lg border border-slate-200 px-3 py-2 text-xs font-medium text-slate-700 hover:bg-slate-50"
                  >
                    <Edit3 className="h-3.5 w-3.5" />
                    Edit
                  </button>
                  <button
                    type="button"
                    onClick={() => setSeatsEvent(event)}
                    className="inline-flex flex-1 items-center justify-center gap-1 rounded-lg border border-emerald-200 bg-emerald-50 px-3 py-2 text-xs font-medium text-emerald-700 hover:bg-emerald-100"
                  >
                    <PlusCircle className="h-3.5 w-3.5" />
                    Add Seats
                  </button>
                  <button
                    type="button"
                    onClick={() => setDeletingEvent(event)}
                    className="inline-flex flex-1 items-center justify-center gap-1 rounded-lg border border-rose-200 bg-rose-50 px-3 py-2 text-xs font-medium text-rose-700 hover:bg-rose-100"
                  >
                    <Trash2 className="h-3.5 w-3.5" />
                    Delete
                  </button>
                </div>
              </article>
            ))}
          </div>
        </>
      )}

      <EventFormModal
        isOpen={isFormOpen}
        event={editingEvent}
        onClose={() => {
          setIsFormOpen(false);
          setEditingEvent(null);
        }}
        onSuccess={handleFormSuccess}
      />

      <AddSeatsModal
        event={seatsEvent}
        onClose={() => setSeatsEvent(null)}
        onSuccess={handleAddSeatsSuccess}
      />

      <DeleteEventModal
        event={deletingEvent}
        onClose={() => setDeletingEvent(null)}
        onSuccess={handleDeleteSuccess}
      />
    </main>
  );
}
