"""Shared stage interface and execution context."""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any

from exceptions import ApiError


class PipelineError(ApiError):
    """A controlled typing pipeline failure."""


def now():
    return datetime.now(timezone.utc)


def utc(value):
    return value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value


@dataclass
class Context:
    attempt_id: int
    actor_id: int
    payload: Any
    received_at: datetime
    origin: str = "web"
    attempt: Any = None
    elapsed_ms: int = 0
    early: bool = False
    replay: Any = None
    score: Any = None
    rank_eligible: bool = False
    result: Any = None
    records: int = 1


class PipelineStage(ABC):
    @abstractmethod
    def run(self, context):
        """Transform the context for the next stage."""
