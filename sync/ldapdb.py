import logging

import ldap
import ldap.asyncsearch
from django.conf import settings
from ldap.filter import filter_format

logger = logging.getLogger()

USERS_DN = "ou=users,dc=pirati,dc=cz"
GROUPS_DN = "ou=groups,dc=pirati,dc=cz"


def get_ldap_conn():
    ldap.set_option(ldap.OPT_X_TLS_REQUIRE_CERT, ldap.OPT_X_TLS_NEVER)
    conn = ldap.initialize(settings.LDAP_URL)
    conn.protocol_version = ldap.VERSION3
    conn.start_tls_s()
    conn.simple_bind_s(settings.LDAP_LOGIN, settings.LDAP_PASSWORD)
    return conn


def get_attribute(name, fun, result_item):
    _, obj = result_item
    if name not in obj:
        return None
    value = obj[name][0]
    if fun is None:
        return value.decode("utf-8")
    return fun(value)


class LdapDB:
    def __init__(self):
        self.conn = get_ldap_conn()

    def paginated_find(self, dn, filter):
        s = ldap.asyncsearch.List(self.conn)
        s.startSearch(dn, ldap.SCOPE_SUBTREE, filter)

        try:
            partial = s.processResults()
        except ldap.SIZELIMIT_EXCEEDED:
            logger.warning("Warning: Server-side size limit exceeded.")
        else:
            if partial:
                logger.warning("Warning: Only partial results received.")

        return [item for _, item in s.allResults]

    def find_user(self, filter):
        result = self.conn.search_ext_s(USERS_DN, ldap.SCOPE_ONELEVEL, filter)
        if not result:
            return None
        if len(result) > 1:
            logger.error("Found multiple users for filter: %s", filter)
        return result[0]

    @staticmethod
    def get_forum_id(result_item):
        return get_attribute("forumId", int, result_item)

    @staticmethod
    def get_description(result_item):
        return get_attribute("description", None, result_item)

    @staticmethod
    def get_cn(result_item):
        return get_attribute("cn", None, result_item)

    @staticmethod
    def get_password(user):
        _, obj = user
        if "userPassword" not in obj:
            return None
        password = obj["userPassword"][0].decode("utf-8")
        if password.startswith("{BCRYPT}"):
            password = password[8:].rstrip("\x00")
            if password != "_change_this_password_":
                return password
        return None

    def find_groups_with_forum_id(self):
        filter = "(forumId=*)"
        return self.paginated_find(GROUPS_DN, filter)

    def find_users_with_forum_id(self):
        filter = "(forumId=*)"
        return self.paginated_find(USERS_DN, filter)

    def find_user_by_username(self, username):
        filter = filter_format("(uid=%s)", [username.lower()])
        return self.find_user(filter)
