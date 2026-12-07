import { apiClient } from "./apiClient";

export async function listFounders(params = {}) {
  const cleanParams = Object.fromEntries(
    Object.entries(params).filter(
      ([, value]) => value !== undefined && value !== null && value !== ""
    )
  );
  const response = await apiClient.get("/api/founders", { params: cleanParams });
  return response.data;
}

export async function getFounder(founderId) {
  const response = await apiClient.get(`/api/founders/${founderId}`);
  return response.data;
}

export async function createFounder(payload) {
  const response = await apiClient.post("/api/founders", payload);
  return response.data;
}

export async function updateFounder(founderId, payload) {
  const response = await apiClient.patch(`/api/founders/${founderId}`, payload);
  return response.data;
}

export async function deleteFounder(founderId) {
  await apiClient.delete(`/api/founders/${founderId}`);
}

export async function listFounderEmails(founderId) {
  const response = await apiClient.get(`/api/founders/${founderId}/emails`);
  return response.data;
}

export async function addFounderEmail(founderId, payload) {
  const response = await apiClient.post(
    `/api/founders/${founderId}/emails`,
    payload
  );
  return response.data;
}

export async function updateFounderEmail(founderId, emailId, payload) {
  const response = await apiClient.patch(
    `/api/founders/${founderId}/emails/${emailId}`,
    payload
  );
  return response.data;
}
