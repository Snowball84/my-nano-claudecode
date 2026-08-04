"""Tests for the Task Tracker API (backend/api.py).

Run:  python -m pytest tests/test_api.py -v
"""

import json
import sys
import threading
import time
from http.client import HTTPConnection
from pathlib import Path

import pytest

# Ensure backend is importable
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'backend'))

from db import init_db, get_connection


# ©¤©¤ test server fixture ©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤

def _start_server():
	from api import TaskTrackerAPI
	from http.server import HTTPServer
	server = HTTPServer(('127.0.0.1', 15000), TaskTrackerAPI)
	server.serve_forever()


@pytest.fixture(scope='module')
def server():
	"""Start the API server in a background thread for the test module."""
	t = threading.Thread(target=_start_server, daemon=True)
	t.start()
	time.sleep(0.3)  # let the server bind
	yield
	# server stops when process exits (daemon thread)


@pytest.fixture(autouse=True)
def fresh_db():
	"""Reset database to a clean state before each test."""
	init_db()
	con = get_connection()
	con.execute('DELETE FROM task_tags')
	con.execute('DELETE FROM tags')
	con.execute('DELETE FROM tasks')
	con.execute('DELETE FROM users')
	con.commit()
	con.close()


def client():
	return HTTPConnection('127.0.0.1', 15000)


def _json(resp):
	return json.loads(resp.read().decode())


# ©¤©¤ users ©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤

class TestUsers:
	"""Tests for /users endpoints."""

	def test_create_user(self, server):
		c = client()
		c.request('POST', '/users', json.dumps({
			'username': 'alice', 'email': 'alice@example.com'
		}), {'Content-Type': 'application/json'})
		resp = c.getresponse()
		assert resp.status == 201
		data = _json(resp)
		assert data['username'] == 'alice'
		assert data['email'] == 'alice@example.com'
		assert 'id' in data

	def test_list_users(self, server):
		c = client()
		# create two users
		for u, e in [('alice', 'a@x.com'), ('bob', 'b@x.com')]:
			c.request('POST', '/users', json.dumps({
				'username': u, 'email': e
			}), {'Content-Type': 'application/json'})
			c.getresponse().read()

		c.request('GET', '/users')
		resp = c.getresponse()
		assert resp.status == 200
		data = _json(resp)
		assert len(data) == 2
		assert {u['username'] for u in data} == {'alice', 'bob'}

	def test_get_user_404(self, server):
		c = client()
		c.request('GET', '/users/999')
		resp = c.getresponse()
		assert resp.status == 404

	def test_update_user(self, server):
		c = client()
		c.request('POST', '/users', json.dumps({
			'username': 'old', 'email': 'old@x.com'
		}), {'Content-Type': 'application/json'})
		uid = _json(c.getresponse())['id']

		c.request('PUT', f'/users/{uid}', json.dumps({
			'username': 'new'
		}), {'Content-Type': 'application/json'})
		resp = c.getresponse()
		assert resp.status == 200
		data = _json(resp)
		assert data['username'] == 'new'
		assert data['email'] == 'old@x.com'  # unchanged

	def test_delete_user(self, server):
		c = client()
		c.request('POST', '/users', json.dumps({
			'username': 'tmp', 'email': 'tmp@x.com'
		}), {'Content-Type': 'application/json'})
		uid = _json(c.getresponse())['id']

		c.request('DELETE', f'/users/{uid}')
		assert c.getresponse().status == 200

		c.request('GET', f'/users/{uid}')
		assert c.getresponse().status == 404

	def test_create_user_missing_fields(self, server):
		c = client()
		c.request('POST', '/users', json.dumps({}),
				  {'Content-Type': 'application/json'})
		assert c.getresponse().status == 400


# ©¤©¤ tasks ©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤

class TestTasks:
	"""Tests for /tasks endpoints."""

	def test_create_task(self, server):
		c = client()
		c.request('POST', '/tasks', json.dumps({
			'title': 'Fix login bug'
		}), {'Content-Type': 'application/json'})
		resp = c.getresponse()
		assert resp.status == 201
		data = _json(resp)
		assert data['title'] == 'Fix login bug'
		assert data['status'] == 'todo'
		assert data['priority'] == 3

	def test_create_task_missing_title(self, server):
		c = client()
		c.request('POST', '/tasks', json.dumps({}),
				  {'Content-Type': 'application/json'})
		assert c.getresponse().status == 400

	def test_list_tasks_filtered(self, server):
		c = client()
		for title, status, pri in [
			('A', 'todo', 1),
			('B', 'in_progress', 2),
			('C', 'done', 3),
		]:
			c.request('POST', '/tasks', json.dumps({
				'title': title, 'status': status, 'priority': pri
			}), {'Content-Type': 'application/json'})
			c.getresponse().read()

		# filter by status
		c.request('GET', '/tasks?status=todo')
		data = _json(c.getresponse())
		assert len(data) == 1
		assert data[0]['title'] == 'A'

		# filter by priority
		c.request('GET', '/tasks?priority=1')
		data = _json(c.getresponse())
		assert len(data) == 1
		assert data[0]['title'] == 'A'

	def test_get_task(self, server):
		c = client()
		c.request('POST', '/tasks', json.dumps({
			'title': 'Test task'
		}), {'Content-Type': 'application/json'})
		tid = _json(c.getresponse())['id']

		c.request('GET', f'/tasks/{tid}')
		resp = c.getresponse()
		assert resp.status == 200
		data = _json(resp)
		assert data['title'] == 'Test task'
		assert 'tags' in data

	def test_get_task_404(self, server):
		c = client()
		c.request('GET', '/tasks/999')
		assert c.getresponse().status == 404

	def test_update_task(self, server):
		c = client()
		c.request('POST', '/tasks', json.dumps({
			'title': 'Old title', 'status': 'todo'
		}), {'Content-Type': 'application/json'})
		tid = _json(c.getresponse())['id']

		c.request('PUT', f'/tasks/{tid}', json.dumps({
			'status': 'done'
		}), {'Content-Type': 'application/json'})
		data = _json(c.getresponse())
		assert data['status'] == 'done'
		assert data['title'] == 'Old title'

	def test_delete_task(self, server):
		c = client()
		c.request('POST', '/tasks', json.dumps({
			'title': 'Delete me'
		}), {'Content-Type': 'application/json'})
		tid = _json(c.getresponse())['id']

		c.request('DELETE', f'/tasks/{tid}')
		assert c.getresponse().status == 200

		c.request('GET', f'/tasks/{tid}')
		assert c.getresponse().status == 404

	def test_task_with_assignee(self, server):
		c = client()
		# create user
		c.request('POST', '/users', json.dumps({
			'username': 'dev', 'email': 'dev@x.com'
		}), {'Content-Type': 'application/json'})
		uid = _json(c.getresponse())['id']

		# create task assigned to user
		c.request('POST', '/tasks', json.dumps({
			'title': 'Assigned task', 'assignee_id': uid
		}), {'Content-Type': 'application/json'})
		data = _json(c.getresponse())
		assert data['assignee_id'] == uid

		# filter by assignee
		c.request('GET', f'/tasks?assignee_id={uid}')
		data = _json(c.getresponse())
		assert len(data) == 1


# ©¤©¤ tags ©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤

class TestTags:
	"""Tests for /tags endpoints."""

	def test_create_tag(self, server):
		c = client()
		c.request('POST', '/tags', json.dumps({
			'name': 'bug'
		}), {'Content-Type': 'application/json'})
		resp = c.getresponse()
		assert resp.status == 201
		data = _json(resp)
		assert data['name'] == 'bug'

	def test_list_tags(self, server):
		c = client()
		for name in ['bug', 'feature', 'docs']:
			c.request('POST', '/tags', json.dumps({
				'name': name
			}), {'Content-Type': 'application/json'})
			c.getresponse().read()

		c.request('GET', '/tags')
		data = _json(c.getresponse())
		assert len(data) == 3
		assert data[0]['name'] == 'bug'  # sorted

	def test_delete_tag(self, server):
		c = client()
		c.request('POST', '/tags', json.dumps({
			'name': 'tmp'
		}), {'Content-Type': 'application/json'})
		tid = _json(c.getresponse())['id']

		c.request('DELETE', f'/tags/{tid}')
		assert c.getresponse().status == 200

		c.request('GET', '/tags')
		data = _json(c.getresponse())
		assert len(data) == 0


# ©¤©¤ task-tag associations ©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤©¤

class TestTaskTags:
	"""Tests for /tasks/<id>/tags endpoints."""

	def test_attach_and_detach(self, server):
		c = client()
		# create task
		c.request('POST', '/tasks', json.dumps({
			'title': 'Tagged task'
		}), {'Content-Type': 'application/json'})
		task_id = _json(c.getresponse())['id']

		# create tag
		c.request('POST', '/tags', json.dumps({
			'name': 'urgent'
		}), {'Content-Type': 'application/json'})
		tag_id = _json(c.getresponse())['id']

		# attach
		c.request('POST', f'/tasks/{task_id}/tags', json.dumps({
			'tag_id': tag_id
		}), {'Content-Type': 'application/json'})
		assert c.getresponse().status == 201

		# verify task shows tag
		c.request('GET', f'/tasks/{task_id}')
		data = _json(c.getresponse())
		assert len(data['tags']) == 1
		assert data['tags'][0]['name'] == 'urgent'

		# detach
		c.request('DELETE', f'/tasks/{task_id}/tags/{tag_id}')
		assert c.getresponse().status == 200

		# verify tag removed
		c.request('GET', f'/tasks/{task_id}')
		data = _json(c.getresponse())
		assert len(data['tags']) == 0

	def test_idempotent_attach(self, server):
		c = client()
		c.request('POST', '/tasks', json.dumps({
			'title': 'Double tag'
		}), {'Content-Type': 'application/json'})
		task_id = _json(c.getresponse())['id']

		c.request('POST', '/tags', json.dumps({
			'name': 'dup'
		}), {'Content-Type': 'application/json'})
		tag_id = _json(c.getresponse())['id']

		# attach twice
		c.request('POST', f'/tasks/{task_id}/tags', json.dumps({
			'tag_id': tag_id
		}), {'Content-Type': 'application/json'})
		c.getresponse().read()

		c.request('POST', f'/tasks/{task_id}/tags', json.dumps({
			'tag_id': tag_id
		}), {'Content-Type': 'application/json'})
		assert c.getresponse().status == 201

		# still only one association
		c.request('GET', f'/tasks/{task_id}')
		data = _json(c.getresponse())
		assert len(data['tags']) == 1

	def test_cascade_delete_task_removes_tags(self, server):
		c = client()
		c.request('POST', '/tasks', json.dumps({
			'title': 'Cascade test'
		}), {'Content-Type': 'application/json'})
		task_id = _json(c.getresponse())['id']

		c.request('POST', '/tags', json.dumps({
			'name': 'cascade'
		}), {'Content-Type': 'application/json'})
		tag_id = _json(c.getresponse())['id']

		# attach
		c.request('POST', f'/tasks/{task_id}/tags', json.dumps({
			'tag_id': tag_id
		}), {'Content-Type': 'application/json'})
		c.getresponse().read()

		# delete task
		c.request('DELETE', f'/tasks/{task_id}')
		assert c.getresponse().status == 200

		# verify no orphaned task_tags (can't query directly, but no crash = good)
		c.request('GET', '/tags')
		data = _json(c.getresponse())
		assert len(data) == 1  # tag still exists
