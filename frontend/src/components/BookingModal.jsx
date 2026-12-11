import { useEffect, useState } from "react";
import { AlertCircle, Calendar, Loader2, MapPin, Minus, Plus, Ticket, X } from "lucide-react";
import apiClient, { extractApiError } from "../api/client";
import { formatCurrency, formatDateTime } from "../utils/formatters";

export default function BookingModal({ event, onClose, onSuccess }) {
  const [ticketsInput, setTicketsInput] = useState("1");
  const [error, setError] = useState("");
  const [isSubmitting, setIsSubmitting] = useState(false);

  useEffect(() => {
    setTicketsInput("1");
    setError("");
  }, [event?.id]);

  useEffect(() => {
    if (!event) return undefined;
    const handleKeyDown = (e) => {
      if (e.key === "Escape" && !isSubmitting) {
        onClose();
      }
    };
    window.addEventListener("keydown", handleKeyDown);
    return () => window.removeEventListener("keydown", handleKeyDown);
  }, [event, isSubmitting, onClose]);

  if (!event) return null;

  const parsedCount = Number(ticketsInput);
  const isWholeValid =
    ticketsInput.trim() !== "" &&
    Number.isInteger(parsedCount) &&
    parsedCount >= 1 &&
    parsedCount <= event.seats_available;

  const totalPrice = isWholeValid ? Number(event.ticket_price) * parsedCount : 0;

  const adjustTickets = (delta) => {
    const base = Number.isInteger(parsedCount) && parsedCount >= 1 ? parsedCount : 1;
    const next = Math.min(event.seats_available, Math.max(1, base + delta));
    setTicketsInput(String(next));
    setError("");
  };

  const handleInputChange = (e) => {
    const val = e.target.value;
    if (val === "" || /^\d+$/.test(val)) {
      setTicketsInput(val);
      setError("");
    }
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError("");

    if (!isWholeValid) {
      setError(`Please select a whole number between 1 and ${event.seats_available}.`);
      return;
    }

    setIsSubmitting(true);
    try {
      const response = await apiClient.post(`/api/events/${event.id}/book`, {
        tickets: parsedCount,
      });
      onSuccess(response.data, event);
    } catch (err) {
      setError(extractApiError(err, "Unable to complete booking. Please try again."));
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 p-4 backdrop-blur-xs"
      role="dialog"
      aria-modal="true"
      aria-labelledby="booking-modal-title"
      onClick={() => !isSubmitting && onClose()}
    >
      <div
        className="w-full max-w-md rounded-2xl border border-slate-200 bg-white p-6 shadow-2xl"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="flex items-start justify-between gap-4 border-b border-slate-100 pb-4">
          <div>
            <span className="text-xs font-semibold uppercase tracking-wider text-indigo-600">
              {event.event_code}
            </span>
            <h2 id="booking-modal-title" className="mt-0.5 text-xl font-bold text-slate-900">
              Book Tickets
            </h2>
          </div>
          <button
            type="button"
            onClick={onClose}
            disabled={isSubmitting}
            aria-label="Close booking modal"
            className="rounded-lg p-1.5 text-slate-400 hover:bg-slate-100 hover:text-slate-600"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        <div className="mt-4 rounded-xl bg-slate-50 p-4">
          <h3 className="font-semibold text-slate-900">{event.name}</h3>
          <div className="mt-2 space-y-1 text-sm text-slate-600">
            <p className="flex items-center gap-2">
              <MapPin className="h-4 w-4 text-slate-400" />
              {event.venue}
            </p>
            <p className="flex items-center gap-2">
              <Calendar className="h-4 w-4 text-slate-400" />
              {formatDateTime(event.date_time)}
            </p>
          </div>
          <div className="mt-3 flex items-center justify-between border-t border-slate-200/80 pt-3 text-sm">
            <span className="text-slate-600">
              Price per ticket:{" "}
              <strong className="text-slate-900">{formatCurrency(event.ticket_price)}</strong>
            </span>
            <span className="font-medium text-emerald-700">
              {event.seats_available} seats left
            </span>
          </div>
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

        <form onSubmit={handleSubmit} className="mt-5 space-y-5">
          <div>
            <label
              htmlFor="booking-ticket-count"
              className="mb-2 block text-sm font-medium text-slate-700"
            >
              Number of Tickets
            </label>
            <div className="flex items-center gap-3">
              <button
                type="button"
                onClick={() => adjustTickets(-1)}
                disabled={isSubmitting || parsedCount <= 1}
                aria-label="Decrease tickets"
                className="flex h-10 w-10 items-center justify-center rounded-xl border border-slate-300 bg-white text-slate-700 hover:bg-slate-50 disabled:cursor-not-allowed disabled:opacity-40"
              >
                <Minus className="h-4 w-4" />
              </button>

              <input
                id="booking-ticket-count"
                type="number"
                min={1}
                max={event.seats_available}
                step={1}
                value={ticketsInput}
                onChange={handleInputChange}
                className="h-10 w-full rounded-xl border border-slate-300 text-center text-base font-semibold text-slate-900 focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-500/20"
              />

              <button
                type="button"
                onClick={() => adjustTickets(1)}
                disabled={isSubmitting || parsedCount >= event.seats_available}
                aria-label="Increase tickets"
                className="flex h-10 w-10 items-center justify-center rounded-xl border border-slate-300 bg-white text-slate-700 hover:bg-slate-50 disabled:cursor-not-allowed disabled:opacity-40"
              >
                <Plus className="h-4 w-4" />
              </button>
            </div>
          </div>

          <div className="flex items-center justify-between rounded-xl border border-indigo-100 bg-indigo-50/70 px-4 py-3">
            <span className="text-sm font-medium text-indigo-900">Total Price</span>
            <span className="text-xl font-bold text-indigo-700">
              {formatCurrency(totalPrice)}
            </span>
          </div>

          <div className="flex items-center justify-end gap-3 pt-1">
            <button
              type="button"
              onClick={onClose}
              disabled={isSubmitting}
              className="rounded-xl border border-slate-300 bg-white px-4 py-2.5 text-sm font-medium text-slate-700 hover:bg-slate-50"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={isSubmitting || !isWholeValid}
              className="inline-flex items-center gap-2 rounded-xl bg-indigo-600 px-5 py-2.5 text-sm font-semibold text-white shadow-sm transition-colors hover:bg-indigo-700 disabled:cursor-not-allowed disabled:opacity-60"
            >
              {isSubmitting ? (
                <>
                  <Loader2 className="h-4 w-4 animate-spin" />
                  Booking...
                </>
              ) : (
                <>
                  <Ticket className="h-4 w-4" />
                  Confirm Booking
                </>
              )}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
