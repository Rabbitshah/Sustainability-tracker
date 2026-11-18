// Session = the JWT pair in localStorage. Validity is enforced by the api.ts 401 handling.
const ACCESS = "token";
const REFRESH = "refreshToken";

export const getAccessToken = () => localStorage.getItem(ACCESS);
export const getRefreshToken = () => localStorage.getItem(REFRESH);

export const saveTokens = (access: string, refresh: string) => {
  localStorage.setItem(ACCESS, access);
  localStorage.setItem(REFRESH, refresh);
};

export const saveAccessToken = (access: string) =>
  localStorage.setItem(ACCESS, access);

export const clearTokens = () => {
  localStorage.removeItem(ACCESS);
  localStorage.removeItem(REFRESH);
};

export const isLoggedIn = () => Boolean(getAccessToken() || getRefreshToken());
