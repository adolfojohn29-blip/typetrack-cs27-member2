"""Calculate typing statistics with predictable decimal rounding."""

from dataclasses import dataclass
from decimal import Decimal, ROUND_HALF_UP


def rounded(value, places=4):
    return value.quantize(Decimal(1).scaleb(-places), rounding=ROUND_HALF_UP)


@dataclass(frozen=True)
class ScoreResult:
    total_keystrokes: int
    correct_keystrokes: int
    incorrect_chars: int
    correct_final_chars: int
    wpm: Decimal
    accuracy: Decimal


def score(total, correct, final_correct, elapsed_ms):
    values = (total, correct, final_correct, elapsed_ms)
    if any(type(value) is not int for value in values):
        raise ValueError("Counts and elapsed milliseconds must be integers.")
    if elapsed_ms <= 0 or not 0 <= final_correct <= correct <= total:
        raise ValueError("Elapsed time and character counts are inconsistent.")
    wpm = Decimal(final_correct * 12000) / elapsed_ms
    accuracy = Decimal(correct * 100) / total if total else Decimal(0)
    return ScoreResult(total, correct, total - correct, final_correct,
                       rounded(wpm), rounded(accuracy))
