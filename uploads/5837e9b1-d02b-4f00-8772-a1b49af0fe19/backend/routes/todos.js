const express = require("express");
const { pool } = require("../db/postgres");

const router = express.Router();

// Single hardcoded user until Cognito is added later.
const USER_ID = process.env.USER_ID || "default-user";

// Map a DB row (snake_case) to the API response format (camelCase)
// so the frontend contract stays unchanged.
function mapTodo(row) {
  return {
    userId: row.user_id,
    todoId: row.todo_id,
    title: row.title,
    completed: row.completed,
    dueDate: row.due_date,
    createdAt: row.created_at,
  };
}

// GET /todos — all todos for this user, newest first
router.get("/", async (req, res) => {
  try {
    const result = await pool.query(
      "SELECT * FROM todos WHERE user_id = $1 ORDER BY created_at DESC",
      [USER_ID]
    );
    res.json(result.rows.map(mapTodo));
  } catch (err) {
    console.error("GET /todos error:", err);
    res.status(500).json({ error: "Failed to fetch todos" });
  }
});

// POST /todos — create a new todo
router.post("/", async (req, res) => {
  const { title, dueDate } = req.body;

  if (!title || !title.trim()) {
    return res.status(400).json({ error: "Title is required" });
  }

  try {
    const result = await pool.query(
      `INSERT INTO todos (user_id, title, completed, due_date)
       VALUES ($1, $2, $3, $4)
       RETURNING *`,
      [USER_ID, title.trim(), false, dueDate || null]
    );
    res.status(201).json(mapTodo(result.rows[0]));
  } catch (err) {
    console.error("POST /todos error:", err);
    res.status(500).json({ error: "Failed to create todo" });
  }
});

// PUT /todos/:id — update title, dueDate, and/or completed
router.put("/:id", async (req, res) => {
  const { id } = req.params;
  const { title, dueDate, completed } = req.body;

  const updates = [];
  const values = [];
  let idx = 1;

  if (title !== undefined) {
    if (!title.trim()) {
      return res.status(400).json({ error: "Title cannot be empty" });
    }
    updates.push(`title = $${idx++}`);
    values.push(title.trim());
  }

  if (dueDate !== undefined) {
    updates.push(`due_date = $${idx++}`);
    values.push(dueDate || null);
  }

  if (completed !== undefined) {
    updates.push(`completed = $${idx++}`);
    values.push(Boolean(completed));
  }

  if (updates.length === 0) {
    return res.status(400).json({ error: "No fields to update" });
  }

  // WHERE clause params (user_id, todo_id)
  values.push(USER_ID, id);
  const userIdParam = idx++;
  const todoIdParam = idx++;

  try {
    const result = await pool.query(
      `UPDATE todos SET ${updates.join(", ")}
       WHERE user_id = $${userIdParam} AND todo_id = $${todoIdParam}
       RETURNING *`,
      values
    );

    if (result.rowCount === 0) {
      return res.status(404).json({ error: "Todo not found" });
    }

    res.json(mapTodo(result.rows[0]));
  } catch (err) {
    console.error("PUT /todos/:id error:", err);
    res.status(500).json({ error: "Failed to update todo" });
  }
});

// DELETE /todos/:id
router.delete("/:id", async (req, res) => {
  const { id } = req.params;

  try {
    const result = await pool.query(
      "DELETE FROM todos WHERE user_id = $1 AND todo_id = $2",
      [USER_ID, id]
    );

    if (result.rowCount === 0) {
      return res.status(404).json({ error: "Todo not found" });
    }

    res.status(204).send();
  } catch (err) {
    console.error("DELETE /todos/:id error:", err);
    res.status(500).json({ error: "Failed to delete todo" });
  }
});

module.exports = router;
