from factory import Faker, SubFactory
from factory.django import DjangoModelFactory

from ..models import (
    EmailChangeRequest,
    Person,
    PersonActionLog,
    PersonEvent,
    PersonTagsLog,
    ProblemTag,
    UsernameLock,
)


class PersonFactory(DjangoModelFactory):
    is_active = True
    official_first_name = Faker("first_name")
    official_last_name = Faker("last_name")
    display_first_name = Faker("first_name")
    display_last_name = Faker("last_name")
    degree_before_name = Faker("prefix_nonbinary")
    degree_after_name = Faker("suffix_nonbinary")
    birth_date = Faker("date_of_birth")
    registration_email = Faker("ascii_email")
    contact_email = Faker("ascii_email")
    username = Faker("user_name")
    keycloak_id = Faker("uuid4")
    is_display_name_approved = True

    class Meta:
        model = Person


class PersonEventFactory(DjangoModelFactory):
    person = SubFactory(PersonFactory)
    date = Faker("date_this_decade")
    is_auto = False

    class Meta:
        model = PersonEvent


class EmailChangeRequestFactory(DjangoModelFactory):
    person = SubFactory(PersonFactory)
    target = EmailChangeRequest.Target.CONTACT_EMAIL
    new_email = Faker("ascii_email")

    class Meta:
        model = EmailChangeRequest


class PersonTagsLogFactory(DjangoModelFactory):
    person = SubFactory(PersonFactory)

    class Meta:
        model = PersonTagsLog


class ProblemTagFactory(DjangoModelFactory):
    name = Faker("city")

    class Meta:
        model = ProblemTag


class PersonActionLogFactory(DjangoModelFactory):
    action = PersonActionLog.Action.CHANGE_USERNAME
    user = SubFactory("users.tests.factories.UserFactory")

    class Meta:
        model = PersonActionLog


class UsernameLockFactory(DjangoModelFactory):
    username = Faker("user_name")

    class Meta:
        model = UsernameLock
