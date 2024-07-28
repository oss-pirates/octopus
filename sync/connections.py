from django.conf import settings

from .codimddb import CodiMDDB
from .forumdb import ForumDB
from .heliosapi import HeliosAPI
from .keycloakapi import KeycloakAPI
from .keycloakdb import KeycloakDB
from .mailtrainapi import MailtrainAPI
from .mailtraindb import MailtrainDB
from .nalodenidb import NalodeniDB
from .nextclouddb import NextcloudDB
from .pelikanapi import PelikanAPI
from .pzapi import PZAPI
from .redmineapi import RedmineAPI
from .redminedb import RedmineDB
from .roundcubedb import RoundcubeDB
from .zulipapi import ZulipAPI
from .zulipdb import ZulipDB

codimd_db = CodiMDDB()
forum_db = ForumDB()
helios_api = HeliosAPI()
keycloak_api = KeycloakAPI()
keycloak_db = KeycloakDB()
mailtrain_api = MailtrainAPI()
mailtrain_db = MailtrainDB()
nextcloud_db = NextcloudDB()
nalodeni_db = NalodeniDB()
pelikan_api = PelikanAPI()
pz_api = PZAPI()
redmine_api = RedmineAPI()
redmine_db = RedmineDB()
roundcube_db = RoundcubeDB()
zulip_api = ZulipAPI(settings.ZULIP_API_EMAIL, settings.ZULIP_API_KEY)
zulip_api_messages = ZulipAPI(
    settings.ZULIP_API_EMAIL_MESSAGES, settings.ZULIP_API_KEY_MESSAGES
)
zulip_api_voting = ZulipAPI(
    settings.ZULIP_API_EMAIL_VOTING, settings.ZULIP_API_KEY_VOTING
)
zulip_db = ZulipDB()
