import os
import subprocess
import sys
import unittest
from unittest.mock import patch

from sqlalchemy import create_engine

import app as forum


class DeploymentTests(unittest.TestCase):
    def setUp(self):
        self.context = forum.app.app_context()
        self.context.push()
        self.engine = create_engine("sqlite://")
        self.engines = forum.db.engines
        self.original_engine = self.engines[None]
        self.engines[None] = self.engine
        self.database_ready = patch.object(forum, "_database_ready", False)
        self.search_ready = patch.object(forum, "_post_search_index_ready", False)
        self.database_ready.start()
        self.search_ready.start()
        self.client = forum.app.test_client()

    def tearDown(self):
        forum.db.session.remove()
        self.engines[None] = self.original_engine
        self.search_ready.stop()
        self.database_ready.stop()
        self.engine.dispose()
        self.context.pop()

    def test_first_request_signup_post_and_sqlite_search(self):
        response = self.client.post("/signup", data={
            "username": "forumuser",
            "email": "user@example.com",
            "password": "password123",
            "confirm_password": "password123",
        })
        self.assertEqual(response.status_code, 302)
        response = self.client.post("/posts/new", data={
            "title": "Running outdoors",
            "content": "Fresh air discussion",
        })
        self.assertEqual(response.status_code, 302)
        response = self.client.get("/?q=running")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Running outdoors", response.data)

    def test_promote_existing_user_and_reject_missing_user(self):
        self.client.post("/signup", data={
            "username": "forumuser",
            "email": "user@example.com",
            "password": "password123",
            "confirm_password": "password123",
        })
        runner = forum.app.test_cli_runner()
        result = runner.invoke(args=["promote-admin", "missing"])
        self.assertNotEqual(result.exit_code, 0)
        result = runner.invoke(args=["promote-admin", "forumuser"])
        self.assertEqual(result.exit_code, 0, result.output)
        self.assertTrue(forum.User.query.filter_by(username="forumuser").one().is_admin)

    def test_neon_url_selects_psycopg_driver(self):
        env = os.environ.copy()
        env.pop("RENDER", None)
        env["DATABASE_URL"] = "postgresql://user:password@localhost/forum"
        result = subprocess.run(
            [sys.executable, "-c",
             "from app import app, db; "
             "ctx = app.app_context(); ctx.push(); "
             "print(db.engine.dialect.name, db.engine.dialect.driver)"],
            env=env, capture_output=True, text=True, check=True,
        )
        self.assertEqual(result.stdout.strip(), "postgresql psycopg")


if __name__ == "__main__":
    unittest.main()
