"""REST API for the Task Tracker.

Endpoints:
  GET    /users          ¡ª list all users
  POST   /users          ¡ª create a user
  GET    /users/<id>     ¡ª get a user
  PUT    /users/<id>     ¡ª update a user
  DELETE /users/<id>     ¡ª delete a user

  GET    /tasks          ¡ª list tasks (optional ?status=&priority=&assignee_id=)
  POST   /tasks          ¡ª create a task
  GET    /tasks/<id>     ¡ª get a task
  PUT    /tasks/<id>     ¡ª update a task
  DELETE /tasks/<id>     ¡ª delete a task

  GET    /tags           ¡ª list all tags
  POST   /tags           ¡ª create a tag
  DELETE /tags/<id>      ¡ª delete a tag

  POST   /tasks/<id>/tags ¡ª attach a tag to a task
  DELETE /tasks/<id>/tags/<tag_id> ¡ª detach a tag

Usage:
    python backend/api.py          # starts dev server on http://127.0.0.1:5000
"""

from __future__ import annotations

import json
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs
from pathlib import Path

from db import get_connection, init_db

# ©¤©¤ helpers ©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤

def json_response(handler, data, status=200):
	body = json.dumps(data, ensure_ascii=False, indent=2, default=str)
	handler.send_response(status)
	handler.send_header('Content-Type', 'application/json; charset=utf-8')
	handler.send_header('Access-Control-Allow-Origin', '*')
	handler.end_headers()
	handler.wfile.write(body.encode('utf-8'))


def read_body(handler) -> dict:
	length = int(handler.headers.get('Content-Length', 0))
	if not length:
		return {}
	return json.loads(handler.rfile.read(length))


def parse_path(path: str) -> tuple[list[str], dict[str, list[str]]]:
	parsed = urlparse(path)
	parts = [p for p in parsed.path.strip('/').split('/') if p]
	return parts, parse_qs(parsed.query)


# ©¤©¤ handler ©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤

class TaskTrackerAPI(BaseHTTPRequestHandler):

	def do_OPTIONS(self):
		self.send_response(204)
		self.send_header('Access-Control-Allow-Origin', '*')
		self.send_header('Access-Control-Allow-Methods', 'GET,POST,PUT,DELETE,OPTIONS')
		self.send_header('Access-Control-Allow-Headers', 'Content-Type')
		self.end_headers()

	def do_GET(self):
		parts, qs = parse_path(self.path)
		con = get_connection()

		try:
			# GET /users
			if parts == ['users']:
				rows = con.execute('SELECT * FROM users ORDER BY id').fetchall()
				json_response(self, [dict(r) for r in rows])

			# GET /users/<id>
			elif len(parts) == 2 and parts[0] == 'users' and parts[1].isdigit():
				row = con.execute('SELECT * FROM users WHERE id=?', (parts[1],)).fetchone()
				if row:
					json_response(self, dict(row))
				else:
					json_response(self, {'error': 'User not found'}, 404)

			# GET /tasks
			elif parts == ['tasks']:
				query = 'SELECT * FROM tasks WHERE 1=1'
				params: list = []
				if 'status' in qs:
					query += ' AND status=?'
					params.append(qs['status'][0])
				if 'priority' in qs:
					query += ' AND priority=?'
					params.append(int(qs['priority'][0]))
				if 'assignee_id' in qs:
					query += ' AND assignee_id=?'
					params.append(int(qs['assignee_id'][0]))
				query += ' ORDER BY priority ASC, created_at DESC'
				rows = con.execute(query, params).fetchall()
				json_response(self, [dict(r) for r in rows])

			# GET /tasks/<id>
			elif len(parts) == 2 and parts[0] == 'tasks' and parts[1].isdigit():
				row = con.execute('SELECT * FROM tasks WHERE id=?', (parts[1],)).fetchone()
				if row:
					task = dict(row)
					tags = con.execute(
						'SELECT t.id, t.name FROM tags t '
						'JOIN task_tags tt ON t.id = tt.tag_id '
						'WHERE tt.task_id=?', (parts[1],)
					).fetchall()
					task['tags'] = [dict(t) for t in tags]
					json_response(self, task)
				else:
					json_response(self, {'error': 'Task not found'}, 404)

			# GET /tags
			elif parts == ['tags']:
				rows = con.execute('SELECT * FROM tags ORDER BY name').fetchall()
				json_response(self, [dict(r) for r in rows])

			else:
				json_response(self, {'error': 'Not found'}, 404)

		except Exception as e:
			json_response(self, {'error': str(e)}, 500)
		finally:
			con.close()

	def do_POST(self):
		parts, _ = parse_path(self.path)
		con = get_connection()

		try:
			body = read_body(self)

			# POST /users
			if parts == ['users']:
				username = body.get('username', '').strip()
				email = body.get('email', '').strip()
				if not username or not email:
					json_response(self, {'error': 'username and email are required'}, 400)
					return
				cur = con.execute(
					'INSERT INTO users (username, email) VALUES (?, ?)',
					(username, email)
				)
				con.commit()
				row = con.execute('SELECT * FROM users WHERE id=?', (cur.lastrowid,)).fetchone()
				json_response(self, dict(row), 201)

			# POST /tasks
			elif parts == ['tasks']:
				title = body.get('title', '').strip()
				if not title:
					json_response(self, {'error': 'title is required'}, 400)
					return
				description = body.get('description', '')
				status = body.get('status', 'todo')
				priority = body.get('priority', 3)
				assignee_id = body.get('assignee_id')
				cur = con.execute(
					'INSERT INTO tasks (title, description, status, priority, assignee_id) '
					'VALUES (?, ?, ?, ?, ?)',
					(title, description, status, priority, assignee_id)
				)
				con.commit()
				row = con.execute('SELECT * FROM tasks WHERE id=?', (cur.lastrowid,)).fetchone()
				json_response(self, dict(row), 201)

			# POST /tags
			elif parts == ['tags']:
				name = body.get('name', '').strip()
				if not name:
					json_response(self, {'error': 'name is required'}, 400)
					return
				cur = con.execute('INSERT INTO tags (name) VALUES (?)', (name,))
				con.commit()
				row = con.execute('SELECT * FROM tags WHERE id=?', (cur.lastrowid,)).fetchone()
				json_response(self, dict(row), 201)

			# POST /tasks/<id>/tags
			elif len(parts) == 3 and parts[0] == 'tasks' and parts[2] == 'tags':
				task_id = parts[1]
				tag_id = body.get('tag_id')
				if not tag_id:
					json_response(self, {'error': 'tag_id is required'}, 400)
					return
				con.execute(
					'INSERT OR IGNORE INTO task_tags (task_id, tag_id) VALUES (?, ?)',
					(task_id, tag_id)
				)
				con.commit()
				json_response(self, {'message': 'Tag attached'}, 201)

			else:
				json_response(self, {'error': 'Not found'}, 404)

		except Exception as e:
			json_response(self, {'error': str(e)}, 500)
		finally:
			con.close()

	def do_PUT(self):
		parts, _ = parse_path(self.path)
		con = get_connection()

		try:
			body = read_body(self)

			# PUT /users/<id>
			if len(parts) == 2 and parts[0] == 'users' and parts[1].isdigit():
				uid = parts[1]
				row = con.execute('SELECT * FROM users WHERE id=?', (uid,)).fetchone()
				if not row:
					json_response(self, {'error': 'User not found'}, 404)
					return
				username = body.get('username', row['username'])
				email = body.get('email', row['email'])
				con.execute(
					'UPDATE users SET username=?, email=? WHERE id=?',
					(username, email, uid)
				)
				con.commit()
				row = con.execute('SELECT * FROM users WHERE id=?', (uid,)).fetchone()
				json_response(self, dict(row))

			# PUT /tasks/<id>
			elif len(parts) == 2 and parts[0] == 'tasks' and parts[1].isdigit():
				tid = parts[1]
				row = con.execute('SELECT * FROM tasks WHERE id=?', (tid,)).fetchone()
				if not row:
					json_response(self, {'error': 'Task not found'}, 404)
					return
				title = body.get('title', row['title'])
				description = body.get('description', row['description'])
				status = body.get('status', row['status'])
				priority = body.get('priority', row['priority'])
				assignee_id = body.get('assignee_id', row['assignee_id'])
				con.execute(
					'UPDATE tasks SET title=?, description=?, status=?, priority=?, '
					'assignee_id=?, updated_at=datetime(\'now\') WHERE id=?',
					(title, description, status, priority, assignee_id, tid)
				)
				con.commit()
				row = con.execute('SELECT * FROM tasks WHERE id=?', (tid,)).fetchone()
				json_response(self, dict(row))

			else:
				json_response(self, {'error': 'Not found'}, 404)

		except Exception as e:
			json_response(self, {'error': str(e)}, 500)
		finally:
			con.close()

	def do_DELETE(self):
		parts, _ = parse_path(self.path)
		con = get_connection()

		try:
			# DELETE /users/<id>
			if len(parts) == 2 and parts[0] == 'users' and parts[1].isdigit():
				con.execute('DELETE FROM users WHERE id=?', (parts[1],))
				con.commit()
				json_response(self, {'message': 'User deleted'})

			# DELETE /tasks/<id>
			elif len(parts) == 2 and parts[0] == 'tasks' and parts[1].isdigit():
				con.execute('DELETE FROM tasks WHERE id=?', (parts[1],))
				con.commit()
				json_response(self, {'message': 'Task deleted'})

			# DELETE /tags/<id>
			elif len(parts) == 2 and parts[0] == 'tags' and parts[1].isdigit():
				con.execute('DELETE FROM tags WHERE id=?', (parts[1],))
				con.commit()
				json_response(self, {'message': 'Tag deleted'})

			# DELETE /tasks/<id>/tags/<tag_id>
			elif len(parts) == 4 and parts[0] == 'tasks' and parts[2] == 'tags':
				con.execute(
					'DELETE FROM task_tags WHERE task_id=? AND tag_id=?',
					(parts[1], parts[3])
				)
				con.commit()
				json_response(self, {'message': 'Tag detached'})

			else:
				json_response(self, {'error': 'Not found'}, 404)

		except Exception as e:
			json_response(self, {'error': str(e)}, 500)
		finally:
			con.close()

	def log_message(self, format, *args):
		"""Quieter logging."""
		print(f'  [{self.command}] {args[0]}')


# ©¤©¤ entrypoint ©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤

def main():
	init_db()
	server = HTTPServer(('127.0.0.1', 5000), TaskTrackerAPI)
	print('Task Tracker API running on http://127.0.0.1:5000')
	print('Endpoints: /users  /tasks  /tags')
	try:
		server.serve_forever()
	except KeyboardInterrupt:
		print('\nShutting down.')
		server.shutdown()


if __name__ == '__main__':
	main()
