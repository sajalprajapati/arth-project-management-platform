import api from "./api";

export async function register(payload) {
  const response = await api.post("/auth/register", payload);
  return response.data.data;
}

export async function login(payload) {
  const response = await api.post("/auth/login", payload);
  return response.data.data;
}

export async function logout(refreshToken) {
  const response = await api.post("/auth/logout", { refresh_token: refreshToken });
  return response.data.data;
}

export async function fetchCurrentUser() {
  const response = await api.get("/auth/me");
  return response.data.data;
}

export async function searchUsers(search) {
  const response = await api.get("/auth/users", { params: { search } });
  return response.data.data;
}
