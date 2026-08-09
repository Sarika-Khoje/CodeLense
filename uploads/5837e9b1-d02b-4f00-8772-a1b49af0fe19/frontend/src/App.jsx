import { useState, useEffect, useCallback } from "react";
import { getTodos, createTodo, updateTodo, deleteTodo } from "./api";
import TodoForm from "./components/TodoForm";
import TodoList from "./components/TodoList";
import "./App.css";

function App() {
  const [todos, setTodos] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  const loadTodos = useCallback(async () => {
    try {
      setError(null);
      const data = await getTodos();
      setTodos(data);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadTodos();
  }, [loadTodos]);

  async function handleAdd(title, dueDate) {
    const todo = await createTodo(title, dueDate);
    setTodos((prev) => [todo, ...prev]);
  }

  async function handleToggle(id, completed) {
    const updated = await updateTodo(id, { completed });
    setTodos((prev) =>
      prev.map((t) => (t.todoId === id ? updated : t))
    );
  }

  async function handleEdit(id, title, dueDate) {
    const updated = await updateTodo(id, { title, dueDate });
    setTodos((prev) =>
      prev.map((t) => (t.todoId === id ? updated : t))
    );
  }

  async function handleDelete(id) {
    await deleteTodo(id);
    setTodos((prev) => prev.filter((t) => t.todoId !== id));
  }

  return (
    <div className="app">
      <header>
        <h1>Todo App</h1>
        <p className="subtitle">PostgreSQL-powered todo app</p>
      </header>

      <TodoForm onAdd={handleAdd} />

      {error && <p className="error">{error}</p>}

      {loading ? (
        <p className="loading">Loading todos...</p>
      ) : (
        <TodoList
          todos={todos}
          onToggle={handleToggle}
          onEdit={handleEdit}
          onDelete={handleDelete}
        />
      )}
    </div>
  );
}

export default App;
