import axios from "axios";
import {
  clearTokens,
  getAccessToken,
  getRefreshToken,
  saveAccessToken,
} from "./auth";

export const api = axios.create({
  baseURL: "http://127.0.0.1:8000/api",
});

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
        "http://127.0.0.1:8000/api/auth/refresh/",
        { refresh },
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
      clearTokens();
      if (window.location.pathname !== "/login") {
        window.location.assign("/login");
      }
      return Promise.reject(refreshError);
    }
  },
);
