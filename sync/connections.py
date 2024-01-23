from .codimddb import CodiMDDB
from .forumdb import ForumDB
from .heliosapi import HeliosAPI
from .keycloakapi import KeycloakAPI
from .keycloakdb import KeycloakDB
from .mailtrainapi import MailtrainAPI
from .mailtraindb import MailtrainDB
from .nalodenidb import NalodeniDB
from .nextclouddb import NextcloudDB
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
roundcube_db = RoundcubeDB()
zulip_api = ZulipAPI()
zulip_db = ZulipDB()
