import { apiClient } from "./apiClient";

export async function getGmailStatus() {
  const response = await apiClient.get("/api/gmail/status");
  return response.data;
}

export async function getGmailConnectionUrl() {
  const response = await apiClient.get("/api/gmail/connect");
  return response.data.authorization_url;
}

export async function disconnectGmail() {
  await apiClient.delete("/api/gmail/connection");
}

export async function getSendPreview(draftId, founderEmailId, { useDemoRecipient = false } = {}) {
  const response = await apiClient.get(`/api/gmail/send-preview/${draftId}`, {
    params: {
      founder_email_id: founderEmailId,
      use_demo_recipient: useDemoRecipient,
    },
  });
  return response.data;
}

export async function sendApprovedEmail(draftId, payload) {
  const response = await apiClient.post(`/api/gmail/send/${draftId}`, payload);
  return response.data;
}

export async function getGmailHistory() {
  const response = await apiClient.get("/api/gmail/history");
  return response.data;
}

export function buildGmailComposeUrl({ recipient, subject, body }) {
  const params = new URLSearchParams({
    view: "cm",
    fs: "1",
    to: recipient,
    su: subject,
    body,
  });
  return `https://mail.google.com/mail/?${params.toString()}`;
}

export async function recordGmailComposeOpened(
  draftId,
  founderEmailId,
  { useDemoRecipient = false } = {},
) {
  const response = await apiClient.post(`/api/gmail/compose-opened/${draftId}`, {
    founder_email_id: founderEmailId,
    use_demo_recipient: useDemoRecipient,
  });
  return response.data;
}
