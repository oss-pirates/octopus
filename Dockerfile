FROM python:3.10

RUN apt-get update && apt-get install -y \
    # requirements to build python-ldap
    build-essential python3-dev libldap2-dev libsasl2-dev \
    # for Weasyprint
    fonts-roboto \
    && rm -rf /var/lib/apt/lists/*

RUN mkdir /app
WORKDIR /app

COPY requirements requirements/
RUN pip install -r requirements/base.txt -r requirements/prod.txt

COPY . .

RUN bash -c 'adduser --disabled-login --quiet --gecos app app &&  \
             chmod -R o+r /app/ && \
             mkdir /app/media_files && \
             mkdir /app/static_files && \
             chown -R app:app /app/media_files && \
             chown -R app:app /app/static_files && \
             chmod o+x /app/run.sh'
USER app

ENV DJANGO_SETTINGS_MODULE "pj_octopus.settings.prod"

# fake values for required env variables used to run collectstatic during build
RUN DJANGO_SECRET_KEY=x DATABASE_URL=postgres://x/x DJANGO_ALLOWED_HOSTS=x \
    OIDC_RP_CLIENT_ID=x OIDC_RP_CLIENT_SECRET=x OIDC_RP_REALM_URL=x CELERY_BROKER_URL=x \
    python manage.py collectstatic

EXPOSE 8000

CMD ["bash", "run.sh"]
