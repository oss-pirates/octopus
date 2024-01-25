#!/usr/bin/make -f

PYTHON = python
VENV   = .venv
PORT_OCT = 8008
PORT_ONB = 8009
PORT_DIR = 8010
PORT_API = 8011

help:
	@echo "Setup:"
	@echo "  venv           Setup virtual environment"
	@echo "  install        Install dependencies to venv"
	@echo "  install-hooks  Install pre-commit hooks"
	@echo "  hooks          Run pre-commit hooks manually"
	@echo "  upgrade        Upgrade requirements"
	@echo ""
	@echo "Application:"
	@echo "  run            Run the octopus web on port ${PORT_OCT}"
	@echo "  onrun          Run the onboarding web on port ${PORT_ONB}"
	@echo "  dirun          Run the directory web on port ${PORT_DIR}"
	@echo "  apirun         Run GraphQl API on port ${PORT_API}"
	@echo "  worker         Run Celery worker"
	@echo "  beat           Run Celery beat"
	@echo "  shell          Run Django shell"
	@echo ""
	@echo "Database:"
	@echo "  migrations     Generate migrations"
	@echo "  migrate        Run migrations"
	@echo ""
	@echo "Testing:"
	@echo "  test           Run tests"
	@echo "  coverage       Coverage report"
	@echo ""

venv: .venv/bin/python
.venv/bin/python:
	${PYTHON} -m venv ${VENV}

install: venv
	${VENV}/bin/pip install -r requirements/base.txt -r requirements/dev.txt -r requirements/dev.txt

install-hooks:
	pre-commit install --install-hooks

hooks:
	pre-commit run -a

run: venv
	${VENV}/bin/python manage.py runserver ${PORT_OCT}

onrun: venv
	DJANGO_SETTINGS_MODULE=pj_onboarding.settings.dev ${VENV}/bin/python manage.py runserver ${PORT_ONB}

dirun: venv
	DJANGO_SETTINGS_MODULE=pj_directory.settings.dev ${VENV}/bin/python manage.py runserver ${PORT_DIR}

apirun: venv
	DJANGO_SETTINGS_MODULE=pj_api.settings.dev ${VENV}/bin/uvicorn --port ${PORT_API} --reload pj_api.asgi:application

worker: venv
	${VENV}/bin/watchmedo auto-restart -d . -p '*.py' -R -- ${VENV}/bin/celery -A pj_octopus worker --pool solo -E -l INFO

beat: venv
	${VENV}/bin/watchmedo auto-restart -d . -p '*.py' -R -- ${VENV}/bin/celery -A pj_octopus beat -S django -l INFO

shell: venv
	${VENV}/bin/python manage.py shell_plus

migrations: venv
	${VENV}/bin/python manage.py makemigrations

migrate: venv
	${VENV}/bin/python manage.py migrate

test:
	${VENV}/bin/pytest -n auto

coverage:
	${VENV}/bin/pytest -n auto --cov --cov-report term-missing

upgrade:
	(cd requirements && pip-compile -U base.in)
	(cd requirements && pip-compile -U prod.in)
	(cd requirements && pip-compile -U dev.in)

.PHONY: help venv install install-hooks hooks run dirun onrun apirun shell upgrade
.PHONY: migrations migrate test coverage

# EOF
