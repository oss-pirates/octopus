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
    person = None
    created_by = SubFactory(UserFactory)

    class Meta:
        model = VerificationApplication
        inline_args = ("person", "created_by")

    @classmethod
    def _create(cls, model_class, *args, **kwargs):
        if args[0] is None:
            team = TeamFactory(type=Team.Type.KS)
            person = PersonFactory(home_team=team)
            args = (person, args[1])
        return model_class.create(*args, **kwargs)


class SupporterApplicationFactory(DjangoModelFactory):
    person = None
    created_by = SubFactory(UserFactory)

    class Meta:
        model = SupporterApplication
        inline_args = ("person", "created_by")

    @classmethod
    def _create(cls, model_class, *args, **kwargs):
        if args[0] is None:
            team = TeamFactory(type=Team.Type.KS)
            person = PersonFactory(home_team=team)
            args = (person, args[1])
        return model_class.create(*args, **kwargs)


class MembershipApplicationFactory(DjangoModelFactory):
    person = None
    created_by = SubFactory(UserFactory)

    class Meta:
        model = MembershipApplication
        inline_args = ("person", "created_by")

    @classmethod
    def _create(cls, model_class, *args, **kwargs):
        if args[0] is None:
            team = TeamFactory(type=Team.Type.KS)
            person = PersonFactory(home_team=team)
            args = (person, args[1])
        return model_class.create(*args, **kwargs)
