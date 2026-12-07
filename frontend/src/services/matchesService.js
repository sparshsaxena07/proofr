import { apiClient } from "./apiClient";

export async function runMatches(payload = {}) {
  const response = await apiClient.post("/api/matches/run", payload);
  return response.data;
}

export async function listMatches(params = {}) {
  const cleanParams = Object.fromEntries(
    Object.entries(params).filter(
      ([, value]) => value !== undefined && value !== null && value !== ""
    )
  );
  const response = await apiClient.get("/api/matches", { params: cleanParams });
  return response.data;
}

export async function getMatch(matchId) {
  const response = await apiClient.get(`/api/matches/${matchId}`);
  return response.data;
}

export async function updateMatchStatus(matchId, status) {
  const response = await apiClient.patch(`/api/matches/${matchId}`, { status });
  return response.data;
}
