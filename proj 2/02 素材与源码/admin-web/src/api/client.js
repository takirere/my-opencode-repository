import axios from "axios";
import { Capacitor } from "@capacitor/core";
import { useUiStore } from "../stores/ui";

const configuredApiBase = import.meta.env.VITE_API_BASE || "";
const isNativeApp = Capacitor.isNativePlatform();

function isLocalHost(hostname) {
  return ["localhost", "127.0.0.1", "0.0.0.0"].includes((hostname || "").toLowerCase());
}

function resolveNativeHost() {
  const liveReloadHost = window.location.hostname;
  if (liveReloadHost && !isLocalHost(liveReloadHost)) {
    return liveReloadHost;
  }

  const localLiveReloadTunnel =
    isLocalHost(liveReloadHost) && window.location.protocol === "http:" && Boolean(window.location.port);
  if (localLiveReloadTunnel) {
    return liveReloadHost;
  }

  if (Capacitor.getPlatform() === "ios") {
    return "localhost";
  }

  return "10.0.2.2";
}

function resolveApiBase() {
  if (!isNativeApp) {
    return configuredApiBase || "/api/v1";
  }

  const nativeHost = resolveNativeHost();
  if (!configuredApiBase) {
    return `http://${nativeHost}:8000/api/v1`;
  }

  if (!/^https?:\/\//i.test(configuredApiBase)) {
    return `http://${nativeHost}:8000/api/v1`;
  }

  try {
    const parsed = new URL(configuredApiBase);
    if (isLocalHost(parsed.hostname)) {
      parsed.hostname = nativeHost;
    }
    return parsed.toString().replace(/\/$/, "");
  } catch {
    return `http://${nativeHost}:8000/api/v1`;
  }
}

export const API_BASE = resolveApiBase();
const DEFAULT_TIMEOUT_MS = Number(import.meta.env.VITE_API_TIMEOUT_MS || 30000);
const LONG_TIMEOUT_MS = Number(import.meta.env.VITE_API_LONG_TIMEOUT_MS || 120000);
const PROJECTOR_EXECUTE_TIMEOUT_MS = Number(import.meta.env.VITE_PROJECTOR_EXECUTE_TIMEOUT_MS || 420000);

function isTimeoutError(error) {
  return error?.code === "ECONNABORTED" || /timeout/i.test(error?.message || "");
}

const client = axios.create({
  baseURL: API_BASE,
  timeout: DEFAULT_TIMEOUT_MS,
});

const TOKEN_KEY = "eot_token";
const ROLE_KEY = "eot_role";
const USER_ID_KEY = "eot_user_id";
const USERNAME_KEY = "eot_username";
const ACTIVE_PATIENT_ID_KEY = "eot_active_patient_id";

export function setToken(token) {
  localStorage.setItem(TOKEN_KEY, token);
}

export function setSession(payload) {
  if (payload?.access_token) {
    localStorage.setItem(TOKEN_KEY, payload.access_token);
  }
  if (payload?.role) {
    localStorage.setItem(ROLE_KEY, payload.role);
  }
  if (payload?.user_id) {
    localStorage.setItem(USER_ID_KEY, String(payload.user_id));
  }
  if (payload?.username) {
    localStorage.setItem(USERNAME_KEY, payload.username);
  }
}

export function getToken() {
  return localStorage.getItem(TOKEN_KEY) || "";
}

export function getRole() {
  return localStorage.getItem(ROLE_KEY) || "";
}

export function getUserId() {
  return Number(localStorage.getItem(USER_ID_KEY) || 0);
}

export function getUsername() {
  return localStorage.getItem(USERNAME_KEY) || "";
}

export function getActivePatientId() {
  const value = Number(localStorage.getItem(ACTIVE_PATIENT_ID_KEY) || 1);
  return value > 0 ? value : 1;
}

export function setActivePatientId(patientUserId) {
  const normalized = Number(patientUserId || 1);
  localStorage.setItem(ACTIVE_PATIENT_ID_KEY, String(normalized > 0 ? normalized : 1));
}

export function clearToken() {
  localStorage.removeItem(TOKEN_KEY);
}

export function clearSession() {
  localStorage.removeItem(TOKEN_KEY);
  localStorage.removeItem(ROLE_KEY);
  localStorage.removeItem(USER_ID_KEY);
  localStorage.removeItem(USERNAME_KEY);
}

client.interceptors.request.use((config) => {
  const token = getToken();
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

client.interceptors.response.use(
  (response) => response,
  (error) => {
    const status = error?.response?.status;
    const detail = error?.response?.data?.detail || "";
    const requestId =
      error?.response?.data?.request_id || error?.response?.headers?.["x-request-id"] || "";
    const ui = useUiStore();
    if (status === 401) {
      clearSession();
      ui.showError(`登录状态失效: ${detail || "请重新登录"}`, requestId);
      if (window.location.pathname !== "/login") {
        window.location.href = "/login";
      }
      return Promise.reject(new Error(`登录状态失效: ${detail || "请重新登录"}`));
    }
    if (status >= 400) {
      const msg = detail || error?.response?.data?.message || error?.message || "请求失败";
      ui.showError(msg, requestId);
      return Promise.reject(error);
    }

    if (isTimeoutError(error)) {
      const timeoutMs = Number(error?.config?.timeout || DEFAULT_TIMEOUT_MS);
      const url = error?.config?.url || "unknown";
      ui.showError(`请求超时 (${Math.round(timeoutMs / 1000)}s): ${url}`);
      return Promise.reject(error);
    }

    if (error?.code === "ERR_NETWORK") {
      ui.showError(`网络异常: 无法连接 ${API_BASE}`);
    }

    return Promise.reject(error);
  }
);

export async function login(username, password) {
  const { data } = await client.post("/auth/login", { username, password });
  return data;
}

export async function fetchMe() {
  const { data } = await client.get("/auth/me");
  return data;
}

export async function fetchLinkedPatients() {
  const { data } = await client.get("/auth/linked-patients");
  return data;
}

export async function fetchOverview() {
  const { data } = await client.get("/dashboard/overview");
  return data;
}

export async function fetchTrend(patientUserId = 1, granularity = "day") {
  const { data } = await client.get("/dashboard/trend", {
    params: { patient_user_id: patientUserId, granularity },
  });
  return data;
}

export async function fetchDistribution(patientUserId = 1) {
  const { data } = await client.get("/dashboard/distribution", {
    params: { patient_user_id: patientUserId },
  });
  return data;
}

export async function fetchDashboardCalendar(patientUserId, year, month) {
  const { data } = await client.get("/dashboard/calendar", {
    params: { patient_user_id: patientUserId, year, month },
  });
  return data;
}

export async function fetchDashboardDayDetail(patientUserId, targetDate) {
  const { data } = await client.get("/dashboard/day-detail", {
    params: { patient_user_id: patientUserId, target_date: targetDate },
  });
  return data;
}

export async function fetchDashboardScoreSeries(patientUserId, days = 90) {
  const { data } = await client.get("/dashboard/score-series", {
    params: { patient_user_id: patientUserId, days },
  });
  return data;
}

export async function fetchMediaList(patientUserId = 1) {
  const { data } = await client.get("/media", { params: { patient_user_id: patientUserId } });
  return data;
}

export async function uploadMediaFile(file) {
  const formData = new FormData();
  formData.append("file", file);
  const { data } = await client.post("/media/upload", formData, {
    headers: { "Content-Type": "multipart/form-data" },
  });
  return data;
}

export async function createMedia(payload) {
  const { data } = await client.post("/media", payload);
  return data;
}

export async function createProjectorTask(payload) {
  const { data } = await client.post("/projector/tasks", payload);
  return data;
}

export async function fetchProjectorTask(taskId) {
  const { data } = await client.get(`/projector/tasks/${taskId}`);
  return data;
}

export async function executeProjectorTask(taskId) {
  const { data } = await client.post(`/projector/tasks/${taskId}/execute`);
  return data;
}

export async function postProjectorCallback(payload, callbackToken = "") {
  const headers = callbackToken ? { "X-Callback-Token": callbackToken } : undefined;
  const { data } = await client.post("/projector/callback", payload, { headers });
  return data;
}

export async function fetchLLMConfig() {
  const { data } = await client.get("/system/llm");
  return data;
}

export async function updateLLMConfig(payload) {
  const { data } = await client.post("/system/llm", payload);
  return data;
}

export async function testLLM(text) {
  const { data } = await client.post("/system/llm/test", { text }, { timeout: LONG_TIMEOUT_MS });
  return data;
}

export async function fetchTTSConfig() {
  const { data } = await client.get("/system/tts");
  return data;
}

export async function updateTTSConfig(payload) {
  const { data } = await client.post("/system/tts", payload);
  return data;
}

export async function testTTS(payload) {
  const { data } = await client.post("/system/tts/test", payload, { timeout: LONG_TIMEOUT_MS });
  return data;
}

export async function checkSystemHealth() {
  const { data } = await client.get("/system/health-check", { timeout: LONG_TIMEOUT_MS });
  return data;
}

export async function createMailboxSession(patientUserId) {
  const { data } = await client.post("/mailbox/sessions", { patient_user_id: patientUserId });
  return data;
}

export async function sendMailboxMessage(sessionId, payload) {
  const { data } = await client.post(`/mailbox/sessions/${sessionId}/messages`, payload, {
    timeout: LONG_TIMEOUT_MS,
  });
  return data;
}

export async function transcribeMailboxAudio(file) {
  const formData = new FormData();
  formData.append("file", file);
  const { data } = await client.post("/mailbox/asr", formData, {
    headers: { "Content-Type": "multipart/form-data" },
    timeout: LONG_TIMEOUT_MS,
  });
  return data;
}

export async function completeMailboxSession(sessionId) {
  const { data } = await client.post(`/mailbox/sessions/${sessionId}/complete`);
  return data;
}

export async function fetchMailboxSession(sessionId) {
  const { data } = await client.get(`/mailbox/sessions/${sessionId}`);
  return data;
}

export async function fetchMailboxSessions(patientUserId, page = 1, pageSize = 20) {
  const { data } = await client.get("/mailbox/sessions", {
    params: { patient_user_id: patientUserId, page, page_size: pageSize },
  });
  return data;
}

export async function fetchLatestActiveMailboxSession(patientUserId) {
  const data = await fetchMailboxSessions(patientUserId, 1, 20);
  const items = data.items || [];
  return items.find((x) => x.status === "ACTIVE") || null;
}

export async function fetchCarePlanProfile(patientUserId) {
  const { data } = await client.get("/care-plan/profile", {
    params: { patient_user_id: patientUserId },
  });
  return data;
}

export async function saveCarePlanProfile(payload) {
  const { data } = await client.post("/care-plan/profile", payload);
  return data;
}

export async function bootstrapCarePlan(payload) {
  const { data } = await client.post("/care-plan/bootstrap", payload, {
    timeout: LONG_TIMEOUT_MS,
  });
  return data;
}

export async function refreshWeeklyCarePlan(payload) {
  const { data } = await client.post("/care-plan/weekly-refresh", payload, {
    timeout: LONG_TIMEOUT_MS,
  });
  return data;
}

export async function fetchCurrentCarePlan(patientUserId) {
  const { data } = await client.get("/care-plan/current", {
    params: { patient_user_id: patientUserId },
  });
  return data;
}
