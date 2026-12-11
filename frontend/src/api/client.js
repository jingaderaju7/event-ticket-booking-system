import axios from "axios";

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || "http://localhost:8000";

export const TOKEN_STORAGE_KEY = "access_token";
export const REFRESH_STORAGE_KEY = "refresh_token";
export const USER_STORAGE_KEY = "user";

const apiClient = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    "Content-Type": "application/json",
  },
});

apiClient.interceptors.request.use(
  (config) => {
    const token = localStorage.getItem(TOKEN_STORAGE_KEY);
    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }
    return config;
  },
  (error) => Promise.reject(error)
);

apiClient.interceptors.response.use(
  (response) => response,
  (error) => {
    const status = error?.response?.status;
    const requestUrl = error?.config?.url || "";
    const isAuthEndpoint =
      requestUrl.includes("/api/auth/login") || requestUrl.includes("/api/auth/register");

    if (status === 401 && !isAuthEndpoint) {
      localStorage.removeItem(TOKEN_STORAGE_KEY);
      localStorage.removeItem(REFRESH_STORAGE_KEY);
      localStorage.removeItem(USER_STORAGE_KEY);
      window.dispatchEvent(new Event("auth:unauthorized"));

      if (window.location.pathname !== "/login") {
        window.location.assign("/login");
      }
    }

    return Promise.reject(error);
  }
);

export function extractApiError(error, fallbackMessage = "Something went wrong. Please try again.") {
  const data = error?.response?.data;
  if (!data) {
    return error?.message || fallbackMessage;
  }
  if (typeof data === "string") {
    return data;
  }
  if (data.detail) {
    return Array.isArray(data.detail) ? data.detail.join(" ") : String(data.detail);
  }
  if (typeof data === "object") {
    const messages = Object.entries(data).flatMap(([field, value]) => {
      const text = Array.isArray(value) ? value.join(" ") : String(value);
      return field === "non_field_errors" ? [text] : [`${field}: ${text}`];
    });
    if (messages.length > 0) {
      return messages.join(" | ");
    }
  }
  return fallbackMessage;
}

export default apiClient;
