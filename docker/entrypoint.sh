#!/usr/bin/env sh
set -eu

# The container is a production entry point, not the local dev server.
export DJANGO_ENV=production

python manage.py migrate --noinput
python manage.py collectstatic --noinput

exec python -m gunicorn \
    knowledge_base.wsgi:application \
    --bind 0.0.0.0:${PORT:-8000} \
    --workers ${WEB_CONCURRENCY:-3}
