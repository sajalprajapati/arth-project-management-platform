import api from "./api";

export async function listProjects() {
  const response = await api.get("/projects");
  return response.data.data;
}

export async function createProject(payload) {
  const response = await api.post("/projects", payload);
  return response.data.data;
}

export async function getProject(projectId) {
  const response = await api.get(`/projects/${projectId}`);
  return response.data.data;
}

export async function updateProject(projectId, payload) {
  const response = await api.put(`/projects/${projectId}`, payload);
  return response.data.data;
}

export async function deleteProject(projectId) {
  const response = await api.delete(`/projects/${projectId}`);
  return response.data.data;
}

export async function listMembers(projectId) {
  const response = await api.get(`/projects/${projectId}/members`);
  return response.data.data;
}

export async function addMember(projectId, payload) {
  const response = await api.post(`/projects/${projectId}/members`, payload);
  return response.data.data;
}

export async function removeMember(projectId, userId) {
  const response = await api.delete(`/projects/${projectId}/members/${userId}`);
  return response.data.data;
}
