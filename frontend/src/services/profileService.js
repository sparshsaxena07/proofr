import { apiClient } from "./apiClient";

export async function getProfile() {
  try {
    const response = await apiClient.get("/api/profile");
    return response.data;
  } catch (err) {
    if (err.response?.status === 404) {
      return null;
    }
    throw err;
  }
}

export async function createProfile(payload) {
  const response = await apiClient.post("/api/profile", payload);
  return response.data;
}

export async function updateProfile(payload) {
  const response = await apiClient.patch("/api/profile", payload);
  return response.data;
}

export async function uploadResume(file, onUploadProgress) {
  const formData = new FormData();
  formData.append("file", file);
  const response = await apiClient.post("/api/profile/resume", formData, {
    headers: { "Content-Type": "multipart/form-data" },
    timeout: 60000,
    onUploadProgress: (progressEvent) => {
      if (!onUploadProgress || !progressEvent.total) return;
      const percent = Math.round(
        (progressEvent.loaded * 100) / progressEvent.total
      );
      onUploadProgress(percent);
    },
  });
  return response.data;
}

export async function extractResume(storedFilename = null) {
  const payload = storedFilename ? { stored_filename: storedFilename } : {};
  const response = await apiClient.post("/api/profile/resume/extract", payload, {
    timeout: 60000,
  });
  return response.data;
}
