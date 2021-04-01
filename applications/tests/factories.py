from factory import SubFactory
from factory.django import DjangoModelFactory

from organization.models import Team
from organization.tests.factories import TeamFactory
from people.tests.factories import PersonFactory
from users.tests.factories import UserFactory

from ..models import (
    MembershipApplication,
    SupporterApplication,
    VerificationApplication,
)


class VerificationApplicationFactory(DjangoModelFactory):
    person = SubFactory(PersonFactory)
    created_by = SubFactory(UserFactory)

    class Meta:
        model = VerificationApplication
        inline_args = ("person", "created_by")

    @classmethod
    def _create(cls, model_class, *args, **kwargs):
        return model_class.create(*args, **kwargs)


class SupporterApplicationFactory(DjangoModelFactory):
    person = SubFactory(PersonFactory)
    created_by = SubFactory(UserFactory)
    team = None

    class Meta:
        model = SupporterApplication
        inline_args = ("person", "team", "created_by")

    @classmethod
    def _create(cls, model_class, *args, **kwargs):
        # je to nějaký zabugovaný a nejde vytvořit KS jako SubFactory, tak ho
        # tady přidávám ručně
        if args[1] is None:
            team = TeamFactory(type=Team.KS)
            args = (args[0], team, args[2])
        return model_class.create(*args, **kwargs)


class MembershipApplicationFactory(DjangoModelFactory):
    person = SubFactory(PersonFactory)
    created_by = SubFactory(UserFactory)
    team = None

    class Meta:
        model = MembershipApplication
        inline_args = ("person", "team", "created_by")

    @classmethod
    def _create(cls, model_class, *args, **kwargs):
        # je to nějaký zabugovaný a nejde vytvořit KS jako SubFactory, tak ho
        # tady přidávám ručně
        if args[1] is None:
            team = TeamFactory(type=Team.KS)
            args = (args[0], team, args[2])
        return model_class.create(*args, **kwargs)
