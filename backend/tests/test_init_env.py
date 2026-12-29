"""deploy/init_env.py: the file it writes passes its own check, and the check finds what is missing."""

import importlib.util
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[2] / 'deploy' / 'init_env.py'
spec = importlib.util.spec_from_file_location('init_env', SCRIPT)
init_env = importlib.util.module_from_spec(spec)
spec.loader.exec_module(init_env)

SERVER = ['--server', 'interop.uni-test.ch', '--admin-email', 'a@uni-test.ch']
OPERATOR = ['--operator-name', 'Test', '--operator-place', 'Bern, Schweiz',
            '--operator-email', 'a@uni-test.ch']


def _run(monkeypatch, *args) -> int:
    monkeypatch.setattr('sys.argv', ['init_env.py', *map(str, args)])
    return init_env.main()


@pytest.mark.parametrize('args', [[], ['--course'], ['--dev'], SERVER + OPERATOR, SERVER + OPERATOR + ['--traefik']])
def test_a_written_file_is_complete(monkeypatch, tmp_path, args):
    target = tmp_path / 'deploy.env'
    assert _run(monkeypatch, *args, '--output', target) == 0
    assert init_env.find_problems(init_env.read_env(target)) == ([], [])


def test_the_check_names_what_is_missing_but_no_value(monkeypatch, tmp_path, capsys):
    target = tmp_path / 'deploy.env'
    _run(monkeypatch, *SERVER, '--output', target)
    secret = init_env.read_env(target)['JWT_SECRET']
    capsys.readouterr()
    assert _run(monkeypatch, '--check', target) == 1
    out = capsys.readouterr().out
    assert all(key in out for key in ('OPERATOR_NAME', 'OPERATOR_PLACE', 'OPERATOR_EMAIL'))
    assert secret not in out


def test_a_taken_port_is_skipped():
    import socket
    with socket.socket() as other:
        other.bind(('127.0.0.1', 0))
        other.listen()
        taken = other.getsockname()[1]
        assert init_env.in_use(taken)
        assert init_env.free_port(taken) != taken
    assert init_env.free_port(taken) == taken


def test_the_untouched_example_is_not_complete():
    errors, _ = init_env.find_problems(init_env.read_env(init_env.TEMPLATE))
    text = ' '.join(errors)
    assert all(key in text for key in ('APP_HOST', 'JWT_SECRET', 'APP_ENCRYPTION_KEY', 'OPERATOR_NAME'))


def test_an_existing_file_is_kept(monkeypatch, tmp_path):
    target = tmp_path / 'deploy.env'
    target.write_text('KEEP=1', encoding='utf-8')
    assert _run(monkeypatch, '--output', target) == 1
    assert target.read_text(encoding='utf-8') == 'KEEP=1'


@pytest.mark.parametrize('args, mode', [
    ([], 'local'), (['--dev'], 'local'), (['--course'], 'course'), (['--dev', '--course'], 'course'),
    (SERVER + OPERATOR, 'course')])
def test_only_a_copy_for_oneself_goes_without_a_sign_in(monkeypatch, tmp_path, args, mode):
    target = tmp_path / 'deploy.env'
    _run(monkeypatch, *args, '--output', target)
    assert init_env.read_env(target)['PLATFORM_MODE'] == mode


@pytest.mark.parametrize('key, value', [('ENVIRONMENT', 'production'), ('WEB_BIND', '0.0.0.0')])
def test_the_check_refuses_the_local_mode_for_others(monkeypatch, tmp_path, key, value):
    target = tmp_path / 'deploy.env'
    _run(monkeypatch, '--output', target)
    errors, _ = init_env.find_problems({**init_env.read_env(target), key: value})
    assert any('PLATFORM_MODE=local' in e for e in errors)
