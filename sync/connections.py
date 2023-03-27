from .forumdb import ForumDB
from .keycloakapi import KeycloakAPI
from .keycloakdb import KeycloakDB
from .mailtrainapi import MailtrainAPI
from .mailtraindb import MailtrainDB
from .nextclouddb import NextcloudDB

forum_db = ForumDB()
keycloak_api = KeycloakAPI()
keycloak_db = KeycloakDB()
mailtrain_api = MailtrainAPI()
mailtrain_db = MailtrainDB()
nextcloud_db = NextcloudDB()
