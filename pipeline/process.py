from pipeline.base import PipelineError, PipelineStage
from services.scoring import score


class Process(PipelineStage):
    def run(self, context):
        result = context.replay
        if context.early and result.typed_text != context.attempt.target_text_snapshot:
            raise PipelineError("Early practice requires the full target.", "attempt_too_early", 409)
        context.score = score(result.total_keystrokes, result.correct_keystrokes,
                              result.correct_final_chars, context.elapsed_ms)
        if context.score.wpm >= 1000000:
            raise PipelineError("Score exceeds the supported storage range.", "score_out_of_range")
        context.rank_eligible = (
            context.attempt.mode == "ranked"
            and context.elapsed_ms == context.attempt.duration_seconds * 1000
            and result.total_keystrokes > 0
            and result.correct_keystrokes * 10 >= result.total_keystrokes * 9
        )
        context.records = 1
