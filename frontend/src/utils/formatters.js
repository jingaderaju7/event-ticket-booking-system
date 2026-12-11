export const EVENT_CATEGORIES = [
  { value: "", label: "All Categories" },
  { value: "concert", label: "Concert" },
  { value: "conference", label: "Conference" },
  { value: "sports", label: "Sports" },
  { value: "theatre", label: "Theatre" },
];

export const CATEGORY_BADGE_STYLES = {
  concert: "bg-purple-100 text-purple-800 border-purple-200",
  conference: "bg-sky-100 text-sky-800 border-sky-200",
  sports: "bg-amber-100 text-amber-800 border-amber-200",
  theatre: "bg-rose-100 text-rose-800 border-rose-200",
};

export function getCategoryBadgeClass(category) {
  return (
    CATEGORY_BADGE_STYLES[category?.toLowerCase()] ||
    "bg-slate-100 text-slate-700 border-slate-200"
  );
}

export function formatDateTime(isoString) {
  if (!isoString) return "TBA";
  const date = new Date(isoString);
  if (Number.isNaN(date.getTime())) return isoString;
  return new Intl.DateTimeFormat("en-US", {
    dateStyle: "medium",
    timeStyle: "short",
  }).format(date);
}

export function formatCurrency(amount) {
  const numeric = Number(amount);
  if (Number.isNaN(numeric)) return "$0.00";
  return new Intl.NumberFormat("en-US", {
    style: "currency",
    currency: "USD",
  }).format(numeric);
}

export function extractListPayload(data) {
  if (Array.isArray(data)) return data;
  if (data && Array.isArray(data.results)) return data.results;
  return [];
}
