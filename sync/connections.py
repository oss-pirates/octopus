from .codimddb import CodiMDDB
from .forumdb import ForumDB
from .keycloakapi import KeycloakAPI
from .keycloakdb import KeycloakDB
from .mailtrainapi import MailtrainAPI
from .mailtraindb import MailtrainDB
from .nalodenidb import NalodeniDB
from .nextclouddb import NextcloudDB

codimd_db = CodiMDDB()
forum_db = ForumDB()
keycloak_api = KeycloakAPI()
keycloak_db = KeycloakDB()
mailtrain_api = MailtrainAPI()
mailtrain_db = MailtrainDB()
nextcloud_db = NextcloudDB()
nalodeni_db = NalodeniDB()
