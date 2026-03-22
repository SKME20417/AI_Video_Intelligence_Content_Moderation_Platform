import { apiClient, clearAuthToken, setAuthToken } from "./client";
import type { TokenResponse } from "@/types";

export async function login(
  email: string,
  password: string
): Promise<TokenResponse> {
  const response = await apiClient.post<TokenResponse>("/auth/login", {
    email,
    password,
  });
  setAuthToken(response.data.access_token);
  return response.data;
}

export function logout(): void {
  clearAuthToken();
  window.location.href = "/login";
}
