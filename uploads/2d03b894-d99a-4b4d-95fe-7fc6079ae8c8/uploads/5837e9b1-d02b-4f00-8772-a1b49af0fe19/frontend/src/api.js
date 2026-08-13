const API_URL = import.meta.env.VITE_API_URL || "http://localhost:3001";

async function request(path, options = {}) {
  const res = await fetch(`${API_URL}${path}`, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });

  if (res.status === 204) return null;

  const data = await res.json();
  if (!res.ok) {
    throw new Error(data.error || "Request failed");
  }
  return data;
}

export function getTodos() {
  return request("/todos");
}

export function createTodo(title, dueDate) {
  return request("/todos", {
    method: "POST",
    body: JSON.stringify({ title, dueDate: dueDate || null }),
  });
}

export function updateTodo(id, fields) {
  return request(`/todos/${id}`, {
    method: "PUT",
    body: JSON.stringify(fields),
  });
}

export function deleteTodo(id) {
  return request(`/todos/${id}`, { method: "DELETE" });
}
