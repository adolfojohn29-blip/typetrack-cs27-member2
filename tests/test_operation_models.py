# TypeTrack - CS-27
# Pipeline and dictionary cache model tests
# ELEC4 Python Case Study Project

import unittest

from datetime import datetime, timedelta, timezone

from sqlalchemy.exc import IntegrityError

from app import create_app
from extensions import db
from models import (
    PipelineRun,
    PipelineStageLog,
    DictionaryCache
)


class TestOperationModels(unittest.TestCase):

    def setUp(self):
        """Create an isolated test database."""

        self.app = create_app({
            "TESTING": True,
            "SECRET_KEY": "test-only-secret",
            "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:"
        })

        self.context = self.app.app_context()
        self.context.push()
        self.addCleanup(self.context.pop)

        db.create_all()

    def tearDown(self):
        """Release temporary test database resources."""

        try:
            db.session.remove()
            db.drop_all()

        finally:
            db.session.remove()
            db.engine.dispose()

    def assert_invalid_record(self, record):
        db.session.add(record)

        with self.assertRaises(IntegrityError):
            db.session.commit()

        db.session.rollback()

    def create_run(self):
        run = PipelineRun(origin="cli")

        db.session.add(run)
        db.session.commit()

        return run

    def create_stage(self, run_id, **changes):
        values = {
            "run_id": run_id,
            "stage": "acquire",
            "ordinal": 1,
            "status": "done",
            "records_in": 1,
            "records_out": 1,
            "error_count": 0,
            "runtime_ms": 5
        }

        values.update(changes)

        return PipelineStageLog(**values)

    def create_cache(self, **changes):
        now = datetime.now(timezone.utc)

        values = {
            "word": "accuracy",
            "status": "found",
            "payload_json": (
                '{"word":"accuracy","definitions":[]}'
            ),
            "fetched_at": now,
            "expires_at": now + timedelta(hours=24)
        }

        values.update(changes)

        return DictionaryCache(**values)

    def test_create_pipeline_run(self):
        run = self.create_run()

        self.assertIsNotNone(run.id)
        self.assertEqual(run.status, "running")
        self.assertFalse(run.is_finished)

        run.status = "done"
        run.finished_at = datetime.now(timezone.utc)

        db.session.commit()

        self.assertTrue(run.is_finished)

    def test_invalid_pipeline_state(self):
        cases = [
            {"origin": "unknown"},
            {"status": "invalid"},
            {"status": "done", "finished_at": None}
        ]

        for values in cases:
            with self.subTest(values=values):
                self.assert_invalid_record(
                    PipelineRun(**values)
                )

    def test_invalid_pipeline_actor(self):
        self.assert_invalid_record(
            PipelineRun(actor_id=99999)
        )

    def test_create_stage_log(self):
        run = self.create_run()

        stage = self.create_stage(run.id)

        db.session.add(stage)
        db.session.commit()

        self.assertEqual(stage.run.id, run.id)
        self.assertEqual(stage.ordinal, 1)
        self.assertEqual(stage.runtime_ms, 5)

    def test_duplicate_stage_log(self):
        run = self.create_run()

        db.session.add(self.create_stage(run.id))
        db.session.commit()

        self.assert_invalid_record(
            self.create_stage(run.id)
        )

    def test_invalid_stage_values(self):
        run = self.create_run()

        cases = [
            {"ordinal": 7},
            {"ordinal": 2},
            {"stage": "unknown"},
            {"records_in": -1},
            {"records_out": -1},
            {"error_count": -1},
            {"runtime_ms": -1},
            {"status": "skipped", "runtime_ms": 5}
        ]

        for values in cases:
            with self.subTest(values=values):
                self.assert_invalid_record(
                    self.create_stage(run.id, **values)
                )

    def test_pipeline_log_cascade(self):
        run = self.create_run()

        stage = self.create_stage(run.id)

        db.session.add(stage)
        db.session.commit()

        stage_id = stage.id

        db.session.delete(run)
        db.session.commit()

        self.assertIsNone(
            db.session.get(PipelineStageLog, stage_id)
        )

    def test_cache_word_normalization(self):
        cache = self.create_cache(
            word=" ACCURACY "
        )

        db.session.add(cache)
        db.session.commit()

        self.assertEqual(cache.word, "accuracy")

        self.assertIsNotNone(
            db.session.get(DictionaryCache, "accuracy")
        )

    def test_invalid_dictionary_word(self):
        invalid_words = [
            "",
            "word123",
            "two words",
            "a" * 65,
            None
        ]

        for word in invalid_words:
            with self.subTest(word=word):
                with self.assertRaises(ValueError):
                    self.create_cache(word=word)

    def test_cache_requires_found_payload(self):
        self.assert_invalid_record(
            self.create_cache(payload_json=None)
        )

    def test_invalid_cache_expiration(self):
        now = datetime.now(timezone.utc)

        self.assert_invalid_record(
            self.create_cache(
                fetched_at=now,
                expires_at=now
            )
        )

    def test_not_found_cache(self):
        now = datetime.now(timezone.utc)

        cache = self.create_cache(
            word="unknownword",
            status="not_found",
            payload_json=None,
            fetched_at=now,
            expires_at=now + timedelta(hours=1)
        )

        db.session.add(cache)
        db.session.commit()

        self.assertEqual(cache.status, "not_found")
        self.assertIsNone(cache.payload_json)


if __name__ == "__main__":
    unittest.main()
