from ..models import PersonEvent


def create_supporter(person, person_event_factory, date_gen):
    for event in [
        PersonEvent.Event.REGISTRATION,
        PersonEvent.Event.SUPPORTER_APPLIED,
        PersonEvent.Event.VERIFICATION_APPLIED,
        PersonEvent.Event.VERIFICATION_DONE,
        PersonEvent.Event.SUPPORTER_ACCEPTED,
    ]:
        person_event_factory(person=person, date=next(date_gen), event=event)


def create_member(person, person_event_factory, date_gen):
    for event in [
        PersonEvent.Event.REGISTRATION,
        PersonEvent.Event.MEMBERSHIP_APPLIED,
        PersonEvent.Event.VERIFICATION_APPLIED,
        PersonEvent.Event.VERIFICATION_DONE,
        PersonEvent.Event.MEMBERSHIP_ACCEPTED,
        PersonEvent.Event.MEMBERSHIP_APPLICATION,
        PersonEvent.Event.PAYMENT_PAIRED,
    ]:
        person_event_factory(person=person, date=next(date_gen), event=event)


def create_member_former_supporter(person, person_event_factory, date_gen):
    for event in [
        PersonEvent.Event.REGISTRATION,
        PersonEvent.Event.SUPPORTER_APPLIED,
        PersonEvent.Event.VERIFICATION_APPLIED,
        PersonEvent.Event.VERIFICATION_DONE,
        PersonEvent.Event.SUPPORTER_ACCEPTED,
        PersonEvent.Event.MEMBERSHIP_APPLIED,
        PersonEvent.Event.MEMBERSHIP_ACCEPTED,
        PersonEvent.Event.MEMBERSHIP_APPLICATION,
        PersonEvent.Event.PAYMENT_PAIRED,
    ]:
        person_event_factory(person=person, date=next(date_gen), event=event)


def create_suspended_member_by_payment(person, person_event_factory, date_gen):
    for event in [
        PersonEvent.Event.REGISTRATION,
        PersonEvent.Event.MEMBERSHIP_APPLIED,
        PersonEvent.Event.VERIFICATION_APPLIED,
        PersonEvent.Event.VERIFICATION_DONE,
        PersonEvent.Event.MEMBERSHIP_ACCEPTED,
        PersonEvent.Event.MEMBERSHIP_APPLICATION,
        PersonEvent.Event.PAYMENT_PAIRED,
        PersonEvent.Event.PAYMENT_NOTIFICATION,
        PersonEvent.Event.PAYMENT_REMINDER,
        PersonEvent.Event.SUSPENSION_PAYMENT,
    ]:
        person_event_factory(person=person, date=next(date_gen), event=event)
