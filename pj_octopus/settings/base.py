import logging
from os.path import join
from pathlib import Path

import environ
import sentry_sdk
from sentry_sdk.integrations.celery import CeleryIntegration
from sentry_sdk.integrations.django import DjangoIntegration
from sentry_sdk.integrations.logging import LoggingIntegration

ROOT_DIR = Path(__file__).parents[2]
PROJECT_DIR = Path(__file__).parents[1]

env = environ.FileAwareEnv()
environ.Env.read_env(str(ROOT_DIR / ".env"))

# GENERAL
# ------------------------------------------------------------------------------
DEBUG = env.bool("DJANGO_DEBUG", False)
PROJECT_NAME = "pj_octopus"
ROOT_URLCONF = "pj_octopus.urls"
WSGI_APPLICATION = "pj_octopus.wsgi.application"

# I18N and L10N
# ------------------------------------------------------------------------------
TIME_ZONE = "Europe/Prague"
LANGUAGE_CODE = "cs"
USE_I18N = True
USE_L10N = True
USE_TZ = True
FORMAT_MODULE_PATH = ("octopus.formats",)

# DATABASES
# ------------------------------------------------------------------------------
DATABASES = {"default": env.db("DATABASE_URL")}
DATABASES["default"]["ATOMIC_REQUESTS"] = True

DEFAULT_AUTO_FIELD = "django.db.models.AutoField"

# APPS
# ------------------------------------------------------------------------------
INSTALLED_APPS = [
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "django.contrib.humanize",
    "django.contrib.postgres",
    "django.forms",
    "django_extensions",
    "simple_history",
    "strawberry_django",
    "admin_interface",
    "colorfield",
    "widget_tweaks",
    "rangefilter",
    "sorl.thumbnail",
    "taggit",
    "dal",
    "dal_select2",
    "dal_admin_filters",
    "import_export",
    "django_jsonform",
    "django_celery_beat",
    "django_celery_results",
    "captcha",
    "pirates",
    "pj_octopus.apps.OctopusAdminConfig",
    "shared",
    "octopus",
    "users",
    "people",
    "organization",
    "applications",
    "sync",
    "payments",
    "profiles",
    "notifications",
    "onboarding",
    "directory",
    "elections",
    "comments",
    "messaging",
    "api",
    "emails",
    "stats",
    # must be after onboarding so we can override widget template
    "markdownx",
]

# AUTHENTICATION
# ------------------------------------------------------------------------------
AUTHENTICATION_BACKENDS = ["pirates.auth.PiratesOIDCAuthenticationBackend"]
AUTH_USER_MODEL = "users.User"
LOGIN_REDIRECT_URL = "/"
LOGOUT_REDIRECT_URL = "/"
LOGIN_URL = "/login"

OIDC_RP_CLIENT_ID = env.str("OIDC_RP_CLIENT_ID")
OIDC_RP_CLIENT_SECRET = env.str("OIDC_RP_CLIENT_SECRET")
OIDC_RP_REALM_URL = env.str("OIDC_RP_REALM_URL")
OIDC_RP_SIGN_ALGO = "RS256"
OIDC_OP_JWKS_ENDPOINT = join(OIDC_RP_REALM_URL, "protocol/openid-connect/certs")
OIDC_OP_AUTHORIZATION_ENDPOINT = join(OIDC_RP_REALM_URL, "protocol/openid-connect/auth")
OIDC_OP_TOKEN_ENDPOINT = join(OIDC_RP_REALM_URL, "protocol/openid-connect/token")
OIDC_OP_USER_ENDPOINT = join(OIDC_RP_REALM_URL, "protocol/openid-connect/userinfo")

# MIDDLEWARE
# ------------------------------------------------------------------------------
MIDDLEWARE = [
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "django.middleware.security.SecurityMiddleware",
    "simple_history.middleware.HistoryRequestMiddleware",
]

# STATIC
# ------------------------------------------------------------------------------
STATIC_ROOT = str(ROOT_DIR / "static_files")
STATIC_URL = "/static/"
STATICFILES_FINDERS = [
    "django.contrib.staticfiles.finders.FileSystemFinder",
    "django.contrib.staticfiles.finders.AppDirectoriesFinder",
]
STATICFILES_STORAGE = "django.contrib.staticfiles.storage.ManifestStaticFilesStorage"

# MEDIA
# ------------------------------------------------------------------------------
MEDIA_URL = "/media/"
MEDIA_ROOT = str(ROOT_DIR / "media_files" / "public")

PROTECTED_MEDIA_URL = "/protected-media/"
PROTECTED_MEDIA_ROOT = str(ROOT_DIR / "media_files" / "protected")

# TEMPLATES
# ------------------------------------------------------------------------------
TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [str(PROJECT_DIR / "templates")],
        "OPTIONS": {
            "loaders": [
                "apptemplates.Loader",
                "django.template.loaders.filesystem.Loader",
                "django.template.loaders.app_directories.Loader",
            ],
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "django_settings_export.settings_export",
            ],
        },
    },
]

FORM_RENDERER = "django.forms.renderers.TemplatesSetting"

# SECURITY
# ------------------------------------------------------------------------------
SESSION_COOKIE_HTTPONLY = True
CSRF_COOKIE_HTTPONLY = True
SECURE_BROWSER_XSS_FILTER = True
X_FRAME_OPTIONS = "SAMEORIGIN"

# EMAIL
# ------------------------------------------------------------------------------
EMAIL_CONFIG = env.email("EMAIL_URL", default="consolemail://")
vars().update(EMAIL_CONFIG)

DEFAULT_FROM_EMAIL = env.str(
    "DEFAULT_FROM_EMAIL", default="Členství <clenstvi@pirati.cz>"
)
NOREPLY_FROM_EMAIL = env.str("NOREPLY_FROM_EMAIL", default="noreply@pirati.cz")
MESSAGES_FROM_EMAIL = env.str("MESSAGES_FROM_EMAIL", default="zpravy@pirati.cz")
MESSAGES_FROM_NAME = env.str("MESSAGES_FROM_NAME", default="Zprávy od Pirátů")
VOTING_FROM_EMAIL = env.str("VOTING_FROM_EMAIL", default="helios@pirati.cz")
VOTING_FROM_NAME = env.str("VOTING_FROM_NAME", default="Pirati - Helios Voting")

# LOGGING
# ------------------------------------------------------------------------------
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "verbose": {
            "format": "%(levelname)s %(asctime)s %(module)s %(process)d %(thread)d %(message)s"
        }
    },
    "handlers": {
        "console": {
            "level": "DEBUG",
            "class": "logging.StreamHandler",
            "formatter": "verbose",
        }
    },
    "root": {"level": "INFO", "handlers": ["console"]},
}

# CACHES
# ------------------------------------------------------------------------------
CACHES = {
    "default": env.cache("CACHE_URL", default="locmemcache://"),
    "renditions": env.cache("CACHE_URL", default="locmemcache://"),
}
CACHES["default"]["TIMEOUT"] = 60 * 60 * 24
CACHES["renditions"]["TIMEOUT"] = 60 * 60 * 24

# SENTRY
# ------------------------------------------------------------------------------

SENTRY_DSN = env.str("SENTRY_DSN", default="")
if SENTRY_DSN:
    sentry_sdk.init(
        dsn=SENTRY_DSN,
        integrations=[
            DjangoIntegration(),
            CeleryIntegration(),
            LoggingIntegration(level=logging.INFO, event_level=logging.WARNING),
        ],
        send_default_pii=True,
    )

# CELERY
# ------------------------------------------------------------------------------
CELERY_BROKER_URL = env("CELERY_BROKER_URL")
CELERY_RESULT_BACKEND = "django-db"
CELERY_RESULT_EXTENDED = True
CELERY_RESULT_EXPIRES = 60 * 60 * 24 * 365  # year
CELERY_TASK_ANNOTATIONS = {
    "messaging.tasks.send_message_by_email": {"rate_limit": "20/m"}
}
CELERY_TASK_ROUTES = {
    "organization.tasks.refresh_groups": {"queue": "groups"},
    "messaging.tasks.send_message_by_email": {"queue": "emails"},
    "messaging.tasks.send_voting_message_by_email": {"queue": "emails"},
    "sync.tasks.sync_groups_forum": {"queue": "sync"},
    "sync.tasks.sync_groups_keycloak": {"queue": "sync"},
    "sync.tasks.sync_groups_nextcloud": {"queue": "sync"},
    "sync.tasks.sync_groups_redmine": {"queue": "sync"},
    "sync.tasks.sync_users_redmine": {"queue": "sync"},
}

# 3RD PARTY APPS SETTINGS
# ------------------------------------------------------------------------------

SIMPLE_HISTORY_FILEFIELD_TO_CHARFIELD = True
SIMPLE_HISTORY_REVERT_DISABLED = True

MARKDOWNX_MARKDOWN_EXTENSIONS = ["profiles.markdown", "nl2br"]

CAPTCHA_BACKGROUND_COLOR = "#fafafa"
CAPTCHA_FOREGROUND_COLOR = "#303132"
CAPTCHA_LETTER_ROTATION = (-20, 20)
CAPTCHA_FONT_SIZE = 30
CAPTCHA_IMAGE_SIZE = (120, 47)

TAGGIT_CASE_INSENSITIVE = True
TAGGIT_STRIP_UNICODE_WHEN_SLUGIFYING = True

STRAWBERRY_DJANGO = {
    "MAP_AUTO_ID_AS_GLOBAL_ID": True,
    "USE_DEPRECATED_FILTERS": True,
}

# CUSTOM SETTINGS
# ------------------------------------------------------------------------------

OCTOPUS_ENV = env.str("OCTOPUS_ENV", default="prod")

FORUM_DB_DSN = env.str("FORUM_DB_DSN", default="")
KEYCLOAK_DB_DSN = env.str("KEYCLOAK_DB_DSN", default="")
ZULIP_DB_DSN = env.str("ZULIP_DB_DSN", default="")
NEXTCLOUD_DB_DSN = env.str("NEXTCLOUD_DB_DSN", default="")
MAILTRAIN_DB_DSN = env.str("MAILTRAIN_DB_DSN", default="")
CODIMD_DB_DSN = env.str("CODIMD_DB_DSN", default="")
NALODENI_DB_DSN = env.str("NALODENI_DB_DSN", default="")
ROUNDCUBE_DB_DSN = env.str("ROUNDCUBE_DB_DSN", default="")

FIO_TOKEN = env.str("FIO_TOKEN", default="")

PAYMENTS_ACCOUNT_NUMBER = "2600643105/2010"
# minimální částka pro párování plateb
PAYMENTS_MIN_AMOUNT = 200
# doba kdy má být odesláno upozornění na blížící se platbu
PAYMENT_NOTIFICATION_DAYS = 14
# doba kdy má být odeslána upomínka na splatnost platby
PAYMENT_REMINDER_DAYS = 7
# doba po splatnosti po které se člen dostane do přehledových emailů
PAYMENT_OVERDUE_DAYS = 14
# doba po které bude pozastaveno členství pro nezaplacení
PAYMENT_SUSPENSION_DAYS = 31
# doba po kterou se platba počítá do stejného roku jako opakovaná
PAYMENT_REPEATED_MONTHS = 10

# dny kdy se posílají přehledy nových žádostí pro POS
APPLICATIONS_EMAIL_KOKS_WEEKDAYS = [7]
APPLICATIONS_EMAIL_POS_WEEKDAYS = [7]

EMAIL_DOMAIN = "pirati.cz"
INTERNAL_EMAIL_DOMAIN = "intranet.pirati.cz"

FORUM_PROFILE_URL = "https://forum.pirati.cz/memberlist.php?mode=viewprofile&u="
FORUM_GROUP_URL = "https://forum.pirati.cz/memberlist.php?mode=group&g="
FORUM_POSTS_URL = "https://forum.pirati.cz/search.php?author_id={}&sr=posts"
KEYCLOAK_PROFILE_URL = "https://keycloak.intranet.pirati.cz/auth/admin/master/console/#/pirati/users/{}/settings"
NALODENI_PROFILE_URL = "https://nalodeni.pir-test.eu/person/{}/"
ZULIP_CHANNEL_URL = "https://zulip.pirati.cz/#narrow/stream/{}"

BANNED_REGISTRATION_EMAILS = env.list(
    "BANNED_REGISTRATION_EMAILS", default=["pirati.cz"]
)

# setřídění aplikací a modelů na úvodní stránce
OCTOPUS_APPS_ORDER = [
    "people",
    "organization",
    "applications",
    "messaging",
    "elections",
    "payments",
    "notifications",
    "profiles",
    "emails",
    "comments",
    "octopus",
    "sync",
]
OCTOPUS_APP_MODELS_ORDER = {
    "people": [
        "Person",
        "MemberProxy",
        "SupporterProxy",
        "NewPersonProxy",
        "PersonContactsProxy",
        "PersonEvent",
        "PersonEventSyncProxy",
        "InterestTag",
        "SkillTag",
        "NalodeniTag",
        "PersonActionLog",
    ],
    "applications": [
        "VerificationApplication",
        "SupporterApplication",
        "MembershipApplication",
        "PaperApplication",
    ],
    "organization": [
        "Team",
        "TeamMembership",
        "Group",
        "GroupMembership",
        "GroupMembershipLog",
    ],
    "elections": ["Election", "CandidatesList", "Candidate"],
    "messaging": ["Message", "VotingMessage", "SmsCounter"],
}

OCTOPUS_MATOMO_ID = env.str("OCTOPUS_MATOMO_ID", default="")
ONBOARDING_MATOMO_ID = env.str("ONBOARDING_MATOMO_ID", default="")
DIRECTORY_MATOMO_ID = env.str("DIRECTORY_MATOMO_ID", default="")

OCTOPUS_URL = env.str("OCTOPUS_URL", default="https://chobotnice.pirati.cz")
ONBOARDING_URL = env.str("ONBOARDING_URL", default="https://profil.pirati.cz")
DIRECTORY_URL = env.str("DIRECTORY_URL", default="https://lide.pirati.cz")

# doba expirace žádosti o změnu emailu
EMAIL_CHANGE_EXPIRATION_DAYS = 3

KEYCLOAK_API_URL = env.str("KEYCLOAK_API_URL", default="")
KEYCLOAK_API_USER = env.str("KEYCLOAK_API_USER", default="")
KEYCLOAK_API_PASS = env.str("KEYCLOAK_API_PASS", default="")
KEYCLOAK_API_REALM = env.str("KEYCLOAK_API_REALM", default="")
KEYCLOAK_API_USER_REALM = env.str("KEYCLOAK_API_USER_REALM", default=None)

ZULIP_API_KEY = env.str("ZULIP_API_KEY", default="")
ZULIP_API_EMAIL = env.str("ZULIP_API_EMAIL", default="")
ZULIP_API_SITE = env.str("ZULIP_API_SITE", default="https://zulip.pirati.cz")
ZULIP_REALM_ID = env.int("ZULIP_REALM_ID", default=2)
ZULIP_API_KEY_MESSAGES = env.str("ZULIP_API_KEY_MESSAGES", default="")
ZULIP_API_EMAIL_MESSAGES = env.str("ZULIP_API_EMAIL_MESSAGES", default="")
ZULIP_API_KEY_VOTING = env.str("ZULIP_API_KEY_VOTING", default="")
ZULIP_API_EMAIL_VOTING = env.str("ZULIP_API_EMAIL_VOTING", default="")

ZULIP_DEFAULT_STREAMS = tuple(map(int, env.list("ZULIP_DEFAULT_STREAMS", default="")))
ZULIP_DEFAULT_STREAMS_MEMBER = tuple(
    map(int, env.list("ZULIP_DEFAULT_STREAMS_MEMBER", default=""))
)
ZULIP_DEFAULT_STREAMS_SUPPORTER = tuple(
    map(int, env.list("ZULIP_DEFAULT_STREAMS_SUPPORTER", default=""))
)
ZULIP_NOT_VERIFIED_MARK = "⁉"

ALLOW_CHANGES_IN_REMOTE_SYSTEMS = env.bool("ALLOW_CHANGES_IN_REMOTE_SYSTEMS", False)

COMMENT_EDIT_TIME = 3600

SEND_NOTIFICATIONS = env.bool("SEND_NOTIFICATIONS", True)
SEND_ONBOARDING_EMAILS = env.bool("SEND_ONBOARDING_EMAILS", True)
SEND_MESSAGES = env.bool("SEND_MESSAGES", True)

MAILTRAIN_API_URL = env.str("MAILTRAIN_API_URL", default="")
MAILTRAIN_API_TOKEN = env.str("MAILTRAIN_API_TOKEN", default="")
MAILTRAIN_MOSAICO_TEMPLATE_ID = 1
MAILTRAIN_SEND_CONFIGURATION_ID = 1

MAIN_MAILTRAIN_LIST_ID = "owbQAhrDPt"

DEFAULT_MAILBOX_QUOTA = 2 * 1024 * 1024 * 1024  # 2GB

EMPTY_ALIAS_EMAIL = env.str("EMPTY_ALIAS_EMAIL", default="ztraceno@pirati.cz")

SMS_PRICE = 80  # hundreds of Kč

SMS_GATE_URL = env.str("SMS_GATE_URL", default="https://sms.pir-test.eu")
SMS_GATE_APPID = env.str("SMS_GATE_APPID", default="octopus")
SMS_GATE_TOKEN = env.str("SMS_GATE_TOKEN", default="")

HELIOS_URL = env.str("HELIOS_URL", default="https://helios.pirati.cz")
HELIOS_API_TOKEN = env.str("HELIOS_API_TOKEN", default="")

PZ_API_URL = env.str("PZ_API_URL", default="https://z.pirati.cz/api/")
PZ_API_SECRET = env.str("PZ_API_SECRET", default="")
PZ_SHORT_URL = env.str("PZ_SHORT_URL", default="https://pi2.cz/")

REDMINE_URL = env.str("REDMINE_URL", default="https://redmine.pirati.cz")
REDMINE_API_KEY = env.str("REDMINE_API_KEY", default="")
REDMINE_DB_DSN = env.str("REDMINE_DB_DSN", default="")

# SETTINGS EXPORT INTO TEMPLATES
# ------------------------------------------------------------------------------

SETTINGS_EXPORT = [
    "OCTOPUS_ENV",
    "ONBOARDING_MATOMO_ID",
    "DIRECTORY_MATOMO_ID",
    "OCTOPUS_MATOMO_ID",
    "SEND_MESSAGES",
]
