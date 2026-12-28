"""When may the course database be reached from outside? The course calendar decides.

A course's database access runs from its first day through its last day *plus*
its grace period — exactly the days on which its seat credentials are valid (see
``provisioning.default_valid_until``). The ``db-gate`` service on the host polls
the answer and opens or closes the published PostgreSQL port accordingly, so
between courses the port is not merely useless but unreachable.

Days are calendar days in the course's timezone. The containers and the database
run on UTC; a course that "ends on 14 February" ends at midnight in Zurich, not
one or two hours later.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo


@dataclass(frozen=True)
class Window:
    """Inclusive on both ends: access is possible on ``first_day`` and on ``last_day``."""

    first_day: date
    last_day: date


def course_window(starts_on: date, ends_on: date, grace_days: int) -> Window:
    return Window(first_day=starts_on, last_day=ends_on + timedelta(days=grace_days))


def today_in(timezone: str) -> date:
    return datetime.now(ZoneInfo(timezone)).date()


def _merge(windows: list[Window]) -> list[Window]:
    """Overlapping or back-to-back windows become one.

    Two consecutive courses must keep the port open across the hand-over rather
    than report the earlier course's end as the moment it closes.
    """
    merged: list[Window] = []
    for window in sorted(windows, key=lambda w: w.first_day):
        if merged and window.first_day <= merged[-1].last_day + timedelta(days=1):
            previous = merged[-1]
            merged[-1] = Window(previous.first_day, max(previous.last_day, window.last_day))
        else:
            merged.append(window)
    return merged


def access_state(windows: list[Window], today: date) -> dict:
    """Should the port be open today — and until when, or from when?"""
    merged = _merge(windows)
    for window in merged:
        if window.first_day <= today <= window.last_day:
            return {
                'open': True,
                'open_since': window.first_day,
                'open_until': window.last_day,
                'next_opening': None,
            }
    upcoming = [w.first_day for w in merged if w.first_day > today]
    return {
        'open': False,
        'open_since': None,
        'open_until': None,
        'next_opening': min(upcoming) if upcoming else None,
    }
