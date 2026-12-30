// Every call to the backend goes through here. Base URL: VITE_API_URL (default http://localhost:8000).
import { sessionStore } from "../store/authStore.js";

export const API_URL = (import.meta.env.VITE_API_URL || "http://localhost:8000").replace(/\/$/, "");

export class ApiError extends Error {
  constructor(status, message) {
    super(message);
    this.status = status;
  }
}

function errorMessage(detail, status) {
  if (typeof detail === "string") return detail;
  if (Array.isArray(detail) && detail[0]?.msg) return `${detail[0].loc?.slice(1).join(".") || "Request"}: ${detail[0].msg}`;
  return `The server answered ${status}`;
}

async function request(method, path, body) {
  const headers = { "Content-Type": "application/json" };
  const token = sessionStore.get()?.access_token;
  if (token) headers.Authorization = `Bearer ${token}`;

  let response;
  try {
    response = await fetch(`${API_URL}/api${path}`, {
      method,
      headers,
      body: body === undefined ? undefined : JSON.stringify(body),
    });
  } catch {
    throw new ApiError(0, `Can't reach the backend at ${API_URL}. Is it running?`);
  }

  if (response.status === 401 && token) sessionStore.clear(); // login expired: back to sign-in
  if (!response.ok) {
    let detail;
    try {
      detail = (await response.json()).detail;
    } catch {
      /* not JSON */
    }
    throw new ApiError(response.status, errorMessage(detail, response.status));
  }
  return response.status === 204 ? null : response.json();
}

const get = (path) => request("GET", path);
const post = (path, body) => request("POST", path, body ?? {});
const put = (path, body) => request("PUT", path, body);
const del = (path) => request("DELETE", path);

export const api = {
  // sign in
  login: (email, password) => post("/auth/login", { email, password }),
  register: (email, password, name) => post("/auth/register", { email, password, name }),

  // agents and models
  agents: () => get("/agents"),
  providers: () => get("/settings/llm/providers"),
  testProvider: (provider) => post("/settings/llm/test", { provider }),
  agentModels: () => get("/settings/agents/llm"),
  setAgentModel: (agent, choice) => put(`/settings/agents/${agent}/llm`, choice),
  resetAgentModel: (agent) => del(`/settings/agents/${agent}/llm`),

  // pipeline
  jobs: (status) => get(`/pipeline/jobs${status ? `?status_filter=${status}` : ""}`),
  job: (id) => get(`/pipeline/jobs/${id}`),
  createJob: (body) => post("/pipeline/jobs", body),
  mediaLink: (id, key, index = 0) => get(`/pipeline/jobs/${id}/media/${key}?index=${index}`),

  // approval desk
  approvalQueue: () => get("/approval/queue"),
  approve: (id) => post(`/approval/${id}/approve`),
  reject: (id, reason) => post(`/approval/${id}/reject`, { reason }),
  requestChanges: (id, notes) => post(`/approval/${id}/changes`, { notes }),

  // integrations
  integrations: () => get("/integrations"),
  connectUrl: (name) => get(`/integrations/${name}/connect`),
  saveCredentials: (name, fields) => put(`/integrations/${name}/credentials`, fields),
  disconnect: (name) => del(`/integrations/${name}`),

  // analytics
  usage: () => get("/analytics/usage"),
  postMetrics: () => get("/analytics/posts"),
  research: (kind) => get(`/analytics/research${kind ? `?kind=${kind}` : ""}`),
};
