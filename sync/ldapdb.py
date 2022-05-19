import logging

import ldap
import ldap.asyncsearch
from django.conf import settings
from ldap.filter import filter_format
from ldap.modlist import addModlist, modifyModlist

from .utils import skip_on_dry_run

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


def values_to_bytes(data):
    for key, val in data.items():
        data[key] = [i.encode("utf-8") for i in val]
    return data


def make_user_dn(username):
    return "uid=%s,%s" % (username, USERS_DN)


def make_group_dn(cn):
    return "cn=%s,%s" % (cn, GROUPS_DN)


def parse_username_from_user_dn(dn):
    dn = dn.decode("utf-8")
    uid_part = dn.split(",")[0]
    return uid_part.split("=")[1]


class LdapDB:
    def __init__(self):
        self.conn = get_ldap_conn()
        self.dry_run = not settings.ALLOW_CHANGES_IN_REMOTE_SYSTEMS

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
    def get_username(result_item):
        return get_attribute("uid", None, result_item)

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

    @staticmethod
    def get_member_usernames(group):
        _, obj = group
        if not "member" in obj:
            return set()
        members = obj["member"]
        return {parse_username_from_user_dn(user) for user in members}

    def find_groups_with_forum_id(self):
        filter = "(forumId=*)"
        return self.paginated_find(GROUPS_DN, filter)

    def find_groups(self):
        return self.paginated_find(GROUPS_DN, None)

    def find_users_with_forum_id(self):
        filter = "(forumId=*)"
        return self.paginated_find(USERS_DN, filter)

    def find_user_by_username(self, username):
        filter = filter_format("(uid=%s)", [username.lower()])
        return self.find_user(filter)

    def find_users_without_keycloak_uuid(self):
        filter = "(&(!(keycloakUUID=*))(objectClass=pirate))"
        return self.paginated_find(USERS_DN, filter)

    @skip_on_dry_run
    def modify_user_keycloak_uuid(self, user, keycloak_uuid):
        dn, info = user
        if "keycloakUUID" in info:
            old_data = {"keycloakUUID": info["keycloakUUID"]}
        else:
            old_data = {}
        new_data = values_to_bytes({"keycloakUUID": [keycloak_uuid]})
        self.conn.modify_s(dn, modifyModlist(old_data, new_data))

    @skip_on_dry_run
    def modify_user_forum_id(self, user, forum_id):
        dn, info = user
        if "forumId" in info:
            old_data = {"forumId": info["forumId"]}
        else:
            old_data = {}
        new_data = values_to_bytes({"forumId": [str(forum_id)]})
        self.conn.modify_s(dn, modifyModlist(old_data, new_data))

    @skip_on_dry_run
    def add_group(self, cn, description, forum_id):
        dn = make_group_dn(cn)
        data = values_to_bytes(
            {
                "objectClass": ["groupOfPirates"],
                "cn": [cn],
                "description": [description],
                "forumId": [str(forum_id)] if forum_id else [],
                "member": [],
            }
        )
        self.conn.add_s(dn, addModlist(data))

    @skip_on_dry_run
    def modify_group_description(self, group, description):
        dn, info = group
        old_data = {"description": info["description"]}
        new_data = values_to_bytes({"description": [description]})
        self.conn.modify_s(dn, modifyModlist(old_data, new_data))

    @skip_on_dry_run
    def modify_group_members(self, group, usernames):
        user_dns = [make_user_dn(u) for u in usernames]
        dn, info = group
        if "member" in info:
            old_data = {"member": info["member"]}
        else:
            old_data = {}
        new_data = values_to_bytes({"member": user_dns})
        self.conn.modify_s(dn, modifyModlist(old_data, new_data))
