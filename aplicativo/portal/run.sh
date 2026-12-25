#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")"
umask 077
if [ -z "${APP_SECRET:-}" ];then
 if [ ! -e .secret ];then (set -C; openssl rand -hex 32 > .secret);fi
 export APP_SECRET="$(cat .secret)"
fi
exec .venv/bin/gunicorn --no-control-socket -w 1 --threads 4 -b "${BIND:-127.0.0.1:5180}" service:app
