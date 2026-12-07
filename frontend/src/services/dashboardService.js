import { apiClient } from "./apiClient";

export async function getHealthStatus() {
  const response = await apiClient.get("/health");
  return response.data;
}

export async function getDashboardSummary() {
  const response = await apiClient.get("/api/dashboard/summary");
  return response.data;
}
