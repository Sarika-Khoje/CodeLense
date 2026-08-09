-- Table for storing todo items.
-- Run automatically by the server on startup, or manually via scripts/.

CREATE TABLE IF NOT EXISTS todos (
    user_id   TEXT        NOT NULL DEFAULT 'default-user',
    todo_id   UUID        PRIMARY KEY DEFAULT gen_random_uuid(),
    title     TEXT        NOT NULL,
    completed BOOLEAN     NOT NULL DEFAULT FALSE,
    due_date  DATE,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_todos_user_id ON todos(user_id);
