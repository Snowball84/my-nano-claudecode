-- ============================================================================
-- backend/schema.sql
-- Database schema for the Task Tracker API.
--
-- Engine: SQLite 3 (supports foreign keys, CHECK constraints, and indexes)
-- File : backend/task_tracker.db  (created automatically by api.py)
--
-- Tables:
--   users      - people who can be assigned tasks
--   tasks      - core resource with status + priority workflow
--   tags       - free-form labels
--   task_tags  - many-to-many join between tasks and tags
--
-- Conventions:
--   * All timestamps are stored in ISO-8601 UTC text format.
--   * Foreign keys are enforced (PRAGMA foreign_keys = ON per connection).
--   * `status` and `priority` are constrained to valid domain values.
-- ============================================================================

PRAGMA foreign_keys = ON;

-- ----------------------------------------------------------------------------
-- users
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS users (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    username   TEXT NOT NULL UNIQUE,
    email      TEXT NOT NULL UNIQUE,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

-- ----------------------------------------------------------------------------
-- tasks
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS tasks (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    title       TEXT NOT NULL,
    description TEXT NOT NULL DEFAULT '',
    status      TEXT NOT NULL DEFAULT 'todo'
                CHECK (status IN ('todo', 'in_progress', 'done')),
    priority    INTEGER NOT NULL DEFAULT 3
                CHECK (priority BETWEEN 1 AND 5),   -- 1 = highest, 5 = lowest
    assignee_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
    created_at  TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at  TEXT NOT NULL DEFAULT (datetime('now'))
);

-- ----------------------------------------------------------------------------
-- tags
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS tags (
    id   INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE
);

-- ----------------------------------------------------------------------------
-- task_tags (many-to-many join)
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS task_tags (
    task_id INTEGER NOT NULL REFERENCES tasks(id) ON DELETE CASCADE,
    tag_id  INTEGER NOT NULL REFERENCES tags(id) ON DELETE CASCADE,
    PRIMARY KEY (task_id, tag_id)
);

-- ----------------------------------------------------------------------------
-- Indexes
-- ----------------------------------------------------------------------------
-- Frequently filtered by status (dashboard / queue views).
CREATE INDEX IF NOT EXISTS idx_tasks_status ON tasks(status);

-- Frequently filtered/sorted by priority.
CREATE INDEX IF NOT EXISTS idx_tasks_priority ON tasks(priority);

-- Join lookups: "all tasks assigned to user X".
CREATE INDEX IF NOT EXISTS idx_tasks_assignee ON tasks(assignee_id);

-- Reverse join lookups: "all tags for task Y" (task side is covered by the PK).
CREATE INDEX IF NOT EXISTS idx_task_tags_tag ON task_tags(tag_id);
