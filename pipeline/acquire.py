from extensions import db
from models import TypingAttempt
from pipeline.base import PipelineError, PipelineStage


class Acquire(PipelineStage):
    def run(self, context):
        attempt = db.session.get(TypingAttempt, context.attempt_id)
        if attempt is None or attempt.student_id != context.actor_id:
            raise PipelineError("Attempt not found.", "attempt_not_found", 404)
        context.attempt = attempt
