"""The token gate in front of /mcp: no token, wrong token, wrong path, too many calls."""

import asyncio

import httpx

from geo_kurs import gate as gate_module
from geo_kurs.gate import Principal, TokenGate

GOOD = 'gk_' + 'a' * 43
SEEN = []


async def inner_app(scope, receive, send):
    SEEN.append(gate_module.CURRENT.get())
    await send({'type': 'http.response.start', 'status': 200, 'headers': []})
    await send({'type': 'http.response.body', 'body': b'inner'})


class FakeGate(TokenGate):
    async def verify(self, token):
        return Principal('user-1', 'student', 'tok-1') if token == GOOD else None


def call(gate, path='/mcp', token=None):
    headers = {'authorization': f'Bearer {token}'} if token else {}

    async def go():
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=gate), base_url='http://test') as c:
            return await c.post(path, headers=headers, json={})

    return asyncio.run(go())


def make():
    return FakeGate(inner_app, api_url='http://api', service_key='k' * 40, token_page='https://x/app/mcp')


def test_no_token_is_401_with_the_way_to_get_one():
    resp = call(make())
    assert resp.status_code == 401
    assert resp.headers['www-authenticate'].startswith('Bearer')
    assert resp.json()['token_erstellen'] == 'https://x/app/mcp'


def test_a_wrong_token_is_401():
    assert call(make(), token='gk_wrong').status_code == 401


def test_a_good_token_reaches_the_server_with_the_principal_set():
    SEEN.clear()
    resp = call(make(), token=GOOD)
    assert resp.status_code == 200 and resp.text == 'inner'
    assert SEEN == [Principal('user-1', 'student', 'tok-1')]


def test_other_paths_are_404_and_health_needs_no_token():
    gate = make()
    assert call(gate, path='/admin', token=GOOD).status_code == 404
    assert call(gate, path='/healthz').status_code == 200


def test_the_hourly_limit_answers_429(monkeypatch):
    monkeypatch.setattr(gate_module, 'REQUESTS_PER_HOUR', 3)
    gate = make()
    codes = [call(gate, token=GOOD).status_code for _ in range(4)]
    assert codes == [200, 200, 200, 429]


def test_introspection_failure_is_503_not_401():
    gate = TokenGate(inner_app, api_url='http://127.0.0.1:9', service_key='k' * 40, token_page='x')
    assert call(gate, token=GOOD).status_code == 503
