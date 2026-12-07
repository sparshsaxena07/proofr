import { apiClient } from "./apiClient";

export async function generateEmail(payload) {
  const response = await apiClient.post("/api/generated-emails/generate", payload);
  return response.data;
}

export async function updateGeneratedEmail(draftId, payload) {
  const response = await apiClient.patch(`/api/generated-emails/${draftId}`, payload);
  return response.data;
}

export async function regenerateEmail(draftId, payload) {
  const response = await apiClient.post(`/api/generated-emails/${draftId}/regenerate`, payload);
  return response.data;
}

export async function approveEmail(draftId) {
  const response = await apiClient.post(`/api/generated-emails/${draftId}/approve`);
  return response.data;
}
