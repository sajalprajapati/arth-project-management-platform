import axios from "axios";

import { clearSession, readSession, writeSession } from "../utils/storage";

const baseURL = import.meta.env.VITE_API_BASE_URL || "/api";

const api = axios.create({
  baseURL,
  headers: { "Content-Type": "application/json" },
});

let sessionExpiredHandler = null;
let refreshPromise = null;

export function setSessionExpiredHandler(handler) {
  sessionExpiredHandler = handler;
}

api.interceptors.request.use((config) => {
  const { accessToken } = readSession();
  if (accessToken) {
    config.headers.Authorization = `Bearer ${accessToken}`;
  }
  return config;
});

async function refreshAccessToken() {
  const { refreshToken } = readSession();
  if (!refreshToken) return null;

  if (!refreshPromise) {
    refreshPromise = axios
      .post(`${baseURL}/auth/refresh`, { refresh_token: refreshToken })
      .then((response) => {
        const session = response.data.data;
        writeSession({
          accessToken: session.tokens.access_token,
          refreshToken: session.tokens.refresh_token,
          user: session.user,
        });
        return session.tokens.access_token;
      })
      .catch(() => null)
      .finally(() => {
        refreshPromise = null;
      });
  }

  return refreshPromise;
}

api.interceptors.response.use(
  (response) => response,
  async (error) => {
    const originalRequest = error.config || {};
    const status = error.response?.status;
    const isAuthEndpoint = (originalRequest.url || "").includes("/auth/");

    if (status === 401 && !originalRequest.__isRetry && !isAuthEndpoint) {
      originalRequest.__isRetry = true;
      const newToken = await refreshAccessToken();

      if (newToken) {
        originalRequest.headers = {
          ...(originalRequest.headers || {}),
          Authorization: `Bearer ${newToken}`,
        };
        return api(originalRequest);
      }

      clearSession();
      if (sessionExpiredHandler) sessionExpiredHandler();
    }

    return Promise.reject(error);
  },
);

export function extractErrorMessage(error, fallback = "Something went wrong. Please try again.") {
  if (!error) return fallback;
  if (error.response?.data?.error) {
    const payload = error.response.data.error;
    if (Array.isArray(payload.details) && payload.details.length > 0) {
      return payload.details.map((item) => item.message).join(" ");
    }
    return payload.message || fallback;
  }
  if (error.message === "Network Error") {
    return "The server could not be reached. Check that the API is running.";
  }
  return error.message || fallback;
}

export function extractFieldErrors(error) {
  const details = error?.response?.data?.error?.details;
  if (!Array.isArray(details)) return {};
  return details.reduce((accumulator, item) => {
    if (item.field) accumulator[item.field] = item.message;
    return accumulator;
  }, {});
}

export default api;
