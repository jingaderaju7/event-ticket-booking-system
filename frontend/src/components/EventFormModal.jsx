import { useEffect, useState } from "react";
import { AlertCircle, Loader2, Save, X } from "lucide-react";
import apiClient, { extractApiError } from "../api/client";
import { EVENT_CATEGORIES } from "../utils/formatters";

const CATEGORY_OPTIONS = EVENT_CATEGORIES.filter((item) => item.value !== "");

function toDatetimeLocalValue(isoString) {
  if (!isoString) return "";
  const date = new Date(isoString);
  if (Number.isNaN(date.getTime())) return "";
  const offsetMs = date.getTimezoneOffset() * 60000;
  return new Date(date.getTime() - offsetMs).toISOString().slice(0, 16);
}

function buildInitialState(event) {
  if (!event) {
    return {
      event_code: "",
      name: "",
      venue: "",
      category: "concert",
      date_time: "",
      ticket_price: "",
      seats_available: "",
    };
  }
  return {
    event_code: event.event_code || "",
    name: event.name || "",
    venue: event.venue || "",
    category: event.category || "concert",
    date_time: toDatetimeLocalValue(event.date_time),
    ticket_price: String(event.ticket_price ?? ""),
    seats_available: String(event.seats_available ?? ""),
  };
}

export default function EventFormModal({ isOpen, event, onClose, onSuccess }) {
  const isEditing = Boolean(event);
  const [formData, setFormData] = useState(() => buildInitialState(event));
  const [error, setError] = useState("");
  const [isSubmitting, setIsSubmitting] = useState(false);

  useEffect(() => {
    if (isOpen) {
      setFormData(buildInitialState(event));
      setError("");
    }
  }, [isOpen, event]);

  useEffect(() => {
    if (!isOpen) return undefined;
    const handleKeyDown = (e) => {
      if (e.key === "Escape" && !isSubmitting) {
        onClose();
      }
    };
    window.addEventListener("keydown", handleKeyDown);
    return () => window.removeEventListener("keydown", handleKeyDown);
  }, [isOpen, isSubmitting, onClose]);

  if (!isOpen) return null;

  const handleChange = (field) => (e) => {
    setFormData((prev) => ({ ...prev, [field]: e.target.value }));
    setError("");
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError("");

    const eventCode = formData.event_code.trim();
    const name = formData.name.trim();
    const venue = formData.venue.trim();
    const parsedSeats = Number(formData.seats_available);
    const parsedPrice = Number(formData.ticket_price);

    if (!eventCode || !name || !venue || !formData.date_time) {
      setError("Please complete all required fields.");
      return;
    }

    if (Number.isNaN(parsedPrice) || parsedPrice < 0) {
      setError("Ticket price must be a non-negative number.");
      return;
    }

    if (!Number.isInteger(parsedSeats) || parsedSeats < 0) {
      setError("Seats available must be a whole number (0 or greater).");
      return;
    }

    const parsedDate = new Date(formData.date_time);
    if (Number.isNaN(parsedDate.getTime())) {
      setError("Please select a valid date and time.");
      return;
    }

    const payload = {
      event_code: eventCode,
      name,
      venue,
      category: formData.category,
      date_time: parsedDate.toISOString(),
      ticket_price: parsedPrice.toFixed(2),
      seats_available: parsedSeats,
    };

    setIsSubmitting(true);
    try {
      const response = isEditing
        ? await apiClient.put(`/api/events/${event.id}`, payload)
        : await apiClient.post("/api/events", payload);
      onSuccess(response.data, isEditing);
    } catch (err) {
      setError(
        extractApiError(
          err,
          isEditing ? "Failed to update event." : "Failed to create event."
        )
      );
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 p-4 backdrop-blur-xs"
      role="dialog"
      aria-modal="true"
      aria-labelledby="event-form-modal-title"
      onClick={() => !isSubmitting && onClose()}
    >
      <div
        className="max-h-[90vh] w-full max-w-lg overflow-y-auto rounded-2xl border border-slate-200 bg-white p-6 shadow-2xl"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="flex items-center justify-between border-b border-slate-100 pb-4">
          <h2 id="event-form-modal-title" className="text-xl font-bold text-slate-900">
            {isEditing ? "Edit Event" : "Create New Event"}
          </h2>
          <button
            type="button"
            onClick={onClose}
            disabled={isSubmitting}
            aria-label="Close event modal"
            className="rounded-lg p-1.5 text-slate-400 hover:bg-slate-100 hover:text-slate-600"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        {error && (
          <div
            role="alert"
            className="mt-4 flex items-start gap-2.5 rounded-xl border border-rose-200 bg-rose-50 p-3 text-sm text-rose-800"
          >
            <AlertCircle className="mt-0.5 h-4 w-4 shrink-0 text-rose-600" />
            <span>{error}</span>
          </div>
        )}

        <form onSubmit={handleSubmit} className="mt-5 space-y-4" noValidate>
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
            <div>
              <label htmlFor="event-code" className="mb-1 block text-sm font-medium text-slate-700">
                Event Code
              </label>
              <input
                id="event-code"
                type="text"
                required
                value={formData.event_code}
                onChange={handleChange("event_code")}
                placeholder="EVT-101"
                className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm text-slate-900 focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-500/20"
              />
            </div>

            <div>
              <label htmlFor="event-category" className="mb-1 block text-sm font-medium text-slate-700">
                Category
              </label>
              <select
                id="event-category"
                value={formData.category}
                onChange={handleChange("category")}
                className="w-full rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm text-slate-900 focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-500/20"
              >
                {CATEGORY_OPTIONS.map((cat) => (
                  <option key={cat.value} value={cat.value}>
                    {cat.label}
                  </option>
                ))}
              </select>
            </div>
          </div>

          <div>
            <label htmlFor="event-name" className="mb-1 block text-sm font-medium text-slate-700">
              Event Name
            </label>
            <input
              id="event-name"
              type="text"
              required
              value={formData.name}
              onChange={handleChange("name")}
              placeholder="Summer Rock Festival"
              className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm text-slate-900 focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-500/20"
            />
          </div>

          <div>
            <label htmlFor="event-venue" className="mb-1 block text-sm font-medium text-slate-700">
              Venue
            </label>
            <input
              id="event-venue"
              type="text"
              required
              value={formData.venue}
              onChange={handleChange("venue")}
              placeholder="Madison Square Garden"
              className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm text-slate-900 focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-500/20"
            />
          </div>

          <div>
            <label htmlFor="event-datetime" className="mb-1 block text-sm font-medium text-slate-700">
              Date &amp; Time
            </label>
            <input
              id="event-datetime"
              type="datetime-local"
              required
              value={formData.date_time}
              onChange={handleChange("date_time")}
              className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm text-slate-900 focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-500/20"
            />
          </div>

          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
            <div>
              <label htmlFor="event-price" className="mb-1 block text-sm font-medium text-slate-700">
                Ticket Price ($)
              </label>
              <input
                id="event-price"
                type="number"
                min="0"
                step="0.01"
                required
                value={formData.ticket_price}
                onChange={handleChange("ticket_price")}
                placeholder="99.00"
                className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm text-slate-900 focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-500/20"
              />
            </div>

            <div>
              <label htmlFor="event-seats" className="mb-1 block text-sm font-medium text-slate-700">
                Seats Available
              </label>
              <input
                id="event-seats"
                type="number"
                min="0"
                step="1"
                required
                value={formData.seats_available}
                onChange={handleChange("seats_available")}
                placeholder="150"
                className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm text-slate-900 focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-500/20"
              />
            </div>
          </div>

          <div className="flex items-center justify-end gap-3 border-t border-slate-100 pt-4">
            <button
              type="button"
              onClick={onClose}
              disabled={isSubmitting}
              className="rounded-xl border border-slate-300 bg-white px-4 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={isSubmitting}
              className="inline-flex items-center gap-2 rounded-xl bg-indigo-600 px-5 py-2 text-sm font-semibold text-white shadow-sm hover:bg-indigo-700 disabled:opacity-60"
            >
              {isSubmitting ? (
                <>
                  <Loader2 className="h-4 w-4 animate-spin" />
                  Saving...
                </>
              ) : (
                <>
                  <Save className="h-4 w-4" />
                  {isEditing ? "Save Changes" : "Create Event"}
                </>
              )}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
