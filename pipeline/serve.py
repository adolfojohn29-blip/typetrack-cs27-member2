from pipeline.base import PipelineStage, utc
from services.scoring import rounded


def attempt_result(attempt):
    result = {
        "id": attempt.id, "mode": attempt.mode, "status": attempt.status,
        "duration_seconds": attempt.duration_seconds, "difficulty": attempt.difficulty_snapshot,
        "class_id": attempt.class_id, "text_id": attempt.text_id,
        "started_at": utc(attempt.started_at).isoformat(),
        "deadline_at": utc(attempt.deadline_at).isoformat(),
    }
    if attempt.status == "completed":
        result.update(
            completed_at=utc(attempt.completed_at).isoformat(), elapsed_ms=attempt.elapsed_ms,
            wpm=str(rounded(attempt.wpm, 2)), accuracy=str(rounded(attempt.accuracy, 2)),
            total_keystrokes=attempt.total_keystrokes, correct_keystrokes=attempt.correct_keystrokes,
            incorrect_chars=attempt.incorrect_chars, correct_final_chars=attempt.correct_final_chars,
            rank_eligible=attempt.rank_eligible,
            errors=[{"expected": row.expected_char, "actual": row.actual_char, "count": row.error_count}
                    for row in sorted(attempt.errors, key=lambda row: (row.expected_char, row.actual_char))],
        )
    return result


class Serve(PipelineStage):
    def run(self, context):
        context.result = attempt_result(context.attempt)
        context.result["links"] = {
            "attempt": f"/api/attempts/{context.attempt_id}",
            "pipeline": "/api/pipeline/runs/latest",
        }
