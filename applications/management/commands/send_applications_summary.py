import logging
from datetime import date
from operator import attrgetter

from dateutil.relativedelta import relativedelta
from django.conf import settings
from django.core.management.base import BaseCommand
from django.db.models import Count, Q
from django.template.loader import render_to_string
from django.utils import timezone

from notifications.models import EmailTemplate, Notification
from onboarding.models import Registration
from organization.models import Team

from ...models import (
    MembershipApplication,
    SupporterApplication,
    VerificationApplication,
)

logger = logging.getLogger()


def map_count(since=None):
    if since is None:
        filter = Q(membershipapplication__status=MembershipApplication.Status.NEW)
    else:
        filter = Q(
            membershipapplication__status=MembershipApplication.Status.NEW,
            membershipapplication__created_at__gte=since,
        )
    return Count("membershipapplication", distinct=True, filter=filter)


def sap_count(since=None):
    if since is None:
        filter = Q(supporterapplication__status=SupporterApplication.Status.NEW)
    else:
        filter = Q(
            supporterapplication__status=SupporterApplication.Status.NEW,
            supporterapplication__created_at__gte=since,
        )
    return Count("supporterapplication", distinct=True, filter=filter)


def vap_count(since=None):
    if since is None:
        filter = Q(verificationapplication__status=VerificationApplication.Status.NEW)
    else:
        filter = Q(
            verificationapplication__status=VerificationApplication.Status.NEW,
            verificationapplication__created_at__gte=since,
        )
    return Count("verificationapplication", distinct=True, filter=filter)


def vap_ready_count():
    ready_ids = (
        VerificationApplication.objects.filter(
            status=VerificationApplication.Status.NEW
        )
        .annotate(
            new_membership_applications_count=Count(
                "person__membershipapplication",
                distinct=True,
                filter=Q(
                    person__membershipapplication__status=MembershipApplication.Status.NEW
                ),
            ),
            new_supporter_applications_count=Count(
                "person__supporterapplication",
                distinct=True,
                filter=Q(
                    person__supporterapplication__status=SupporterApplication.Status.NEW
                ),
            ),
        )
        .filter(new_membership_applications_count=0, new_supporter_applications_count=0)
        .values_list("id", flat=True)
    )
    filter = Q(verificationapplication__id__in=ready_ids)
    return Count("verificationapplication", distinct=True, filter=filter)


def filter_region_teams(region, teams):
    region_teams = [t for t in teams if t == region]
    region_teams += [t for t in teams if t.region == region]
    return sorted(region_teams, key=attrgetter("name"))


def render_table(team):
    return render_to_string("applications/team_summary_table.html", {"team": team})


def weekly_registrations_count(region):
    midnight = timezone.now().replace(hour=0, minute=0, second=0)
    week_ago = midnight - relativedelta(days=7)
    return Registration.objects.filter(
        created_at__gte=week_ago,
        is_finished=True,
        person__region=region,
        person__is_active=True,
    ).count()


def weekly_registrations_without_applications_count(region):
    midnight = timezone.now().replace(hour=0, minute=0, second=0)
    week_ago = midnight - relativedelta(days=7)
    return (
        Registration.objects.filter(
            created_at__gte=week_ago,
            is_finished=True,
            person__region=region,
            person__is_active=True,
        )
        .annotate(
            membership_applications_count=Count(
                "person__membershipapplication", distinct=True
            ),
            supporter_applications_count=Count(
                "person__supporterapplication", distinct=True
            ),
            verification_applications_count=Count(
                "person__verificationapplication", distinct=True
            ),
        )
        .filter(
            membership_applications_count=0,
            supporter_applications_count=0,
            verification_applications_count=0,
        )
        .count()
    )


def create_summary_email_to_koks(mark, target_team, teams):
    template = EmailTemplate.objects.get(
        type=EmailTemplate.Type.APPLICATIONS_SUMMARY_TO_KOKS
    )
    tables = [(t.name, render_table(t)) for t in teams]
    context = {
        "tables": tables,
        "registrations": weekly_registrations_count(target_team),
        "registrations_without_applications": weekly_registrations_without_applications_count(
            target_team
        ),
    }
    body = template.render(context)

    koks_team = Team.objects.get(type=Team.Type.KOKS, region=target_team)
    recipients = list(koks_team.members_emails())

    return Notification.objects.create(
        type=Notification.Type.EMAIL,
        subject=template.subject,
        body=body,
        hidden_recipient=",".join(recipients),
        mark=mark,
        team=koks_team,
    )


def create_summary_email_to_pos(mark, target_team, teams):
    template = EmailTemplate.objects.get(
        type=EmailTemplate.Type.APPLICATIONS_SUMMARY_TO_POS
    )
    tables = [(t.name, render_table(t)) for t in teams]
    context = {"tables": tables}
    body = template.render(context)

    if target_team.type == Team.Type.KS:
        pos_team = Team.objects.get(type=Team.Type.PKS, region=target_team)
    else:
        pos_team = Team.objects.get(type=Team.Type.PMS, district=target_team)
    recipients = list(pos_team.members_emails())

    return Notification.objects.create(
        type=Notification.Type.EMAIL,
        subject=template.subject,
        body=body,
        hidden_recipient=",".join(recipients),
        mark=mark,
        team=pos_team,
    )


class Command(BaseCommand):
    help = "Odešle emaily s přehledy žádostí"

    def handle(self, *args, **options):
        self.stdout.write("Odeslání přehledů nových žádostí...")
        emails = []

        today = date.today()
        year, week, weekday = today.isocalendar()

        midnight = timezone.now().replace(hour=0, minute=0, second=0)
        week_ago = midnight - relativedelta(days=7)
        month_ago = midnight - relativedelta(months=1)
        half_year_ago = midnight - relativedelta(months=6)
        year_ago = midnight - relativedelta(years=1)

        teams = (
            Team.objects.annotate(
                map_week=map_count(week_ago),
                map_month=map_count(month_ago),
                map_half=map_count(half_year_ago),
                map_year=map_count(year_ago),
                map_total=map_count(),
                sap_week=sap_count(week_ago),
                sap_month=sap_count(month_ago),
                sap_half=sap_count(half_year_ago),
                sap_year=sap_count(year_ago),
                sap_total=sap_count(),
                vap_week=vap_count(week_ago),
                vap_month=vap_count(month_ago),
                vap_half=vap_count(half_year_ago),
                vap_year=vap_count(year_ago),
                vap_total=vap_count(),
                vap_ready=vap_ready_count(),
            )
            .exclude(map_total=0, sap_total=0, vap_total=0)
            .select_related("region")
        )

        # print("   členství    |      RegP      |    ověření     | tým")
        # for t in teams:
        #     print(
        #         f"{t.map_week:2d} {t.map_month:2d} {t.map_half:2d} {t.map_year:2d} {t.map_total:2d} | "
        #         f"{t.sap_week:2d} {t.sap_month:2d} {t.sap_half:2d} {t.sap_year:2d} {t.sap_total:2d} | "
        #         f"{t.vap_week:2d} {t.vap_month:2d} {t.vap_half:2d} {t.vap_year:2d} {t.vap_total:2d} | {t.name}"
        #     )

        regions = {t for t in teams if t.type == Team.Type.KS}
        regions |= {t.region for t in teams if t.type == Team.Type.MS}

        # pro KoKS
        if weekday in settings.APPLICATIONS_EMAIL_KOKS_WEEKDAYS:
            for region in regions:
                mark = f"applications-summary_koks_team-{region.id}_y-{year}_w-{week}_d-{weekday}"
                if not Notification.objects.filter(mark=mark).exists():
                    region_teams = filter_region_teams(region, teams)
                    emails.append(
                        create_summary_email_to_koks(mark, region, region_teams)
                    )

        # pro POS
        if weekday in settings.APPLICATIONS_EMAIL_POS_WEEKDAYS:
            for team in teams:
                mark = f"applications-summary_pos_team-{team.id}_y-{year}_w-{week}_d-{weekday}"
                if not Notification.objects.filter(mark=mark).exists():
                    if team.type == Team.Type.KS:
                        selected_teams = filter_region_teams(team, teams)
                    else:
                        selected_teams = [team]
                    emails.append(
                        create_summary_email_to_pos(mark, team, selected_teams)
                    )

        for email in emails:
            try:
                self.stdout.write(f" + {email.mark} | {email}")
                email.send()
            except Exception:
                logger.error("Applications summary email send failed.", exc_info=True)
