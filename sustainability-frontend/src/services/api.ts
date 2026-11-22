import axios from "axios";
import {
  clearTokens,
  getAccessToken,
  getRefreshToken,
  saveAccessToken,
} from "./auth";

// Set VITE_API_URL at build time for deployment (see .env.example). Dev default below.
export const API_URL: string =
  import.meta.env.VITE_API_URL ?? "http://127.0.0.1:8000/api";

// 90 s covers a cold start of the free-tier API (about a minute). A timeout is a network error, never a logout.
const TIMEOUT_MS = 90_000;

export const api = axios.create({ baseURL: API_URL, timeout: TIMEOUT_MS });

api.interceptors.request.use((config) => {
  const token = getAccessToken();
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

// Requests that carry credentials themselves: a 401 there means "wrong credentials", not "expired token".
const AUTH_PATHS = ["/accounts/login/", "/accounts/register/", "/auth/refresh/"];

// One refresh at a time: concurrent 401s wait for the same attempt.
let refreshing: Promise<string> | null = null;

const refreshAccessToken = () => {
  if (!refreshing) {
    refreshing = (async () => {
      const refresh = getRefreshToken();
      if (!refresh) throw new Error("No refresh token");
      const response = await axios.post(
        `${API_URL}/auth/refresh/`,
        { refresh },
        { timeout: TIMEOUT_MS },
      );
      const access = response.data?.access;
      if (!access) throw new Error("Refresh response missing access token");
      saveAccessToken(access);
      return access as string;
    })().finally(() => {
      refreshing = null;
    });
  }
  return refreshing;
};

api.interceptors.response.use(
  (response) => response,
  async (error) => {
    const original = error.config as typeof error.config & {
      _retry?: boolean;
    };
    const isAuthCall = AUTH_PATHS.some((p) => original?.url?.includes(p));

    if (error.response?.status !== 401 || original?._retry || isAuthCall) {
      return Promise.reject(error);
    }
    original._retry = true;

    try {
      const access = await refreshAccessToken();
      original.headers = original.headers ?? {};
      original.headers.Authorization = `Bearer ${access}`;
      return api(original);
    } catch (refreshError) {
      // Log out only when the refresh token is really not valid (401) or missing.
      // A timeout, network error or 5xx (server waking up) keeps the user signed in.
      const status = axios.isAxiosError(refreshError)
        ? refreshError.response?.status
        : undefined;
      const tokenRejected = !axios.isAxiosError(refreshError) || status === 401;
      if (tokenRejected) {
        clearTokens();
        if (window.location.pathname !== "/login") {
          window.location.assign("/login");
        }
      }
      return Promise.reject(refreshError);
    }
  },
);
