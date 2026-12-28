"""The course calendar: which days the database is reachable, and until when it lets you in.

Two things have to agree here, and did not before: the days on which the
database port is open (``db_access``) and the moment seat credentials stop
working (``provisioning.default_valid_until``). Both are now "from the first day
through the last day of the grace period", and the tests pin that from both
sides — including the course these were written for.
"""

from datetime import date

import pytest
from pydantic import ValidationError

from app.schemas import CourseUpdate
from app.services import db_access, provisioning
from app.services.db_access import Window, access_state, course_window

INTEROP26 = course_window(date(2026, 9, 14), date(2027, 2, 14), 70)


def test_a_course_window_includes_its_grace_period():
    assert INTEROP26 == Window(date(2026, 9, 14), date(2027, 4, 25))


@pytest.mark.parametrize(
    'today,is_open',
    [
        (date(2026, 9, 13), False),  # the day before the first day
        (date(2026, 9, 14), True),  # the first day itself
        (date(2027, 2, 14), True),  # the course's last day
        (date(2027, 4, 25), True),  # the last day of the grace period
        (date(2027, 4, 26), False),  # the day after
    ],
)
def test_the_window_is_inclusive_at_both_ends(today, is_open):
    assert access_state([INTEROP26], today)['open'] is is_open


def test_an_open_state_says_until_when():
    state = access_state([INTEROP26], date(2026, 9, 17))
    assert state == {
        'open': True,
        'open_since': date(2026, 9, 14),
        'open_until': date(2027, 4, 25),
        'next_opening': None,
    }


def test_a_closed_state_says_when_it_opens():
    state = access_state([INTEROP26], date(2026, 8, 1))
    assert state['open'] is False
    assert state['next_opening'] == date(2026, 9, 14)


def test_no_courses_means_closed_with_nothing_upcoming():
    assert access_state([], date(2026, 9, 17)) == {
        'open': False,
        'open_since': None,
        'open_until': None,
        'next_opening': None,
    }


def test_back_to_back_courses_keep_the_port_open_across_the_hand_over():
    autumn = Window(date(2026, 9, 14), date(2027, 2, 28))
    spring = Window(date(2027, 3, 1), date(2027, 7, 31))
    state = access_state([spring, autumn], date(2027, 2, 20))
    assert state['open'] is True
    # Not the autumn course's end: the port does not close on 28 February.
    assert state['open_until'] == date(2027, 7, 31)


def test_a_gap_between_courses_closes_the_port():
    autumn = Window(date(2026, 9, 14), date(2027, 2, 14))
    spring = Window(date(2027, 3, 1), date(2027, 7, 31))
    state = access_state([autumn, spring], date(2027, 2, 20))
    assert state['open'] is False
    assert state['next_opening'] == date(2027, 3, 1)


def test_today_is_a_calendar_day_in_the_course_timezone():
    assert isinstance(db_access.today_in('Europe/Zurich'), date)


# ------------------------------------------------------ credential expiry


def test_credentials_expire_the_day_after_the_last_open_day():
    # 14 February + 70 days = 25 April is still usable; 26 April is not.
    assert provisioning.default_valid_until(date(2027, 2, 14), 70) == date(2027, 4, 26)
    assert provisioning.default_valid_until(date(2027, 2, 14), 0) == date(2027, 2, 15)


def test_expiry_and_port_window_agree():
    for ends_on, grace in [(date(2027, 2, 14), 70), (date(2026, 12, 18), 0)]:
        window = course_window(date(2026, 9, 14), ends_on, grace)
        expiry = provisioning.default_valid_until(ends_on, grace)
        assert (expiry - window.last_day).days == 1


def test_expiry_is_written_in_the_course_timezone_not_the_servers():
    literal = provisioning.valid_until_literal(date(2027, 4, 26), 'Europe/Zurich')
    assert literal == '2027-04-26 00:00:00 Europe/Zurich'


# ----------------------------------------------------------- course update


@pytest.mark.parametrize('key', [None, '', 'long-enough'])
def test_an_enrollment_key_may_be_kept_removed_or_replaced(key):
    assert CourseUpdate(enrollment_key=key).enrollment_key == key


def test_a_too_short_enrollment_key_is_refused():
    with pytest.raises(ValidationError):
        CourseUpdate(enrollment_key='abc')


def test_only_the_fields_sent_are_changed():
    body = CourseUpdate(ends_on=date(2027, 2, 14))
    assert body.model_dump(exclude_unset=True) == {'ends_on': date(2027, 2, 14)}
