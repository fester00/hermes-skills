#!/usr/bin/env python3
"""Probe Yandex Disk / Metrika / Webmaster with the token stored in $HERMES_HOME/.env.

Prints HTTP status + first 200 chars of each response body; never prints the token itself.
"""
import json
import os
import urllib.error
import urllib.request
from pathlib import Path

HOME = Path(os.environ.get('HERMES_HOME') or (Path.home() / '.hermes'))
ENV = HOME / '.env'


def token():
    for line in ENV.read_text(encoding='utf-8').splitlines():
        if line.startswith('YANDEX_DISK_TOKEN='):
            return line.split('=', 1)[1].strip()
    raise SystemExit(f'no YANDEX_DISK_TOKEN in {ENV}')


ENDPOINTS = (
    'https://cloud-api.yandex.net/v1/disk/',
    'https://api-metrika.yandex.net/management/v1/counters',
    'https://api.webmaster.yandex.net/v4/user/',
)


def main():
    tok = token()
    print(f'token: {len(tok)} chars, ...{tok[-4:]}')
    for url in ENDPOINTS:
        req = urllib.request.Request(url, headers={'Authorization': 'OAuth ' + tok})
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                body, code = r.read()[:200].decode('utf-8', 'replace'), r.status
        except urllib.error.HTTPError as e:
            body, code = e.read()[:200].decode('utf-8', 'replace'), e.code
        except Exception as e:  # network failure: report, do not mask
            print(f'{url} -> ERROR {e}')
            continue
        print(f'{url} -> HTTP {code} | {body}')


if __name__ == '__main__':
    main()
