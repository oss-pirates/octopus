#!/bin/bash

# exit on error
set -e

# migrate database
python manage.py migrate

# load user groups
python manage.py load_auth_groups

# start webserver
exec gunicorn -c gunicorn.conf.py -k uvicorn.workers.UvicornWorker ${DJANGO_SETTINGS_MODULE%%.*}.asgi
