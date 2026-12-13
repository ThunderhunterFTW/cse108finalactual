import unittest
from unittest.mock import patch

from sqlalchemy import create_engine
from sqlalchemy.orm import Session

import app as forum
from app import User, migrate_profile_picture_columns


class ProfilePictureMigrationTests(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine("sqlite://")
        with self.engine.begin() as connection:
            connection.exec_driver_sql(
                'CREATE TABLE "user" (id INTEGER PRIMARY KEY, username VARCHAR(80), '
                'email VARCHAR(120), password_hash VARCHAR(255), is_admin BOOLEAN, '
                'created_at DATETIME, updated_at DATETIME)'
            )
            connection.exec_driver_sql(
                'INSERT INTO "user" (id, username, email, password_hash) '
                "VALUES (1, 'existing', 'existing@example.com', 'hash')"
            )

    def tearDown(self):
        self.engine.dispose()

    def test_existing_user_survives_and_orm_count_works(self):
        migrate_profile_picture_columns(self.engine)
        migrate_profile_picture_columns(self.engine)

        with Session(self.engine) as session:
            self.assertEqual(session.query(User).count(), 1)
            user = session.get(User, 1)
            self.assertEqual(user.username, "existing")
            self.assertIsNone(user.profile_picture_data)
            self.assertIsNone(user.profile_picture_mimetype)

    def test_partially_migrated_database_keeps_picture_data(self):
        with self.engine.begin() as connection:
            connection.exec_driver_sql(
                'ALTER TABLE "user" ADD COLUMN profile_picture_data BLOB'
            )
            connection.exec_driver_sql(
                'UPDATE "user" SET profile_picture_data = ?', (b"picture",)
            )

        migrate_profile_picture_columns(self.engine)

        with Session(self.engine) as session:
            user = session.get(User, 1)
            self.assertEqual(user.profile_picture_data, b"picture")
            self.assertIsNone(user.profile_picture_mimetype)

    def test_first_request_initializes_existing_database(self):
        with forum.app.test_request_context("/"):
            engines = forum.db.engines
            original_engine = engines[None]
            engines[None] = self.engine
            try:
                with patch.object(forum, "_schema_ready", False):
                    forum.app.preprocess_request()
                    self.assertEqual(User.query.count(), 1)
            finally:
                forum.db.session.remove()
                engines[None] = original_engine


if __name__ == "__main__":
    unittest.main()
