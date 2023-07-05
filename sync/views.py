from dal import autocomplete
from django.http import HttpResponse
from django.views import View

from people.models import Person

from .connections import forum_db, keycloak_api, keycloak_db
from .process import import_person
from .zulip_utils import get_zulip_streams_choices


class ImportPersonView(View):
    def get(self, request, keycloak_id, *args, **kwargs):
        if Person.objects.filter(keycloak_id=keycloak_id).exists():
            return HttpResponse("exists")

        person = import_person(keycloak_db, keycloak_api, forum_db, keycloak_id)
        if person:
            person.system_tags.add("webhook import")
            return HttpResponse("imported")

        return HttpResponse("failed")


class ZulipChannelsAutocomplete(autocomplete.Select2ListView):
    def get_list(self):
        return get_zulip_streams_choices()
