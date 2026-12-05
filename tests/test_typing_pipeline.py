import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from decimal import Decimal
from pathlib import Path
from threading import Barrier
from unittest.mock import patch
from urllib.error import HTTPError

from flask import g

from app import create_app
from exceptions import ApiError
from extensions import db
from models import CharacterError, Classroom, ClassMembership, DictionaryCache, PipelineRun
from models import TypingAttempt, User, PracticeText
from pipeline.base import PipelineError, now, utc
from pipeline.clean import replay
from pipeline.run import STAGES, run_pipeline
from pipeline.validate import validate_events
from services.attempt_service import start_attempt
from services.scoring import score


def char(seq, value, time=1):
    return {"seq": seq, "type": "char", "char": value, "t_ms": time}


class TestScoring(unittest.TestCase):
    def test_reference_scores(self):
        result = score(250, 235, 235, 60000)
        self.assertEqual((result.wpm, result.accuracy, result.incorrect_chars),
                         (Decimal("47.0000"), Decimal("94.0000"), 15))
        self.assertEqual(score(0, 0, 0, 60000).wpm, 0)
        for arguments in [(1, 2, 0, 1), (1, 1, 2, 1), (0, 0, 0, 0)]:
            with self.assertRaises(ValueError):
                score(*arguments)

    def test_backspace_replay(self):
        result = replay("ab", [char(0, "a"), char(1, "x"),
                               {"type": "backspace"}, char(3, "b")])
        self.assertEqual(result.typed_text, "ab")
        self.assertEqual(result.errors, {("b", "x"): 1})
        self.assertEqual(score(3, 2, 2, 60000).accuracy, Decimal("66.6667"))

    def test_case_spaces_and_empty_backspace(self):
        events = [{"type": "backspace"}, char(1, "a"), char(2, " "), char(3, "?")]
        result = replay("A !", events)
        self.assertEqual(result.errors, {("A", "a"): 1, ("!", "?"): 1})
        self.assertEqual(result.correct_final_chars, 1)

    def test_invalid_events(self):
        for events in ([char(1, "a")], [char(0, "é")], [char(0, "a", True)],
                       [char(0, "a", 3)], [char(0, "a", 2), char(1, "b", 1)]):
            with self.subTest(events=events), self.assertRaises(PipelineError):
                validate_events(events, 2)


class TestTypingPipeline(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        path = Path(directory.name) / "typing-test.db"
        self.app = create_app({"SECRET_KEY": "test-only-secret", "TESTING": True,
                               "SQLALCHEMY_DATABASE_URI": f"sqlite:///{path}",
                               "WTF_CSRF_ENABLED": False})
        context = self.app.app_context()
        context.push()
        self.addCleanup(context.pop)
        db.create_all()
        student, other, teacher = (
            User(full_name=name, email=f"{name}@example.com", role=role, password_hash="test")
            for name, role in [("Student", "student"), ("Other", "student"), ("Teacher", "instructor")]
        )
        db.session.add_all([student, other, teacher])
        db.session.flush()
        room = Classroom(instructor_id=teacher.id, class_name="Demo", section="A")
        db.session.add(room)
        db.session.flush()
        db.session.add(ClassMembership(student_id=student.id, class_id=room.id))
        db.session.add(PracticeText(created_by=teacher.id, title="Test Practice", difficulty="beginner",
                                    source="original", content="Abcde fghij klmno pqrst."))
        db.session.commit()
        self.student_id, self.other_id, self.teacher_id = student.id, other.id, teacher.id
        self.class_id = room.id
        self.client = self.app.test_client()

    def login(self, user_id):
        g.pop("_login_user", None)
        with self.client.session_transaction() as session:
            session["_user_id"] = str(user_id)
            session["_fresh"] = True

    def start(self, started=None):
        started = started or now() - timedelta(seconds=60)
        return start_attempt(db.session.get(User, self.student_id), {
            "mode": "practice", "duration_seconds": 60, "difficulty": "beginner",
            "class_id": self.class_id,
        }, clock=lambda: started)

    def test_web_lifecycle_and_visibility(self):
        self.login(self.student_id)
        response = self.client.post("/api/attempts", json={
            "mode": "practice", "duration_seconds": 60, "difficulty": "beginner",
            "class_id": self.class_id,
        })
        self.assertEqual(response.status_code, 201)
        self.assertTrue(response.json["target_text"].startswith("Abcde"))
        path = response.headers["Location"]
        attempt = db.session.get(TypingAttempt, response.json["id"])
        deadline = utc(attempt.deadline_at)
        self.login(self.other_id)
        with patch("routes.attempt.now", return_value=deadline):
            self.assertEqual(self.client.put(path, json={"events": []}).status_code, 404)
        self.login(self.student_id)
        with patch("routes.attempt.now", return_value=deadline):
            response = self.client.put(path, json={"events": [char(0, "x")]})
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.json["errors"], [{"actual": "x", "count": 1, "expected": "A"}])
            self.assertEqual(self.client.put(path, json={"events": []}).status_code, 409)
        self.assertEqual(self.client.delete(path).status_code, 409)
        self.login(self.teacher_id)
        self.assertNotIn("event_json", self.client.get(path).json)
        self.assertEqual(self.client.get("/api/pipeline/runs/latest").status_code, 404)

    def test_cancel_preserves_row(self):
        attempt = self.start()
        self.login(self.student_id)
        self.assertEqual(self.client.delete(f"/api/attempts/{attempt.id}").status_code, 204)
        self.assertEqual(attempt.status, "cancelled")

    def test_deadline_and_grace_boundary(self):
        attempt = self.start()
        accepted = utc(attempt.deadline_at) + timedelta(seconds=5)
        result = run_pipeline(attempt, self.student_id, {"events": []}, accepted)
        self.assertEqual((result["elapsed_ms"], result["wpm"]), (60000, "0.00"))
        attempt = self.start()
        late = utc(attempt.deadline_at) + timedelta(seconds=5, milliseconds=1)
        with self.assertRaisesRegex(ApiError, "expired"):
            run_pipeline(attempt, self.student_id, {"events": []}, late)
        self.assertEqual(attempt.status, "expired")

    def test_failed_validation_keeps_logs(self):
        attempt = self.start()
        with self.assertRaises(PipelineError):
            run_pipeline(attempt, self.student_id, {"events": [char(1, "x")]},
                         utc(attempt.deadline_at))
        run = PipelineRun.query.one()
        self.assertEqual(run.status, "failed")
        self.assertEqual([stage.status for stage in run.stage_logs],
                         ["done", "failed", "skipped", "skipped", "skipped", "skipped"])
        self.assertEqual(attempt.status, "started")

    def test_store_rollback_and_serve_failure(self):
        attempt = self.start()
        received = utc(attempt.deadline_at)
        with patch.object(db.session, "add", wraps=db.session.add) as add:
            original_add = add._mock_wraps

            def fail_error_insert(row):
                if isinstance(row, CharacterError):
                    raise PipelineError("Forced insert failure.", "forced_failure")
                return original_add(row)

            add.side_effect = fail_error_insert
            with self.assertRaises(PipelineError):
                run_pipeline(attempt, self.student_id, {"events": [char(0, "x")]}, received)
        self.assertEqual(attempt.status, "started")
        self.assertEqual(CharacterError.query.count(), 0)
        with patch.object(STAGES[-1], "run", side_effect=PipelineError("Forced serve failure.", "forced")):
            with self.assertRaises(PipelineError):
                run_pipeline(attempt, self.student_id, {"events": []}, received)
        self.assertEqual(attempt.status, "completed")

    def test_concurrent_submit_has_single_winner(self):
        attempt = self.start()
        attempt_id, deadline = attempt.id, utc(attempt.deadline_at)
        db.session.remove()
        barrier = Barrier(2)

        def submit():
            with self.app.app_context():
                pending = db.session.get(TypingAttempt, attempt_id)
                barrier.wait(timeout=5)
                try:
                    run_pipeline(pending, self.student_id, {"events": [char(0, "x")]}, deadline)
                except PipelineError as error:
                    return error.status
                return 200

        with ThreadPoolExecutor(max_workers=2) as pool:
            futures = [pool.submit(submit) for _ in range(2)]
            self.assertEqual(sorted(future.result(timeout=15) for future in futures), [200, 409])
        self.assertEqual(CharacterError.query.count(), 1)

    def test_dictionary_success_cache_stale_and_negative(self):
        self.login(self.student_id)
        path = "/api/dictionary/Typing"
        with patch("services.dictionary_service.fetch", return_value={
            "word": "typing", "phonetic": "", "definitions": [{"definition": "Test fixture"}],
            "source": "Free Dictionary API",
        }) as fetch:
            self.assertFalse(self.client.get(path).json["cached"])
            self.assertTrue(self.client.get(path).json["cached"])
            fetch.assert_called_once_with("typing")
        row = db.session.get(DictionaryCache, "typing")
        row.fetched_at = now() - timedelta(hours=26)
        row.expires_at = now() - timedelta(hours=2)
        db.session.commit()
        with patch("services.dictionary_service.fetch", side_effect=TimeoutError):
            self.assertTrue(self.client.get(path).json["stale"])
            self.assertEqual(self.client.get("/api/dictionary/missing").status_code, 503)
        with patch("services.dictionary_service.fetch",
                   side_effect=HTTPError("", 404, "missing", None, None)) as fetch:
            self.assertEqual(self.client.get("/api/dictionary/missing").status_code, 404)
            self.assertEqual(self.client.get("/api/dictionary/missing").status_code, 404)
            fetch.assert_called_once()
        self.assertEqual(self.client.get("/api/dictionary/bad-word").status_code, 400)


if __name__ == "__main__":
    unittest.main()
