import { apiClient } from "@/services/apiClient";

/**
 * Auth API wrapper. Token ISSUANCE (login) is a backend concern — the frontend only posts
 * credentials and stores the returned token (no auth business logic here). The `/auth/login`
 * endpoint is added in the backend user-management phase; until then dev uses a pasted token.
 */
export interface LoginResponse {
  access_token: string;
}

export const authService = {
  login: (email: string, password: string) =>
    apiClient.post<LoginResponse>("/auth/login", { email, password }),
  logout: () => apiClient.post<void>("/auth/logout"),
};
