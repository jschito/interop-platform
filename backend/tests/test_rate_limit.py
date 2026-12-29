"""A class signs in from one address; a guessing loop does too. Only the second is stopped."""

import asyncio
import re
import threading
import time
from ipaddress import ip_address, ip_network
from pathlib import Path

import pytest
from fastapi import HTTPException

from app.ratelimit import SlidingWindowLimiter
from app.security import PASSWORD_RUNS, password_work


def _fail(limiter, key='k'):
    with limiter.failures(key):
        raise HTTPException(401)


def test_success_costs_nothing():
    limiter = SlidingWindowLimiter(3, 300)
    for _ in range(50):
        with limiter.failures('room'):
            pass


def test_failures_run_into_the_limit_and_stay_there():
    limiter = SlidingWindowLimiter(3, 300)
    codes = []
    for _ in range(5):
        with pytest.raises(HTTPException) as caught:
            _fail(limiter)
        codes.append(caught.value.status_code)
    assert codes == [401, 401, 401, 429, 429]
    with pytest.raises(HTTPException), limiter.failures('k'):
        pytest.fail('a right guess must not get through either')


def test_guesses_sent_at_once_do_not_slip_through_together():
    limiter = SlidingWindowLimiter(2, 300)
    with limiter.failures('k'), limiter.failures('k'):
        with pytest.raises(HTTPException) as caught, limiter.failures('k'):
            pass
        assert caught.value.status_code == 429
    with limiter.failures('k'):
        pass


def test_the_api_believes_the_proxy_and_nobody_on_the_internet():
    dockerfile = (Path(__file__).resolve().parents[1] / 'Dockerfile').read_text(encoding='utf-8')
    trusted = [ip_network(n) for n in re.search(r'^ENV FORWARDED_ALLOW_IPS=(\S+)', dockerfile, re.M)[1].split(',')]
    inside = lambda a: any(ip_address(a) in n for n in trusted)  # noqa: E731
    docker_networks = [str(ip_network(n)[4]) for n in ('172.16.0.0/12', '192.168.0.0/16', '10.0.0.0/8')]
    assert all(map(inside, docker_networks))
    assert not any(map(inside, ('8.8.8.8', '203.0.113.7')))


def test_a_whole_class_signing_in_does_not_hash_all_at_once():
    lock, running, most = threading.Lock(), 0, 0

    def work(number):
        nonlocal running, most
        with lock:
            running += 1
            most = max(most, running)
        time.sleep(0.005)
        with lock:
            running -= 1
        return number

    async def everybody():
        return await asyncio.gather(*(password_work(work, i) for i in range(30)))
    assert asyncio.run(everybody()) == list(range(30))
    assert most == PASSWORD_RUNS
