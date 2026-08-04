# Task Tracker API Documentation

## Overview

REST API for managing users, tasks, and tags. Built on SQLite with a simple file-based storage.

**Base URL:** `http://127.0.0.1:5000`

**Content-Type:** `application/json; charset=utf-8`

---

## Database Schema

### users
| Column     | Type    | Constraints                |
|------------|---------|----------------------------|
| id         | INTEGER | PRIMARY KEY AUTOINCREMENT  |
| username   | TEXT    | NOT NULL UNIQUE            |
| email      | TEXT    | NOT NULL UNIQUE            |
| created_at | TEXT    | DEFAULT datetime('now')    |

### tasks
| Column      | Type    | Constraints                              |
|-------------|---------|------------------------------------------|
| id          | INTEGER | PRIMARY KEY AUTOINCREMENT                |
| title       | TEXT    | NOT NULL                                 |
| description | TEXT    | DEFAULT ''                               |
| status      | TEXT    | CHECK (todo, in_progress, done)          |
| priority    | INTEGER | CHECK (1-5, 1=highest)                   |
| assignee_id | INTEGER | REFERENCES users(id) ON DELETE SET NULL  |
| created_at  | TEXT    | DEFAULT datetime('now')                  |
| updated_at  | TEXT    | DEFAULT datetime('now')                  |

### tags
| Column | Type    | Constraints               |
|--------|---------|---------------------------|
| id     | INTEGER | PRIMARY KEY AUTOINCREMENT |
| name   | TEXT    | NOT NULL UNIQUE           |

### task_tags (join table)
| Column  | Type    | Constraints                              |
|---------|---------|------------------------------------------|
| task_id | INTEGER | REFERENCES tasks(id) ON DELETE CASCADE   |
| tag_id  | INTEGER | REFERENCES tags(id) ON DELETE CASCADE    |
|         |         | PRIMARY KEY (task_id, tag_id)            |

### Indexes
- `idx_tasks_status` on tasks(status)
- `idx_tasks_priority` on tasks(priority)
- `idx_tasks_assignee` on tasks(assignee_id)
- `idx_task_tags_tag` on task_tags(tag_id)

---

## API Endpoints

### Users

#### `GET /users`
List all users.

**Response 200:**
```json
[
  {"id": 1, "username": "alice", "email": "alice@example.com", "created_at": "2026-08-04 14:00:00"}
]
```

#### `POST /users`
Create a user.

**Body:**
```json
{"username": "alice", "email": "alice@example.com"}
```

**Response 201:** Created user object.

#### `GET /users/<id>`
Get a single user. **404** if not found.

#### `PUT /users/<id>`
Update username and/or email. Partial updates supported.

#### `DELETE /users/<id>`
Delete a user. Assignee references in tasks will be set to NULL.

---

### Tasks

#### `GET /tasks`
List tasks, optionally filtered.

**Query params:** `status` (todo|in_progress|done), `priority` (1-5), `assignee_id` (int)

**Response 200:** Array of task objects, sorted by priority (asc) then created_at (desc).

#### `POST /tasks`
Create a task.

**Body:**
```json
{
  "title": "Fix login bug",
  "description": "Users report 500 on /login",
  "status": "todo",
  "priority": 2,
  "assignee_id": 1
}
```
Only `title` is required. Defaults: status=todo, priority=3, description="", assignee_id=null.

**Response 201:** Created task object.

#### `GET /tasks/<id>`
Get a single task with its tags. **404** if not found.

**Response 200:**
```json
{
  "id": 1,
  "title": "Fix login bug",
  "description": "...",
  "status": "todo",
  "priority": 2,
  "assignee_id": 1,
  "created_at": "...",
  "updated_at": "...",
  "tags": [{"id": 1, "name": "bug"}]
}
```

#### `PUT /tasks/<id>`
Update task fields. Partial updates supported. `updated_at` auto-refreshes.

#### `DELETE /tasks/<id>`
Delete a task and its tag associations (CASCADE).

---

### Tags

#### `GET /tags`
List all tags, sorted by name.

#### `POST /tags`
Create a tag.

**Body:** `{"name": "bug"}`

**Response 201:** Created tag object.

#### `DELETE /tags/<id>`
Delete a tag. Associated task_tags are removed (CASCADE).

---

### Task-Tag Associations

#### `POST /tasks/<id>/tags`
Attach a tag to a task.

**Body:** `{"tag_id": 1}`

Idempotent ¡ª attaching the same tag twice is a no-op.

#### `DELETE /tasks/<id>/tags/<tag_id>`
Detach a tag from a task.

---

## Running the Server

```bash
cd backend
python api.py
# ¡ú Task Tracker API running on http://127.0.0.1:5000
```

The database file `task_tracker.db` is created automatically on first run.
Migrations in `backend/migrations/` are applied in filename order.

---

## Example Flow

```bash
# Create a user
curl -X POST http://127.0.0.1:5000/users \
  -H 'Content-Type: application/json' \
  -d '{"username":"alice","email":"alice@example.com"}'

# Create a task
curl -X POST http://127.0.0.1:5000/tasks \
  -H 'Content-Type: application/json' \
  -d '{"title":"Setup CI/CD","priority":1,"assignee_id":1}'

# Create a tag
curl -X POST http://127.0.0.1:5000/tags \
  -H 'Content-Type: application/json' \
  -d '{"name":"devops"}'

# Attach tag to task
curl -X POST http://127.0.0.1:5000/tasks/1/tags \
  -H 'Content-Type: application/json' \
  -d '{"tag_id":1}'

# List tasks
curl http://127.0.0.1:5000/tasks
```

---

## Error Responses

All errors return JSON with an `error` field:
```json
{"error": "User not found"}
```

HTTP status codes: **200** success, **201** created, **400** bad request, **404** not found, **500** server error.
