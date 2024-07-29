# Chobotnice

Aplikace na správu lidí a organizační struktury Pirátské strany.

[![code style: Black](https://img.shields.io/badge/code%20style-Black-000000)](https://github.com/psf/black)
[![powered by: Django](https://img.shields.io/badge/powered%20by-Django-0C4B33)](https://www.djangoproject.com)

## Pod pokličkou

### Struktura projektu

    .
    ├── api             = app na GraphQL API
    ├── applications    = app na žádosti o ověření, členství, atd.
    ├── comments        = app na komentáře v administraci
    ├── directory       = app na web adresáře
    ├── elections       = app na volby a kandidátní listiny
    ├── messages        = app na hromadné zprávy
    ├── notifications   = app na emailové a jiné notifikace
    ├── octopus         = app na admin rozhraní chobotnice
    ├── onboarding      = app na web nalodění
    ├── organization    = app na týmy a skupiny
    ├── payments        = app na členské příspěvky
    ├── people          = app na lidi
    ├── profiles        = app na osobní medailonky
    ├── sync            = app na synchronizace a importy
    ├── users           = app s custom user modelem a SSO, apod.
    ├── pj_octopus      = Django projekt s konfigurací admin rozhraní chobotnice
    ├── pj_onboarding   = Django projekt s konfigurací webu nalodění
    ├── pj_directory    = Django projekt s konfigurací webu adresáře
    └── pj_api          = Django projekt s konfigurací GraphQL API

*Django weby se skládají z aplikací a projektů. Aplikace jsou funkční moduly,
které plní roli od knihovny až po webové rozhraní. Ideálně jsou znovupoužitelné.
Projekty jsou sada instalačních konfigurací pro sadu aplikací. A zde tedy máme
tři projekty, pro tři webová rozhraní, které sdílejí stejné aplikace.*

### GraphQL API

API je postaveno na standardu [GraphQL](https://graphql.org). Pro stránkování
je implementována specifikace [Relay](https://relay.dev/docs/guides/graphql-server-specification/).

#### Authorizace

Pro přístup k neveřejným informacím v API je třeba spolu s požadavkem poslat
v HTTP hlavičce authorizační token. Jako např.:

    Authorization: Bearer 5aMOd4a455JHJKhda4789dsapqPOj

## Deployment

### Konfigurace

Protože máme tři Django projekty s konfigurací, může být potřeba zvolit který se
má použít. A to přes proměnnou `DJANGO_SETTINGS_MODULE`, která má všude default
vedoucí na `pj_octopus`. Chceme-li ale spustit např. `manage.py` pro jiný
projekt, můžeme to udělat jako:

    $ DJANGO_SETTINGS_MODULE="pj_onboarding.settings.dev" python manage.py runserver

Je třeba nastavit environment proměnné:

| proměnná | default | popis |
| --- | --- | --- |
| `DATABASE_URL` | | DSN k databázi (např. `postgres://user:pass@localhost:5342/majak`) |
| `OIDC_RP_REALM_URL` | | OpenID server realm URL (např. `http://localhost:8080/auth/realms/master/`) |
| `OIDC_RP_CLIENT_ID` | | OpenID Client ID |
| `OIDC_RP_CLIENT_SECRET` | | OpenID Client Secret |
| `CELERY_BROKER_URL` | | Celery Broker (např. `redis://localhost`) |

V produkci musí být navíc nastaveno:

| proměnná | default | popis |
| --- | --- | --- |
| `DJANGO_SECRET_KEY` | | tajný šifrovací klíč |
| `DJANGO_ALLOWED_HOSTS` | | allowed hosts (více hodnot odděleno čárkami) |
| `DJANGO_SETTINGS_MODULE` | `pj_octopus.settings.prod` | produkční settings |
| `EMAIL_URL` | consolemail:// | DSN k emailovému serveru (např. `smtp://user:pass@localhost:25`) |

Různé:

| proměnná | default | popis |
| --- | --- | --- |
| `OCTOPUS_ENV` | prod | `prod`/`test`/`dev` prostředí kde Chobotnice běží |
| `SENTRY_DSN` | | pokud je zadáno, pády se reportují do Sentry |
| `FORUM_DB_DSN` | | DSN k databázi fóra |
| `NEXTCLOUD_DB_DSN` | | DSN k databázi Nextcloud |
| `KEYCLOAK_DB_DSN` | | DSN k databázi Keycloak |
| `KEYCLOAK_API_URL` | | URL k API Keycloak |
| `KEYCLOAK_API_USER` | | uživatel k API Keycloak |
| `KEYCLOAK_API_PASS` | | heslo k API Keycloak |
| `KEYCLOAK_API_REALM` | | název realm k API Keycloak |
| `KEYCLOAK_API_USER_REALM` | | název realm uživatele k API Keycloak (pokud se liší) |
| `ALLOW_CHANGES_IN_REMOTE_SYSTEMS` | False | může provádět změny ve vzdálených systémech? Keycloak, Forum, ... |
| `FIO_TOKEN` | | Fio API token k účtu členských příspěvků |
| `BANNED_REGISTRATION_EMAILS`| pirati.cz | zakázané domény pro registrační emaily (více hodnot oddělených čárkami) |
| `OCTOPUS_MATOMO_ID` | | Matomo ID pro Chobotnici |
| `ONBOARDING_MATOMO_ID` | | Matomo ID pro nalodění |
| `DIRECTORY_MATOMO_ID` | | Matomo ID pro adresář |
| `OCTOPUS_URL` | https://chobotnice.pirati.cz | URL kde běží chobotnice |
| `ONBOARDING_URL` | https://profil.pirati.cz | URL kde běží nalodění |
| `DIRECTORY_URL` | https://lide.pirati.cz | URL kde běží adresář |
| `DEFAULT_FROM_EMAIL` | `Členství <clenstvi@pirati.cz>` | Adresa odesílatele emailů z chobotnice |
| `NOREPLY_FROM_EMAIL` | `noreply@pirati.cz` | Adresa odesílatele emailů bez odpovědi |
| `MESSAGES_FROM_EMAIL` | `zpravy@pirati.cz` | Adresa odesílatele emailů zpráv |
| `MESSAGES_FROM_NAME` | Zprávy od Pirátů | Jméno odesílatele emailů zpráv |
| `VOTING_FROM_EMAIL` | `helios@pirati.cz` | Adresa odesílatele emailů hlasovacích zpráv |
| `VOTING_FROM_NAME` | Pirati - Helios Voting | Jméno odesílatele emailů hlasovacích zpráv |
| `SEND_NOTIFICATIONS` | True | Posílat notifikační zprávy/emaily |
| `SEND_ONBOARDING_EMAILS` | True | Posílat emaily z nalodění (registrace apod.) |
| `SEND_MESSAGES` | True | Posílat zprávy |
| `ZULIP_DB_DSN` | | DSN k databázi Zulip |
| `ZULIP_API_SITE` | https://zulip.pirati.cz | adresa kde běží Zulip |
| `ZULIP_API_KEY` | | API klíč k Zulipu bota Chobotnice |
| `ZULIP_API_EMAIL` | | e-mail bota Chobotnice |
| `ZULIP_API_KEY_MESSAGES` | | API klíč k Zulipu pro bota na zprávy |
| `ZULIP_API_EMAIL_MESSAGES` | | e-mail bota na zprávy |
| `ZULIP_API_KEY_VOTING` | | API klíč k Zulipu pro bota na hlasovací zprávy |
| `ZULIP_API_EMAIL_VOTING` | | e-mail bota na hlasovací zprávy |
| `ZULIP_REALM_ID` | 2 | ID Zulip Realmu |
| `ZULIP_DEFAULT_STREAMS` | | výchozí Zulip kanály pro nové uživatele (ID oddělené čárkou) |
| `ZULIP_DEFAULT_STREAMS_MEMBER` | | výchozí Zulip kanály pro členy (ID oddělené čárkou) |
| `ZULIP_DEFAULT_STREAMS_SUPPORTER` | | výchozí Zulip kanály pro RegP (ID oddělené čárkou) |
| `MAILTRAIN_DB_DSN` | | DSN k databázi Mailtrain |
| `MAILTRAIN_API_URL` | | URL k API Mailtrain |
| `MAILTRAIN_API_TOKEN` | | token k API Mailtrain |
| `NALODENI_DB_DSN` | | DSN k databázi Nalodění |
| `EMPTY_ALIAS_EMAIL` | `ztraceno@pirati.cz` | cíl pro emailové účty typu alias bez definovaných cílů |
| `ROUNDCUBE_DB_DSN` | | DSN k databázi Roundcube |
| `HELIOS_URL` | https://helios.pirati.cz | URL k Helios |
| `HELIOS_API_TOKEN` | | API token pro Helios |
| `PZ_API_URL` | https://z.pirati.cz/api | URL k API Pirátského zkracovače |
| `PZ_API_SECRET_FILE` | | cesta k Docker secret s klíčem pro API Pirátského zkracovače |
| `PZ_SHORT_URL` | https://pi2.cz/ | základ pro zkrácené URL Pirátského zkracovače |
| `REDMINE_URL` | https://redmine.pirati.cz | URL k Redmine |
| `REDMINE_API_KEY` | | API key pro Redmine |
| `REDMINE_DB_DSN` | | DSN k databázi Redmine |

### Management commands

Pro vytvoření nebo aktualizaci skupin oprávnění je třeba zavolat command:

* `load_auth_groups`

Je součástí `run.sh` pro spuštění aplikace v Docker kontejneru.

Pro import jednotlivců, kteří nebyli v People, slouží command:

* `import_person`

Přes CRON je třeba na pozadí spouštět Django `manage.py` commandy:

* `clearsessions` - maže expirované sessions (denně až týdně)
* `clean_duplicate_history --auto` - maže duplicitní záznamy v historii, viz
  dokumentace [django-simple-history](https://django-simple-history.readthedocs.io/en/latest/utils.html)
* `background_tasks` - různé úlohy na pozadí (úklid, odesílání emailů které selhaly, ...)
  splatnosti
* `sync_zulip` - synchronizace se Zulipem
* `refresh_groups` - aktualizace skupin (pouštět po přidání nových konfigurací skupin)

Pomocí Django Celery Beat je třeba nastavit pravidelné spouštění tasků:

* `messages.tasks.send_scheduled_messages` - posílá naplánované zprávy (~ 5 min)
* `payments.tasks.fetch_payments` - stahuje platby členských příspěvků z API Fio banky (~ 5 min)
* `payments.tasks.process_payments` - zpracovává notifikace a události plateb (~ 1 hod, ve dne)
* `sync.tasks.sync_groups_forum` - sync skupin s fórem (~ 5 min)
* `sync.tasks.sync_groups_nextcloud` - sync skupin s Nextcloud (~ 5 min)
* `sync.tasks.sync_groups_keycloak` - sync skupin s Keycloak (~ 5 min)
* `sync.tasks.sync_users_redmine` - sync uživatelů s Redmine (~ 5 min)
* `sync.tasks.sync_groups_redmine` - sync skupin s Redmine (~ 5 min)

### Téma pro admin

Téma využívající [django-admin-interface](https://github.com/fabiocaccamo/django-admin-interface)
nahrajete příkazem:

    python manage.py loaddata admin_interface_theme_pirati.json

Logo chobotnice je umístěno v `octopus/admin/static/admin/chobotnice.png`. Je
třeba ho uploadovat v nastavení tématu "Piráti".

Je tam i `chobotnice-test.png` pro odlišení testovací instalace a
`chobotnice-dev.png` pro lokální vývojovou verzi.

## Vývoj

Pro vývoj je definován pomocný `Makefile` pro časté akce. Pro nápovědu zavolej:

    $ make help

### Lokální instalace a spuštění

#### Vytvoření virtualenv pro instalaci závislostí

Vytvoř virtualenv:

    $ make venv

Vytvoří virtualenv ve složce `.venv`. Předpokládá že výchozí `python` v terminálu
je Python 3. Pokud tomu tak není, použijte třeba [Pyenv](https://github.com/pyenv/pyenv)
pro instalaci více verzí Pythonu bez rizika rozbití systému.

#### Aktivace virtualenvu

Před prací na projektu je třeba aktivovat virtualenv. To bohužel nejde dělat
pomocí nástroje `make`. Je třeba zavolat příkaz:

    $ source .venv/bin/activate

Můžete asi na to vytvořit alias pro shell. Do `~/.bash_profile` nebo `~/.zshrc`
nebo jiného konfiguračního souboru dle vašeho shellu přidejte:

    alias senv='source .venv/bin/activate'

A pak můžete virtualenv aktivovat pouze jednoduchým voláním:

    $ senv

Pro sofistikovanější řešení, které vám aktivuje virtualenv při změně adresáře na
adresář s projektem, slouží nástroj [direnv](https://direnv.net/).

Deaktivace virtualenvu se dělá příkazem:

    $ deactivate

#### Instalace závislostí

V aktivovaném virtualenvu spusťte:

    $ make install

To nainstaluje Pythonní závislosti pro vývoj projektu na lokále.

#### Nastavení environment proměnných

Environment proměnné (viz konfigurace výše) se načítají ze souboru `.env`, který
může vypadat takto:

    DATABASE_URL=postgres://db:db@localhost:5432/octopus
    OIDC_RP_REALM_URL=http://localhost:8080/auth/realms/master/
    OIDC_RP_CLIENT_ID=octopus
    OIDC_RP_CLIENT_SECRET=abcd

Pro lokální vývoj obsahují settings tyto výchozí hodnoty:

    DEBUG = True
    ALLOWED_HOSTS = ["*"]

### Management projektu

#### Migrace databáze

Aplikuj migrace databáze:

    $ make migrate

Při změně modelů vygeneruj migrace pomocí:

    $ make migrations

#### Spuštění development serveru

Django development server s admin rozhraním chobotnice na portu `8008` se spustí
příkazem:

    $ make run

Poté můžete otevřít web na adrese [http://localhost:8008](http://localhost:8008)

Obdobně lze spustit web nalodění (onborading) na portu `8009`:

    $ make onrun

Nebo web adresáře (directory) na portu `8010`:

    $ make dirun

Nebo API na portu `8011`:

    $ make apirun

#### Django shell

Django shell používající `shell_plus` z Django extensions spustíte:

    $ make shell

### Testy

Používá se testovací framework [pytest](https://pytest.org). Spuštění testů:

    $ pytest

Případně přes `make`, ale bez možnosti parametrizovat spuštění testů:

    $ make test

Coverage report:

    $ make coverage

Paralelizace testů pro rychlejší běh zejména všech zároveň:

    $ pytest -n auto

### Code quality

K formátování kódu se používá [black](https://github.com/psf/black). Doporučujeme
ho nainstalovat do vašeho editoru kódu, aby soubory přeformátoval po uložení.

Přeformátování kódu nástrojem `black` je součástí `pre-commit` hooks (viz níže).

Součástí `pre-commit` hooků je také automatické seřazení importů v Pythonních
souborech nástrojem [isort](https://github.com/timothycrosley/isort/).

### Pre-commit hooky

Použivá se [pre-commit](https://pre-commit.com/) framework pro management git
pre-commit hooks.

Máte-li pre-commit framework [nainstalovaný](https://pre-commit.com/#installation)
spusttě příkaz:

    $ make install-hooks

Ten naisntaluje hooky pro projekt. A poté při každém commitu dojde k požadovaným
akcím na změněných souborech.

Ručně se dají hooky na všechny soubory spustit příkazem:

    $ make hooks

## Upgrade závislostí

K upgrade se používají [pip-tools](https://github.com/jazzband/pip-tools) (`pip install pip-tools`):

    $ cd requirements/
    $ pip-compile -U base.in
    $ pip-compile -U prod.in
    $ pip-compile -U dev.in

Tím se vygenerují `base.txt`, `prod.txt` a `dev.txt`.

Nebo to stejné lze provést příkazem:

    $ make upgrade
