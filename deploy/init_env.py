#!/usr/bin/env python3
"""Write deploy/.env — the one file an installation is configured by.

    python deploy/init_env.py                           for yourself: http://localhost:8080, no sign-in
    python deploy/init_env.py --course                  one machine, with sign-in, courses and seats
    python deploy/init_env.py --server interop.example.org
                                                        your own server, HTTPS by a bundled Caddy
    python deploy/init_env.py --server interop.example.org --traefik
                                                        your own server behind a Traefik it already runs
    python deploy/init_env.py --dev                     development: API and worker in Docker, Vite outside

    python deploy/init_env.py --check                   is the file complete? Says what is missing

docs/CONFIGURATION.md explains the file. Afterwards the stack starts the same way in
every mode, from the repository root:

    docker compose --env-file deploy/.env up -d --build

The file is made from deploy/.env.example: every secret is generated, the host names
and the compose files of the chosen mode are filled in, and everything else keeps the
documented default. Nothing is sent anywhere, and nothing here needs more than
Python's standard library. An existing deploy/.env is never overwritten — it holds the
keys the stored seat passwords are encrypted with (use --force only on a fresh copy).
"""

from __future__ import annotations

import argparse
import base64
import os
import re
import secrets
import socket
import string
import sys
from pathlib import Path
from urllib.parse import urlsplit

HERE = Path(__file__).resolve().parent
TEMPLATE = HERE / '.env.example'
TARGET = HERE / '.env'
# The models and example data: a repository of its own, included as a git submodule.
DATA = HERE.parent / 'shared_data'
DATA_HELP = (
    'shared_data/ is empty: the models and example data are missing.\n'
    '  cloned with git:    git submodule update --init\n'
    '  downloaded as ZIP:  unpack https://github.com/jschito/interop-data into shared_data/'
)

ALNUM = string.ascii_letters + string.digits


def alnum(length: int) -> str:
    """Letters and digits only: some of these travel through psql and a URL."""
    return ''.join(secrets.choice(ALNUM) for _ in range(length))


def fernet_key() -> str:
    """What cryptography.fernet.Fernet.generate_key() returns, without the package."""
    return base64.urlsafe_b64encode(os.urandom(32)).decode()


def set_value(text: str, key: str, value: str) -> str:
    """Set KEY=value where the template has the key, commented out or not."""
    line = f'{key}={value}'
    for pattern in (rf'^{re.escape(key)}=.*$', rf'^#\s*{re.escape(key)}=.*$'):
        found = re.search(pattern, text, flags=re.MULTILINE)
        if found:
            return text[: found.start()] + line + text[found.end():]
    return text.rstrip('\n') + f'\n{line}\n'


def read_env(path: Path) -> dict[str, str]:
    """KEY=value lines, the way Compose reads them: quotes and trailing comments dropped."""
    values: dict[str, str] = {}
    for line in path.read_text(encoding='utf-8-sig').splitlines():
        found = re.match(r'^\s*(?:export\s+)?([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(.*?)\s*$', line)
        if not found:
            continue
        key, value = found.groups()
        if value[:1] in ('"', "'") and value.find(value[0], 1) > 0:
            value = value[1:value.find(value[0], 1)]
        else:
            value = re.sub(r'(^|\s+)#.*$', '', value)
        values[key] = value
    return values


def is_fernet_key(value: str) -> bool:
    try:
        return len(base64.urlsafe_b64decode(value.encode())) == 32
    except ValueError:
        return False


def is_placeholder(value: str) -> bool:
    return bool(re.search(r'(^|[@.])example\.(org|com)$', value))


def find_problems(env: dict[str, str]) -> tuple[list[str], list[str]]:
    """(what stops the platform from working, what is worth knowing). Never a value."""
    errors: list[str] = []
    notes: list[str] = []

    def need(key: str, why: str) -> bool:
        if env.get(key):
            return True
        errors.append(f'{key} is empty or missing: {why}')
        return False

    need('POSTGRES_SUPERUSER_PASSWORD', 'the database cannot be created without it')
    need('APP_DB_PASSWORD', 'the API signs in to the database with it')
    if need('JWT_SECRET', 'the API does not start without it') and len(env['JWT_SECRET']) < 32:
        errors.append('JWT_SECRET is shorter than 32 characters: the API refuses it')
    if need('APP_ENCRYPTION_KEY', 'the seat passwords are encrypted with it') \
            and not is_fernet_key(env['APP_ENCRYPTION_KEY']):
        errors.append('APP_ENCRYPTION_KEY is not a Fernet key (44 characters, see .env.example)')
    if env.get('MCP_SERVICE_KEY') and len(env['MCP_SERVICE_KEY']) < 32:
        errors.append('MCP_SERVICE_KEY is shorter than 32 characters: the API refuses it')
    for key in ('KG_DB_PASSWORD', 'MCP_DB_PASSWORD'):
        if not env.get(key):
            notes.append(f'{key} is empty: only needed for the knowledge graph and the MCP server')
        elif not env[key].isalnum():
            errors.append(f'{key} may hold letters and digits only')

    if env.get('PLATFORM_MODE') == 'local' and (
            env.get('ENVIRONMENT', 'production') != 'dev'
            or env.get('WEB_BIND', '127.0.0.1') not in ('127.0.0.1', 'localhost', '::1')):
        errors.append('PLATFORM_MODE=local has no sign-in and runs on your own computer only: '
                      'set PLATFORM_MODE=course for a server or for other people')
    elif env.get('PLATFORM_MODE', 'course') not in ('local', 'course'):
        errors.append('PLATFORM_MODE is either local or course')
    host = env.get('APP_HOST', '')
    if env.get('ENVIRONMENT', 'production') != 'dev':
        if need('APP_HOST', 'the host name of the web interface') \
                and (is_placeholder(host) or host == 'localhost'):
            errors.append('APP_HOST is still a placeholder: enter the host name of your server')
        need('IP_HASH_SALT', 'the API does not start on a server without it')
        for key in ('OPERATOR_NAME', 'OPERATOR_PLACE', 'OPERATOR_EMAIL'):
            need(key, 'imprint and terms speak for you; the API does not start without it')
        if is_placeholder(env.get('OPERATOR_EMAIL', '')):
            errors.append('OPERATOR_EMAIL is still a placeholder: enter your contact address')
        url_host = urlsplit(env.get('PUBLIC_BASE_URL', '')).hostname
        if url_host and url_host != host.lower():
            errors.append('PUBLIC_BASE_URL names another host than APP_HOST; leave it out to derive it')
        db_host = env.get('COURSE_DB_PUBLIC_HOST', '')
        if not db_host:
            notes.append('COURSE_DB_PUBLIC_HOST is not set: participants are told to connect to APP_HOST')
        elif is_placeholder(db_host) or db_host == 'localhost':
            errors.append('COURSE_DB_PUBLIC_HOST is still a placeholder: participants could not connect')

    if env.get('COMPOSE_FILE'):
        for name in env['COMPOSE_FILE'].split(env.get('COMPOSE_PATH_SEPARATOR') or os.pathsep):
            if not (HERE.parent / name).is_file():
                errors.append(f'COMPOSE_FILE names {name}, which does not exist')
    else:
        notes.append('COMPOSE_FILE is not set: name the compose files with -f when you start the stack')

    template = read_env(TEMPLATE)
    for key in ('PRIVACY_POLICY_VERSION', 'TERMS_VERSION'):
        if env.get(key) and env[key] < template[key]:
            notes.append(f'{key} is older than the text shipped with this release ({template[key]})')
    known = template.keys() | set(
        re.findall(r'^#\s*([A-Z][A-Z0-9_]*)=', TEMPLATE.read_text(encoding='utf-8'), re.MULTILINE))
    reported = ' '.join(errors + notes)
    absent = [k for k in template if k not in env and k not in reported]
    if absent:
        notes.append('not in the file, so the default applies: ' + ', '.join(absent))
    unknown = [k for k in env if k not in known]
    if unknown:
        notes.append('not in .env.example (a typing error, or an advanced setting?): ' + ', '.join(unknown))
    return errors, notes


def in_use(port: int) -> bool:
    """Does a program on this machine already listen on the port?"""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
        probe.settimeout(0.5)
        return probe.connect_ex(('127.0.0.1', port)) == 0


def free_port(wanted: int) -> int:
    """The port itself, or the next one nothing listens on."""
    return next((p for p in range(wanted, min(wanted + 100, 65536)) if not in_use(p)), wanted)


def data_present() -> bool:
    return (DATA / 'README.md').is_file()


def check(path: Path) -> int:
    if not path.is_file():
        print(f'{path} does not exist. Create it with: python deploy/init_env.py', file=sys.stderr)
        return 1
    errors, notes = find_problems(read_env(path))
    if path.resolve() == TARGET and not data_present():
        errors.append(DATA_HELP)
    for text in errors:
        print(f'ERROR  {text}')
    for text in notes:
        print(f'note   {text}')
    if errors:
        print(f'\n{path}: {len(errors)} to fix. docs/CONFIGURATION.md explains the settings.')
        return 1
    print(f'{path}: complete.')
    return 0


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description='Write deploy/.env for one of the ways to run the platform.',
        epilog='Without any option: for yourself, at http://localhost:<web-port>, no sign-in.',
    )
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--server', metavar='HOST',
                      help='public host name of your server, e.g. interop.example.org')
    mode.add_argument('--dev', action='store_true',
                      help='development: API and worker in Docker, the frontend from Vite')
    parser.add_argument('--course', action='store_true',
                        help='with sign-in, courses and seats for a class (always so with --server)')
    parser.add_argument('--traefik', action='store_true',
                        help='with --server: the host already runs Traefik; do not start a Caddy')
    parser.add_argument('--db-host', metavar='HOST',
                        help='with --server: the name participants enter in QGIS (default: HOST)')
    parser.add_argument('--data-root', metavar='DIR',
                        help='where database, uploads and results live '
                             '(default: /data/interop on a server, deploy/.localdata otherwise)')
    parser.add_argument('--web-port', type=int, metavar='PORT',
                        help='without --server: port of the web interface (default 8080, or the next free one)')
    parser.add_argument('--db-port', type=int, metavar='PORT',
                        help='published database port (default 5432; without --server, the next free one)')
    parser.add_argument('--project', metavar='NAME',
                        help='compose project name (default: interop, in --dev: interop-dev)')
    parser.add_argument('--admin-email', metavar='ADDRESS',
                        help='e-mail of the first administrator (required with --server)')
    parser.add_argument('--operator-name', help='who runs the instance (imprint, privacy, terms)')
    parser.add_argument('--operator-place', help="the operator's seat, e.g. 'Bern, Schweiz'")
    parser.add_argument('--operator-email', help="the operator's contact address")
    parser.add_argument('--output', type=Path, default=TARGET, metavar='FILE',
                        help='write to another file, e.g. deploy.env for deploy-remote.ps1')
    parser.add_argument('--check', nargs='?', type=Path, const=TARGET, metavar='FILE',
                        help='write nothing; say what is missing in FILE (default: deploy/.env)')
    parser.add_argument('--force', action='store_true',
                        help='overwrite an existing file (its secrets are lost)')
    args = parser.parse_args()
    if (args.traefik or args.db_host) and not args.server:
        parser.error('--traefik and --db-host belong to --server')
    if args.server and not args.admin_email:
        parser.error('--server needs --admin-email: the address of the first administrator')
    if args.server and not re.fullmatch(r'[A-Za-z0-9]([A-Za-z0-9.-]*[A-Za-z0-9])?', args.server):
        parser.error(f'{args.server!r} is not a host name (no scheme, no path)')
    return args


def main() -> int:
    args = parse_args()
    if args.check:
        return check(args.check)
    target = args.output
    if target.exists() and not args.force:
        print(f'{target} exists already and is left untouched.\n'
              'It holds the keys of this installation; --force replaces it.', file=sys.stderr)
        return 1

    # On one's own computer a taken port is common (another PostgreSQL, another web server)
    # and the number does not matter: move on. On a server it does: only say so below.
    here = target == TARGET
    ports = {}
    for name, given, default in (('web', args.web_port, 8080), ('db', args.db_port, 5432)):
        ports[name] = given or (free_port(default) if here and not args.server else default)
    args.web_port, args.db_port = ports['web'], ports['db']

    base = 'deploy/docker-compose.yml'
    if args.server:
        mode = 'server behind Traefik' if args.traefik else 'server, standalone'
        files = [base] if args.traefik else [base, 'deploy/docker-compose.standalone.yml']
        url = f'https://{args.server}'
        values = {
            'APP_HOST': args.server,
            'COURSE_DB_PUBLIC_HOST': args.db_host or args.server,
            'DATA_ROOT': args.data_root or '/data/interop',
            'ENVIRONMENT': 'production',
        }
    elif args.dev:
        mode = 'development'
        files = [base, 'deploy/docker-compose.dev.yml']
        url = 'http://localhost:5173'
        values = {
            'APP_HOST': 'localhost',
            'COURSE_DB_PUBLIC_HOST': 'localhost',
            'DATA_ROOT': args.data_root or './.localdata',
            'ENVIRONMENT': 'dev',
        }
    else:
        mode = 'local'
        files = [base, 'deploy/docker-compose.local.yml']
        url = f'http://localhost:{args.web_port}'
        values = {
            'APP_HOST': 'localhost',
            'COURSE_DB_PUBLIC_HOST': 'localhost',
            'DATA_ROOT': args.data_root or './.localdata',
            'ENVIRONMENT': 'dev',
            'WEB_PORT': str(args.web_port),
        }

    course = bool(args.server or args.course)
    if not args.server:
        mode += ', with courses and sign-in' if course else ', for yourself'
    values.update({
        'PLATFORM_MODE': 'course' if course else 'local',
        # Compose reads these from the env file, so no -p and no -f are needed. The
        # separator is stated, not left to the system default (";" on Windows), so the
        # same file works wherever it was written.
        'COMPOSE_PROJECT_NAME': args.project or ('interop-dev' if args.dev else 'interop'),
        'COMPOSE_PATH_SEPARATOR': ':',
        'COMPOSE_FILE': ':'.join(files),
        'PUBLIC_BASE_URL': url,
        'ALLOWED_ORIGINS': url,
        'COURSE_DB_PUBLIC_PORT': str(args.db_port),
        'DB_PUBLISHED_PORT': str(args.db_port),
        'BOOTSTRAP_ADMIN_EMAIL': args.admin_email or 'admin@example.org',
        'BOOTSTRAP_ADMIN_PASSWORD': alnum(20),
        'POSTGRES_SUPERUSER_PASSWORD': alnum(40),
        'APP_DB_PASSWORD': alnum(40),
        'KG_DB_PASSWORD': alnum(40),
        'MCP_DB_PASSWORD': alnum(40),
        'MCP_SERVICE_KEY': alnum(48),
        'JWT_SECRET': secrets.token_urlsafe(48),
        'APP_ENCRYPTION_KEY': fernet_key(),
        'IP_HASH_SALT': secrets.token_urlsafe(32),
    })
    for key, given in (('OPERATOR_NAME', args.operator_name),
                       ('OPERATOR_PLACE', args.operator_place),
                       ('OPERATOR_EMAIL', args.operator_email)):
        if given:
            values[key] = given

    text = TEMPLATE.read_text(encoding='utf-8').replace('\r\n', '\n')
    for key, value in values.items():
        text = set_value(text, key, value)
    target.write_text(text, encoding='utf-8', newline='\n')
    try:
        target.chmod(0o600)
    except OSError:
        pass  # Windows: the file inherits the folder's permissions.

    operator = all(values.get(k) for k in ('OPERATOR_NAME', 'OPERATOR_PLACE', 'OPERATOR_EMAIL'))
    print(f'Wrote {target}  ({mode})')
    print()
    if args.server and not operator:
        print('Before the first start, fill in OPERATOR_NAME, OPERATOR_PLACE and OPERATOR_EMAIL')
        print('in that file: the imprint, the privacy policy and the terms of use speak for')
        print('you, and the service refuses to start on a server without them.')
        print()
    if target != TARGET:
        print('Check:    python deploy/init_env.py --check ' + str(target))
        print('Next:     docs/CONFIGURATION.md says where this file belongs. Keep it out of git.')
        return 0
    if not args.server:
        shown = [('database', args.db_port, 5432)] + ([] if args.dev else [('web', args.web_port, 8080)])
        for name, port, default in shown:
            if port != default and in_use(default):
                print(f'Note:     port {default} is taken by another program; the {name} port is {port}.')
    needed = [args.db_port] + ([80, 443] if args.server and not args.traefik else [])
    for port in needed:
        if in_use(port):
            print(f'WARNING:  port {port} is taken by another program; the stack cannot start until it is free.')
    if not data_present():
        print(f'FIRST:    {DATA_HELP}\n')
    print('Check:    python deploy/init_env.py --check')
    print('Start:    docker compose --env-file deploy/.env up -d --build')
    if args.dev:
        print('          cd frontend && npm install && npm run dev')
    print(f'Open:     {url}')
    # ASCII only below: a Windows console may not be able to print anything else.
    if not course:
        print('          It opens without a sign-in: this copy is for you alone, on this computer.')
        print('          For a class: PLATFORM_MODE=course in deploy/.env (see docs/CONFIGURATION.md).')
        return 0
    print(f"Sign in:  {values['BOOTSTRAP_ADMIN_EMAIL']} (the password is BOOTSTRAP_ADMIN_PASSWORD")
    print('          in deploy/.env; change it after the first login and remove the line)')
    if args.server:
        print()
        print('The database port is published on loopback only. docs/DNS_AND_EXPOSURE.md says')
        print('how to open it to participants for the days a course runs (HOST_BIND).')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
