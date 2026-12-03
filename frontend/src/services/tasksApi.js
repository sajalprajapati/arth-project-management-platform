import api from "./api";

export async function listTasks(params) {
  const response = await api.get("/tasks", { params });
  return response.data.data;
}

export async function listProjectTasks(projectId, params) {
  const response = await api.get(`/projects/${projectId}/tasks`, { params });
  return response.data.data;
}

export async function createTask(projectId, payload) {
  const response = await api.post(`/projects/${projectId}/tasks`, payload);
  return response.data.data;
}

export async function getTask(taskId) {
  const response = await api.get(`/tasks/${taskId}`);
  return response.data.data;
}

export async function updateTask(taskId, payload) {
  const response = await api.patch(`/tasks/${taskId}`, payload);
  return response.data.data;
}

export async function deleteTask(taskId) {
  const response = await api.delete(`/tasks/${taskId}`);
  return response.data.data;
}
