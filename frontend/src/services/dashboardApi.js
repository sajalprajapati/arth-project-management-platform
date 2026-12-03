import api from "./api";

export async function fetchDashboardOverview() {
  const response = await api.get("/dashboard/overview");
  return response.data.data;
}

export async function fetchDashboardStats() {
  const response = await api.get("/dashboard/stats");
  return response.data.data;
}
