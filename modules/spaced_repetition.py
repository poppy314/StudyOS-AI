"""Pure spaced-repetition calculations for vocabulary reviews."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta
from enum import Enum


class ReviewRating(str, Enum):
    """User feedback accepted by the vocabulary review engine."""

    FORGOT = "forgot"
    VAGUE = "vague"
    MASTERED = "mastered"


@dataclass(frozen=True, slots=True)
class ReviewSchedule:
    """The next persisted state produced by one review."""

    review_count: int
    ease_factor: float
    interval: float
    next_review: datetime
    last_review: datetime


def calculate_review_schedule(
    *,
    rating: ReviewRating,
    review_count: int,
    ease_factor: float,
    interval: float,
    reviewed_at: datetime,
) -> ReviewSchedule:
    """Calculate a deterministic simplified SM-2 schedule.

    ``interval`` is stored in days and may be fractional for short relearning
    steps. ``review_count`` tracks the current successful review streak.
    """
    if review_count < 0 or interval < 0 or ease_factor < 1.3:
        raise ValueError("Invalid existing review state")

    if rating is ReviewRating.FORGOT:
        next_count = 0
        next_ease = max(1.3, ease_factor - 0.2)
        next_interval = 10 / (24 * 60)
        next_review = reviewed_at + timedelta(minutes=10)
    elif rating is ReviewRating.VAGUE:
        next_count = review_count + 1
        next_ease = max(1.3, ease_factor - 0.15)
        next_interval = 0.5 if interval < 0.5 else round(interval * 1.2, 3)
        next_review = reviewed_at + timedelta(days=next_interval)
    elif rating is ReviewRating.MASTERED:
        next_count = review_count + 1
        next_ease = min(3.0, ease_factor + 0.1)
        if review_count == 0:
            next_interval = 1.0
        elif review_count == 1:
            next_interval = 3.0
        else:
            next_interval = round(max(1.0, interval * next_ease), 3)
        next_review = reviewed_at + timedelta(days=next_interval)
    else:
        raise ValueError(f"Unsupported review rating: {rating}")

    return ReviewSchedule(
        review_count=next_count,
        ease_factor=round(next_ease, 2),
        interval=next_interval,
        next_review=next_review,
        last_review=reviewed_at,
    )
