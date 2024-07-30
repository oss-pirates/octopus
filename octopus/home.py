from dateutil.relativedelta import relativedelta
from django.db.models import DateField, Q
from django.db.models.functions import Cast
from django.utils.timezone import now

from applications.models import (
    MembershipApplication,
    SupporterApplication,
    VerificationApplication,
)
from payments.models import Payment
from people.models import Person, PersonConsentLog

NEW_APPLICATIONS_DAYS = 31
NEW_REGISTRATIONS_DAYS = 31
RECENT_CONSENTS_CHANGES_DAYS = 31


def payments_to_process():
    return Payment.objects.filter(
        status__in=[
            Payment.Status.NEW,
            Payment.Status.REPEATED,
            Payment.Status.INSUFFICIENT,
        ]
    ).select_related("person")


def display_names_for_approval():
    return Person.objects.filter(is_display_name_approved=False).exclude(
        display_first_name=None, display_last_name=None
    )


def applications_overview(user):
    since = now() - relativedelta(days=NEW_APPLICATIONS_DAYS)
    gconfig = user.get_active_group_config()

    verification_applications = VerificationApplication.objects.filter(
        status=VerificationApplication.Status.NEW, created_at__gte=since
    ).select_related("person", "team")

    if gconfig.limit_deactivation_by_region(VerificationApplication):
        regions = user.get_active_regions()
        verification_applications = verification_applications.filter(
            Q(team__in=regions) | Q(team__region__in=regions)
        )

    if gconfig.limit_deactivation_by_region_only(VerificationApplication):
        verification_applications = verification_applications.filter(
            team__in=user.get_active_regions()
        )

    if gconfig.limit_deactivation_by_district(VerificationApplication):
        verification_applications = verification_applications.filter(
            team__in=user.get_active_districts()
        )

    membership_applications = MembershipApplication.objects.filter(
        status=MembershipApplication.Status.NEW, created_at__gte=since
    ).select_related("person", "team")

    if gconfig.limit_deactivation_by_region(MembershipApplication):
        regions = user.get_active_regions()
        membership_applications = membership_applications.filter(
            Q(team__in=regions) | Q(team__region__in=regions)
        )

    if gconfig.limit_deactivation_by_region_only(MembershipApplication):
        membership_applications = membership_applications.filter(
            team__in=user.get_active_regions()
        )

    if gconfig.limit_deactivation_by_district(MembershipApplication):
        membership_applications = membership_applications.filter(
            team__in=user.get_active_districts()
        )

    supporter_applications = SupporterApplication.objects.filter(
        status=SupporterApplication.Status.NEW, created_at__gte=since
    ).select_related("person", "team")

    if gconfig.limit_deactivation_by_region(SupporterApplication):
        regions = user.get_active_regions()
        supporter_applications = supporter_applications.filter(
            Q(team__in=regions) | Q(team__region__in=regions)
        )

    if gconfig.limit_deactivation_by_region_only(SupporterApplication):
        supporter_applications = supporter_applications.filter(
            team__in=user.get_active_regions()
        )

    if gconfig.limit_deactivation_by_district(SupporterApplication):
        supporter_applications = supporter_applications.filter(
            team__in=user.get_active_districts()
        )

    applications = []
    for application in verification_applications:
        applications.append(("ověř.", application))
    for application in membership_applications:
        applications.append(("člen", application))
    for application in supporter_applications:
        applications.append(("RegP", application))

    applications.sort(key=lambda a: (a[1].created_at, a[0]), reverse=True)

    return applications


def new_registrations(regions):
    since = now() - relativedelta(days=NEW_REGISTRATIONS_DAYS)
    return (
        Person.objects.filter(
            registration__created_at__gte=since,
            registration__is_finished=True,
            region__in=regions,
        )
        .active()
        .annotate(registration_date=Cast("registration__created_at", DateField()))
        .select_related("home_team")
        .order_by("-registration__created_at")
    )


def recent_consents_changes(regions):
    since = now() - relativedelta(days=RECENT_CONSENTS_CHANGES_DAYS)
    return PersonConsentLog.objects.filter(
        consent=PersonConsentLog.Consent.CONTACT_BY_KOKS,
        action=PersonConsentLog.Action.GIVE,
        created_at__gte=since,
        person__region__in=regions,
    ).select_related("person", "person__home_team")
