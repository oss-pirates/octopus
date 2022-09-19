from django.http import HttpResponse
from django.views import View

from people.models import Person

from .forumdb import ForumDB
from .keycloakapi import KeycloakAPI
from .keycloakdb import KeycloakDB
from .ldapdb import LdapDB
from .process import import_person


class ImportPersonView(View):
    def get(self, request, keycloak_id, *args, **kwargs):
        if Person.objects.filter(keycloak_id=keycloak_id).exists():
            return HttpResponse("exists")

        keydb = KeycloakDB()
        keyapi = KeycloakAPI()
        forum = ForumDB()
        ldapdb = LdapDB()

        person = import_person(keydb, keyapi, forum, ldapdb, keycloak_id)
        if person:
            person.system_tags.add("webhook import")
            return HttpResponse("imported")

        return HttpResponse("failed")
