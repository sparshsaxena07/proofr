import axios from "axios";

export const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL || "http://localhost:8000";

export const apiClient = axios.create({
  baseURL: API_BASE_URL,
  timeout: 15000,
  headers: {
    "Content-Type": "application/json",
  },
});

/**
 * Extract a clear, user-facing error message from FastAPI error responses.
 */
export function extractApiError(err, fallback = "An unexpected error occurred.") {
  if (!err) return fallback;

  if (err.response?.data?.error) {
    const { message, details } = err.response.data.error;
    if (Array.isArray(details) && details.length > 0) {
      const formattedDetails = details
        .map((item) => {
          const fieldPath = Array.isArray(item.loc)
            ? item.loc.filter((part) => part !== "body").join(".")
            : "";
          return fieldPath ? `${fieldPath}: ${item.msg}` : item.msg;
        })
        .join("; ");
      return formattedDetails ? `${message} (${formattedDetails})` : message;
    }
    return message || fallback;
  }

  if (err.response?.data?.detail) {
    return typeof err.response.data.detail === "string"
      ? err.response.data.detail
      : fallback;
  }

  if (err.code === "ERR_NETWORK" || !err.response) {
    return `Unable to reach the Proofr API at ${API_BASE_URL}. Ensure the backend server is running.`;
  }

  return err.message || fallback;
}
