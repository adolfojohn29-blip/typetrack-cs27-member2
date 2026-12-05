from datetime import timedelta

from sqlalchemy import update

from exceptions import ApiError
from extensions import db
from models import TypingAttempt
from pipeline.base import PipelineError, PipelineStage, utc


def validate_events(events, elapsed_ms):
    if not isinstance(events, list) or len(events) > 10000:
        raise PipelineError("Expected a list of up to 10000 events.", "invalid_events")
    seen = set()
    previous_ms = 0
    for ordinal, event in enumerate(events):
        if not isinstance(event, dict):
            raise PipelineError("Each event must be an object.", "invalid_event")
        seq = event.get("seq")
        timestamp = event.get("t_ms")
        if type(seq) is not int or seq in seen or seq != ordinal:
            raise PipelineError("Event sequence must be contiguous from zero.", "invalid_seq")
        seen.add(seq)
        if type(timestamp) is not int or not previous_ms <= timestamp <= elapsed_ms:
            raise PipelineError("Event times must be ordered and within the attempt.", "invalid_time")
        previous_ms = timestamp
        fields = {"seq", "t_ms", "type"}
        if event.get("type") == "backspace" and set(event) == fields:
            continue
        char = event.get("char")
        if (event.get("type") != "char" or set(event) != fields | {"char"}
                or not isinstance(char, str) or len(char) != 1 or not " " <= char <= "~"):
            raise PipelineError("Expected a printable ASCII character or backspace.", "invalid_event")


class Validate(PipelineStage):
    def run(self, context):
        attempt = context.attempt
        if attempt.status != "started":
            raise PipelineError("Attempt is no longer open.", "attempt_closed", 409)
        deadline = utc(attempt.deadline_at)
        if context.received_at > deadline + timedelta(seconds=5):
            db.session.execute(update(TypingAttempt).where(
                TypingAttempt.id == attempt.id, TypingAttempt.status == "started"
            ).values(status="expired"))
            db.session.commit()
            raise PipelineError("Submission window has expired.", "attempt_expired", 409)
        context.early = context.received_at < deadline
        elapsed = (context.received_at - utc(attempt.started_at)) // timedelta(milliseconds=1)
        context.elapsed_ms = min(elapsed, attempt.duration_seconds * 1000)
        if context.elapsed_ms <= 0 or (context.early and attempt.mode == "ranked"):
            raise PipelineError("Attempt cannot be submitted yet.", "attempt_too_early", 409)
        if isinstance(context.payload, ApiError):
            raise context.payload
        if not isinstance(context.payload, dict) or set(context.payload) != {"events"}:
            raise PipelineError("Submit only the events field.", "invalid_fields")
        events = context.payload["events"]
        validate_events(events, context.elapsed_ms)
        context.records = len(events)
