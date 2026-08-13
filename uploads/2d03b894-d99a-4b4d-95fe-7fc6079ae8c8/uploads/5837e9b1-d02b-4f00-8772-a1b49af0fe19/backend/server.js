require("dotenv").config();

const express = require("express");
const cors = require("cors");
const fs = require("fs");
const path = require("path");
const todosRouter = require("./routes/todos");
const { pool } = require("./db/postgres");

const app = express();
const PORT = process.env.PORT || 3001;

// CORS lets the React dev server (different port) call this API.
app.use(cors());
app.use(express.json());

app.get("/health", (req, res) => {
  res.json({ status: "ok" });
});

app.use("/todos", todosRouter);

// Initialize the database table on startup
async function initDb() {
  const sqlPath = path.join(__dirname, "db", "init.sql");
  const sql = fs.readFileSync(sqlPath, "utf8");
  await pool.query(sql);
  console.log("Database table ready");
}

initDb()
  .then(() => {
    app.listen(PORT, () => {
      console.log(`Server running on http://localhost:${PORT}`);
    });
  })
  .catch((err) => {
    console.error("Failed to initialize database:", err);
    process.exit(1);
  });
