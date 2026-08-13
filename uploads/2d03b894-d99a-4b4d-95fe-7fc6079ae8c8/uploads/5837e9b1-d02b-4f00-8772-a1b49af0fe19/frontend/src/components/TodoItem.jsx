import { useState } from "react";

function formatDueDate(isoDate) {
  if (!isoDate) return null;
  // dueDate is stored as YYYY-MM-DD; display in a friendly form
  const [year, month, day] = isoDate.split("-");
  return `${month}/${day}/${year}`;
}

function TodoItem({ todo, onToggle, onEdit, onDelete }) {
  const [editing, setEditing] = useState(false);
  const [editTitle, setEditTitle] = useState(todo.title);
  const [editDueDate, setEditDueDate] = useState(todo.dueDate || "");
  const [busy, setBusy] = useState(false);

  async function handleSave() {
    if (!editTitle.trim()) return;
    setBusy(true);
    try {
      await onEdit(todo.todoId, editTitle.trim(), editDueDate || null);
      setEditing(false);
    } finally {
      setBusy(false);
    }
  }

  function handleCancel() {
    setEditTitle(todo.title);
    setEditDueDate(todo.dueDate || "");
    setEditing(false);
  }

  async function handleToggle() {
    setBusy(true);
    try {
      await onToggle(todo.todoId, !todo.completed);
    } finally {
      setBusy(false);
    }
  }

  async function handleDelete() {
    setBusy(true);
    try {
      await onDelete(todo.todoId);
    } catch {
      setBusy(false);
    }
  }

  if (editing) {
    return (
      <li className="todo-item editing">
        <input
          type="text"
          value={editTitle}
          onChange={(e) => setEditTitle(e.target.value)}
          disabled={busy}
          autoFocus
        />
        <input
          type="date"
          value={editDueDate}
          onChange={(e) => setEditDueDate(e.target.value)}
          disabled={busy}
          aria-label="Due date"
        />
        <div className="actions">
          <button onClick={handleSave} disabled={busy || !editTitle.trim()}>
            Save
          </button>
          <button onClick={handleCancel} disabled={busy} className="secondary">
            Cancel
          </button>
        </div>
      </li>
    );
  }

  return (
    <li className={`todo-item ${todo.completed ? "completed" : ""}`}>
      <input
        type="checkbox"
        checked={todo.completed}
        onChange={handleToggle}
        disabled={busy}
        aria-label={`Mark "${todo.title}" as ${todo.completed ? "incomplete" : "complete"}`}
      />
      <div className="todo-content">
        <span className="todo-title">{todo.title}</span>
        {todo.dueDate && (
          <span className="todo-due">Due {formatDueDate(todo.dueDate)}</span>
        )}
      </div>
      <div className="actions">
        <button
          onClick={() => setEditing(true)}
          disabled={busy}
          className="secondary"
        >
          Edit
        </button>
        <button onClick={handleDelete} disabled={busy} className="danger">
          Delete
        </button>
      </div>
    </li>
  );
}

export default TodoItem;
