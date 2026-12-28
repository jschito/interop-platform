"""Entry point: ``python -m geo_kurs`` — one process, port 8000, behind Traefik."""

import logging

import uvicorn

from geo_kurs.server import build_app

logging.basicConfig(level=logging.INFO, format='%(asctime)s %(levelname)-8s %(name)s: %(message)s')
# The tool-call lines (geo_kurs) are the log; the SDK's per-request chatter and httpx's
# request lines would bury them.
for noisy in ('mcp', 'httpx', 'httpx2'):
    logging.getLogger(noisy).setLevel(logging.WARNING)

if __name__ == '__main__':
    # One process on purpose: the sources (sources.py) and the rate limit live in memory.
    uvicorn.run(build_app(), host='0.0.0.0', port=8000, proxy_headers=True,
                forwarded_allow_ips='*', log_level='info', access_log=False)
