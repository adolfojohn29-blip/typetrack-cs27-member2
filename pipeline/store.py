import json
from dataclasses import asdict

from sqlalchemy import update

from extensions import db
from models import CharacterError, TypingAttempt
from pipeline.base import PipelineError, PipelineStage


class Store(PipelineStage):
    def run(self, context):
        result = db.session.execute(update(TypingAttempt).where(
            TypingAttempt.id == context.attempt_id,
            TypingAttempt.student_id == context.actor_id,
            TypingAttempt.status == "started",
        ).values(
            status="completed",
            completed_at=context.received_at,
            elapsed_ms=context.elapsed_ms,
            typed_text=context.replay.typed_text,
            event_json=json.dumps(context.payload["events"], separators=(",", ":")),
            rank_eligible=context.rank_eligible,
            **asdict(context.score),
        ))
        if result.rowcount != 1:
            raise PipelineError("Attempt is no longer open.", "attempt_closed", 409)
        for (expected, actual), count in context.replay.errors.items():
            db.session.add(CharacterError(attempt_id=context.attempt_id,
                                          expected_char=expected, actual_char=actual,
                                          error_count=count))
        db.session.commit()
