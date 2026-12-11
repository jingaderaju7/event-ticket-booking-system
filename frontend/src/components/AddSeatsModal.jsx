import { useEffect, useState } from "react";
import { AlertCircle, Loader2, PlusCircle, X } from "lucide-react";
import apiClient, { extractApiError } from "../api/client";

export default function AddSeatsModal({ event, onClose, onSuccess }) {
  const [seatsInput, setSeatsInput] = useState("10");
  const [error, setError] = useState("");
  const [isSubmitting, setIsSubmitting] = useState(false);

  useEffect(() => {
    setSeatsInput("10");
    setError("");
  }, [event?.id]);

  if (!event) return null;

  const parsedSeats = Number(seatsInput);
  const isValid = seatsInput.trim() !== "" && Number.isInteger(parsedSeats) && parsedSeats >= 1;

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError("");

    if (!isValid) {
      setError("Please enter a whole number of seats (1 or greater).");
      return;
    }

    setIsSubmitting(true);
    try {
      const response = await apiClient.post(`/api/events/${event.id}/add-seats`, {
        seats: parsedSeats,
      });
      onSuccess(response.data, parsedSeats);
    } catch (err) {
      setError(extractApiError(err, "Failed to add seats."));
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 p-4 backdrop-blur-xs"
      role="dialog"
      aria-modal="true"
      aria-labelledby="add-seats-modal-title"
      onClick={() => !isSubmitting && onClose()}
    >
      <div
        className="w-full max-w-sm rounded-2xl border border-slate-200 bg-white p-6 shadow-2xl"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="flex items-start justify-between border-b border-slate-100 pb-3">
          <div>
            <span className="font-mono text-xs font-medium text-slate-500">
              {event.event_code}
            </span>
            <h2 id="add-seats-modal-title" className="text-lg font-bold text-slate-900">
              Add Seats
            </h2>
          </div>
          <button
            type="button"
            onClick={onClose}
            disabled={isSubmitting}
            aria-label="Close add seats modal"
            className="rounded-lg p-1 text-slate-400 hover:bg-slate-100 hover:text-slate-600"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        <p className="mt-3 text-sm text-slate-600">
          Adding capacity to <strong className="text-slate-900">{event.name}</strong> (currently{" "}
          <strong>{event.seats_available}</strong> seats available).
        </p>

        {error && (
          <div
            role="alert"
            className="mt-3 flex items-start gap-2 rounded-xl border border-rose-200 bg-rose-50 p-3 text-sm text-rose-800"
          >
            <AlertCircle className="mt-0.5 h-4 w-4 shrink-0 text-rose-600" />
            <span>{error}</span>
          </div>
        )}

        <form onSubmit={handleSubmit} className="mt-4 space-y-4">
          <div>
            <label htmlFor="add-seats-count" className="mb-1 block text-sm font-medium text-slate-700">
              Seats to Add
            </label>
            <input
              id="add-seats-count"
              type="number"
              min="1"
              step="1"
              value={seatsInput}
              onChange={(e) => {
                const val = e.target.value;
                if (val === "" || /^\d+$/.test(val)) {
                  setSeatsInput(val);
                  setError("");
                }
              }}
              className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm font-semibold text-slate-900 focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-500/20"
            />
          </div>

          <div className="flex items-center justify-end gap-2.5 pt-1">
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
              disabled={isSubmitting || !isValid}
              className="inline-flex items-center gap-1.5 rounded-xl bg-emerald-600 px-4 py-2 text-sm font-semibold text-white shadow-sm hover:bg-emerald-700 disabled:opacity-60"
            >
              {isSubmitting ? (
                <>
                  <Loader2 className="h-4 w-4 animate-spin" />
                  Adding...
                </>
              ) : (
                <>
                  <PlusCircle className="h-4 w-4" />
                  Add Seats
                </>
              )}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
