from ..models import PersonEvent


def create_supporter(person, person_event_factory, date_gen):
    for event in [
        PersonEvent.REGISTRATION,
        PersonEvent.SUPPORTER_APPLIED,
        PersonEvent.VERIFICATION_APPLIED,
        PersonEvent.VERIFICATION_DONE,
        PersonEvent.SUPPORTER_ACCEPTED,
    ]:
        person_event_factory(person=person, date=next(date_gen), event=event)


def create_member(person, person_event_factory, date_gen):
    for event in [
        PersonEvent.REGISTRATION,
        PersonEvent.MEMBERSHIP_APPLIED,
        PersonEvent.VERIFICATION_APPLIED,
        PersonEvent.VERIFICATION_DONE,
        PersonEvent.MEMBERSHIP_ACCEPTED,
        PersonEvent.MEMBERSHIP_APPLICATION,
        PersonEvent.PAYMENT_PAIRED,
    ]:
        person_event_factory(person=person, date=next(date_gen), event=event)


def create_member_former_supporter(person, person_event_factory, date_gen):
    for event in [
        PersonEvent.REGISTRATION,
        PersonEvent.SUPPORTER_APPLIED,
        PersonEvent.VERIFICATION_APPLIED,
        PersonEvent.VERIFICATION_DONE,
        PersonEvent.SUPPORTER_ACCEPTED,
        PersonEvent.MEMBERSHIP_APPLIED,
        PersonEvent.MEMBERSHIP_ACCEPTED,
        PersonEvent.MEMBERSHIP_APPLICATION,
        PersonEvent.PAYMENT_PAIRED,
    ]:
        person_event_factory(person=person, date=next(date_gen), event=event)


def create_suspended_member_by_payment(person, person_event_factory, date_gen):
    for event in [
        PersonEvent.REGISTRATION,
        PersonEvent.MEMBERSHIP_APPLIED,
        PersonEvent.VERIFICATION_APPLIED,
        PersonEvent.VERIFICATION_DONE,
        PersonEvent.MEMBERSHIP_ACCEPTED,
        PersonEvent.MEMBERSHIP_APPLICATION,
        PersonEvent.PAYMENT_PAIRED,
        PersonEvent.PAYMENT_NOTIFICATION,
        PersonEvent.PAYMENT_REMINDER,
        PersonEvent.SUSPENSION_PAYMENT,
    ]:
        person_event_factory(person=person, date=next(date_gen), event=event)
