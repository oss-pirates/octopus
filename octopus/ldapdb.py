import logging
from functools import partial

import ldap
import ldap.asyncsearch
from django.conf import settings

logger = logging.getLogger(__name__)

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


get_forum_id = partial(get_attribute, "forumId", int)
get_description = partial(get_attribute, "description", None)
get_cn = partial(get_attribute, "cn", None)


def paginated_find(conn, dn, filter):
    s = ldap.asyncsearch.List(conn)
    s.startSearch(dn, ldap.SCOPE_SUBTREE, filter)

    try:
        partial = s.processResults()
    except ldap.SIZELIMIT_EXCEEDED:
        logger.warning("Warning: Server-side size limit exceeded.")
    else:
        if partial:
            logger.warning("Warning: Only partial results received.")

    return [item for _, item in s.allResults]


def find_groups_with_forum_id(conn):
    filter = "(forumId=*)"
    return paginated_find(conn, GROUPS_DN, filter)
