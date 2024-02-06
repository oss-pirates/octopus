import secrets
from enum import IntEnum

from django.conf import settings
from sqlalchemy.sql import delete, func, insert, select, update

from .utils import LazyDB, skip_on_dry_run

DEFAULT_GROUP = 2  # Registrovaní uživatelé
NEW_MEMBERS_GROUP = 97  # Noví členové fóra

DEFAULT_GROUPS = [DEFAULT_GROUP, NEW_MEMBERS_GROUP]

OAUTH_PROVIDER = "pirati"


def get_default_user_data():
    return {
        "user_type": 0,
        "group_id": 2,
        "user_permissions": "",
        "user_perm_from": 0,
        "user_ip": "",
        "user_regdate": 0,
        "username": None,
        "username_clean": None,
        # unusable random string as password to confuse hackers
        "user_password": secrets.token_urlsafe(32),
        "user_passchg": 0,
        "user_email": None,
        "user_birthday": "",
        "user_lastvisit": 0,
        "user_lastmark": 0,
        "user_lastpost_time": 0,
        "user_lastpage": "",
        "user_last_confirm_key": "",
        "user_last_search": 0,
        "user_warnings": 0,
        "user_last_warning": 0,
        "user_login_attempts": 0,
        "user_inactive_reason": 0,
        "user_inactive_time": 0,
        "user_posts": 0,
        "user_lang": "cs",
        "user_timezone": "Europe/Prague",
        "user_dateformat": "d M Y, H:i",
        "user_style": 15,
        "user_rank": 50,
        "user_colour": "009ddc",
        "user_new_privmsg": 0,
        "user_unread_privmsg": 0,
        "user_last_privmsg": 0,
        "user_message_rules": 0,
        "user_full_folder": -3,
        "user_emailtime": 0,
        "user_topic_show_days": 0,
        "user_topic_sortby_type": "t",
        "user_topic_sortby_dir": "d",
        "user_post_show_days": 0,
        "user_post_sortby_type": "t",
        "user_post_sortby_dir": "a",
        "user_notify": 0,
        "user_notify_pm": 1,
        "user_notify_type": 0,
        "user_allow_pm": 1,
        "user_allow_viewonline": 1,
        "user_allow_viewemail": 1,
        "user_allow_massemail": 1,
        "user_options": 230271,
        "user_avatar": "",
        "user_avatar_type": "",
        "user_avatar_width": 0,
        "user_avatar_height": 0,
        "user_sig": "",
        "user_sig_bbcode_uid": "",
        "user_sig_bbcode_bitfield": "",
        "user_jabber": "",
        "user_actkey": "",
        "user_newpasswd": "",
        "user_form_salt": "",
        "user_karma": 0,
        "user_karma_powered": 0,
        "user_karma_enable": 1,
        "user_karma_notify_email": 0,
        "user_karma_notify_pm": 1,
        "user_karma_notify_jabber": 0,
        "user_karma_toplist": 1,
        "user_karma_toplist_users": 3,
        "user_karma_comments_per_page": 15,
        "user_karma_comments_self": 1,
        "user_karma_comments_show_days": 0,
        "user_karma_comments_sortby_type": "t",
        "user_karma_comments_sortby_dir": "d",
        "user_new": 1,
        "user_reminded": 0,
        "user_reminded_time": 0,
        "user_digest_type": "NONE",
        "user_digest_format": "HTML",
        "user_digest_show_mine": 1,
        "user_digest_send_on_no_posts": 0,
        "user_digest_send_hour_gmt": 0.00,
        "user_digest_show_pms": 1,
        "user_digest_max_posts": 0,
        "user_digest_min_words": 0,
        "user_digest_remove_foes": 0,
        "user_digest_sortby": "board",
        "user_digest_max_display_words": 0,
        "user_digest_reset_lastvisit": 1,
        "user_digest_filter_type": "ALL",
        "user_digest_pm_mark_read": 0,
        "user_digest_new_posts_only": 0,
        "user_digest_attachments": 1,
        "user_digest_block_images": 0,
        "user_digest_has_unsubscribed": 0,
        "user_digest_last_sent": 0,
        "user_digest_no_post_text": 0,
        "user_digest_toc": 0,
        "user_digest_popular": 0,
        "user_digest_popularity_size": 5,
    }


def get_default_user_profile_data():
    return {
        "pf_profese": "",
        "pf_fullname": "",
        "pf_skype": "",
        "pf_smsnumber": "",
        "pf_gestor": "",
        "pf_datumclprispevku": "0- 0-   0",
        "pf_vyseclprispevku": -1,
        "pf_vznikclenstvi": "0- 0-   0",
        "pf_dalsiclprispevek": "0- 0-   0",
        "pf_datumupominky": "0- 0-   0",
        "pf_idclena": 0,
        "pf_smsmail": "",
        "pf_rok_vzniku_cr": "1993",
        "pf_zobraz_na_mape": 0,
        "pf_skolitel": "",
        "pf_pruvodce": "",
        "pf_phpbb_interests": "",
        "pf_phpbb_occupation": "",
        "pf_phpbb_icq": "",
        "pf_phpbb_website": "",
        "pf_phpbb_yahoo": "",
        "pf_phpbb_location": "",
        "pf_phpbb_facebook": "",
        "pf_phpbb_skype": "",
        "pf_phpbb_twitter": "",
        "pf_phpbb_youtube": "",
        "pf_hostuje": "",
    }


SYNC_GROUP_TYPES = (0, 1)

SPECIFIC_GROUP_IDS = (
    257,  # BAN
    126,  # Bez hlasovani
    378,  # Hromadne zpravy
    538,  # Mailove aliasy
    726,  # Overene osoby
    283,  # SpamBAN
    403,  # Spravci stylu
    256,  # Databaze svobodne hudby
    208,  # Obhajoba
    131,  # PO pracovni
    677,  # Priprava programu 2021
    437,  # KS - bez zarazeni
)


def exclude_forum_specific_groups(groups):
    out = []
    for group in groups:
        if group.group_type not in SYNC_GROUP_TYPES:
            continue
        if group.group_id in SPECIFIC_GROUP_IDS:
            continue
        if group.group_name.startswith("[archiv] "):
            continue
        out.append(group)
    return out


class ForumDB(LazyDB):
    """
    Pomocná třída pro práci s databází fóra phpBB.
    """

    class UserType(IntEnum):
        ACTIVE = 0
        DISABLED = 1
        BOT = 2

    REFLECT_TABLES = [
        "phpbb_users",
        "phpbb_groups",
        "phpbb_user_group",
        "phpbb_profile_fields_data",
        "phpbb_oauth_accounts",
        "phpbb_posts",
    ]

    def get_dsn(self):
        if not settings.FORUM_DB_DSN:
            raise RuntimeError("V konfiguraci chybí FORUM_DB_DSN.")
        return settings.FORUM_DB_DSN

    @property
    def phpbb_users(self):
        return self.metadata.tables["phpbb_users"]

    @property
    def phpbb_groups(self):
        return self.metadata.tables["phpbb_groups"]

    @property
    def phpbb_user_group(self):
        return self.metadata.tables["phpbb_user_group"]

    @property
    def phpbb_profile_fields_data(self):
        return self.metadata.tables["phpbb_profile_fields_data"]

    @property
    def phpbb_oauth_accounts(self):
        return self.metadata.tables["phpbb_oauth_accounts"]

    @property
    def phpbb_posts(self):
        return self.metadata.tables["phpbb_posts"]

    def select_user_by_id(self, user_id):
        statement = select(self.phpbb_users).where(
            self.phpbb_users.c.user_id == user_id
        )
        return self.to_namespace(self.fetchone(statement))

    def select_user_by_username(self, username):
        statement = select(self.phpbb_users).where(
            self.phpbb_users.c.username_clean == username.lower()
        )
        return self.to_namespace(self.fetchone(statement))

    def select_all_clean_usernames(self):
        statement = select(self.phpbb_users.c.username_clean)
        return [row[0] for row in self.fetchall(statement)]

    def select_all_groups(self):
        statement = select(self.phpbb_groups)
        return [self.to_namespace(g) for g in self.fetchall(statement)]

    def select_all_group_members(self):
        statement = select(
            self.phpbb_user_group.c.group_id, self.phpbb_user_group.c.user_id
        ).where(self.phpbb_user_group.c.user_pending == 0)
        return [self.to_namespace(row) for row in self.fetchall(statement)]

    def select_supporters(self):
        statement = (
            select(self.phpbb_user_group.c.user_id.distinct())
            .where(
                self.phpbb_groups.c.group_name.like("RegP %"),
                self.phpbb_user_group.c.user_pending == 0,
            )
            .select_from(
                self.phpbb_user_group.join(
                    self.phpbb_groups,
                    self.phpbb_user_group.c.group_id == self.phpbb_groups.c.group_id,
                )
            )
        )
        return [row[0] for row in self.fetchall(statement)]

    def select_group_members(self, group_id):
        statement = select(self.phpbb_user_group.c.user_id).where(
            self.phpbb_user_group.c.group_id == group_id,
            self.phpbb_user_group.c.user_pending == 0,
        )
        return [row[0] for row in self.fetchall(statement)]

    def select_user_groups(self, user_id):
        statement = select(self.phpbb_user_group.c.group_id).where(
            self.phpbb_user_group.c.user_id == user_id,
            self.phpbb_user_group.c.user_pending == 0,
        )
        return [row[0] for row in self.fetchall(statement)]

    def select_group(self, group_id):
        statement = select(self.phpbb_groups).where(
            self.phpbb_groups.c.group_id == group_id
        )
        return self.to_namespace(self.fetchone(statement))

    def select_posts_count(self, user_id):
        statement = select(func.count(self.phpbb_posts.c.post_id)).where(
            self.phpbb_posts.c.poster_id == user_id
        )
        return self.scalar_one(statement)

    def is_username_available(self, username, current_user_id=None):
        user = self.select_user_by_username(username.lower())
        if user is None:
            return True
        if current_user_id and user.user_id == current_user_id:
            return True
        return False

    @skip_on_dry_run()
    def update_user(self, user_id, **values):
        statement = (
            update(self.phpbb_users)
            .where(self.phpbb_users.c.user_id == user_id)
            .values(**values)
        )
        self.execute(statement)

    @skip_on_dry_run()
    def update_group(self, group_id, **values):
        statement = (
            update(self.phpbb_groups)
            .where(self.phpbb_groups.c.group_id == group_id)
            .values(**values)
        )
        self.execute(statement)

    @skip_on_dry_run()
    def update_username(self, user_id, username):
        self.update_user(user_id, username=username, username_clean=username.lower())

    def select_registration_emails(self):
        statement = select(self.phpbb_users.c.user_id, self.phpbb_users.c.user_email)
        return self.fetchall(statement)

    @skip_on_dry_run()
    def update_email(self, user_id, email):
        self.update_user(user_id, user_email=email)

    def select_passwords(self):
        statement = select(self.phpbb_users.c.user_id, self.phpbb_users.c.user_password)
        return self.fetchall(statement)

    @skip_on_dry_run()
    def update_password(self, user_id, password):
        self.update_user(user_id, user_password=password)

    @skip_on_dry_run()
    def insert_user(self, username, email, reg_date):
        data = get_default_user_data()
        data.update(
            {
                "username": username,
                "username_clean": username.lower(),
                "user_email": email,
                "user_regdate": reg_date,
            }
        )
        statement = insert(self.phpbb_users).values(**data)
        self.execute(statement)

    @skip_on_dry_run()
    def insert_default_profile(self, user_id):
        data = get_default_user_profile_data()
        data.update({"user_id": user_id})
        statement = insert(self.phpbb_profile_fields_data).values(**data)
        self.execute(statement)

    @skip_on_dry_run()
    def insert_user_group(self, user_id, group_id):
        data = {"group_id": group_id, "user_id": user_id, "user_pending": 0}
        statement = insert(self.phpbb_user_group).values(**data)
        self.execute(statement)

    @skip_on_dry_run()
    def insert_default_groups(self, user_id):
        for group_id in DEFAULT_GROUPS:
            self.insert_user_group(user_id, group_id)

    @skip_on_dry_run()
    def create_user(self, username, email, reg_date, keycloak_id):
        self.insert_user(username, email, reg_date)
        user = self.select_user_by_username(username)
        self.insert_default_profile(user.user_id)
        self.insert_default_groups(user.user_id)
        self.insert_oauth_account(user.user_id, keycloak_id)
        return user

    @skip_on_dry_run()
    def delete_user_group(self, user_id, group_id):
        statement = delete(self.phpbb_user_group).where(
            self.phpbb_user_group.c.user_id == user_id,
            self.phpbb_user_group.c.group_id == group_id,
        )
        self.execute(statement)

    @skip_on_dry_run()
    def insert_oauth_account(self, user_id, keycloak_id):
        data = {
            "user_id": user_id,
            "oauth_provider_id": keycloak_id,
            "provider": OAUTH_PROVIDER,
        }
        statement = insert(self.phpbb_oauth_accounts).values(**data)
        self.execute(statement)

    @skip_on_dry_run()
    def clear_user_permissions_cache(self, user_id):
        self.update_user(user_id, user_permissions="")

    @skip_on_dry_run()
    def delete_user(self, user_id):
        statement = delete(self.phpbb_user_group).where(
            self.phpbb_user_group.c.user_id == user_id
        )
        self.execute(statement)
        statement = delete(self.phpbb_users).where(
            self.phpbb_users.c.user_id == user_id
        )
        self.execute(statement)
