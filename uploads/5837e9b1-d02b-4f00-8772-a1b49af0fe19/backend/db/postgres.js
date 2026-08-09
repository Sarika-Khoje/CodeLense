const { Pool } = require("pg");

// Connection pool — reads config from env vars so the same code works
// against a local Docker PostgreSQL instance and a real hosted database.
const pool = new Pool({
  host: process.env.PGHOST || "localhost",
  port: parseInt(process.env.PGPORT || "5432", 10),
  database: process.env.PGDATABASE || "todoapp",
  user: process.env.PGUSER || "postgres",
  password: process.env.PGPASSWORD || "postgres",
});

module.exports = { pool };