from dataclasses import dataclass

from pipeline.base import PipelineError, PipelineStage


@dataclass(frozen=True)
class Replay:
    typed_text: str
    total_keystrokes: int
    correct_keystrokes: int
    correct_final_chars: int
    errors: dict[tuple[str, str], int]


def replay(target, events):
    buffer = []
    errors = {}
    correct = total = 0
    for event in events:
        if event["type"] == "backspace":
            if buffer:
                buffer.pop()
            continue
        actual = event["char"]
        # The empty-set symbol represents a missing expected character after the target ends.
        expected = target[len(buffer)] if len(buffer) < len(target) else "∅"
        if len(buffer) >= 8000:
            raise PipelineError("Typed buffer exceeds 8000 characters.", "buffer_limit")
        buffer.append(actual)
        total += 1
        if actual == expected:
            correct += 1
        else:
            pair = (expected, actual)
            errors[pair] = errors.get(pair, 0) + 1
    return Replay("".join(buffer), total, correct,
                  sum(actual == expected for actual, expected in zip(buffer, target)), errors)


class Clean(PipelineStage):
    def run(self, context):
        context.replay = replay(context.attempt.target_text_snapshot, context.payload["events"])
        context.records = len(context.replay.typed_text)
