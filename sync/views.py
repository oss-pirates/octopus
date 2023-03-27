from django.http import HttpResponse
from django.views import View

from people.models import Person

from .connections import forum_db, keycloak_api, keycloak_db
from .process import import_person


class ImportPersonView(View):
    def get(self, request, keycloak_id, *args, **kwargs):
        if Person.objects.filter(keycloak_id=keycloak_id).exists():
            return HttpResponse("exists")

        person = import_person(keycloak_db, keycloak_api, forum_db, keycloak_id)
        if person:
            person.system_tags.add("webhook import")
            return HttpResponse("imported")

        return HttpResponse("failed")
