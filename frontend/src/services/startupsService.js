import { apiClient } from "./apiClient";

export async function listStartups(params = {}) {
  const cleanParams = Object.fromEntries(
    Object.entries(params).filter(
      ([, value]) => value !== undefined && value !== null && value !== ""
    )
  );
  const response = await apiClient.get("/api/startups", { params: cleanParams });
  return response.data;
}

export async function getStartup(startupId) {
  const response = await apiClient.get(`/api/startups/${startupId}`);
  return response.data;
}

export async function createStartup(payload) {
  const response = await apiClient.post("/api/startups", payload);
  return response.data;
}

export async function updateStartup(startupId, payload) {
  const response = await apiClient.patch(`/api/startups/${startupId}`, payload);
  return response.data;
}

export async function deleteStartup(startupId) {
  await apiClient.delete(`/api/startups/${startupId}`);
}

export async function importStartupsCsv(file) {
  const formData = new FormData();
  formData.append("file", file);
  const response = await apiClient.post("/api/startups/import", formData, {
    headers: { "Content-Type": "multipart/form-data" },
    timeout: 60000,
  });
  return response.data;
}
