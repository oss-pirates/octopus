from dateutil.relativedelta import relativedelta

from .models import Team, TeamMembership


def begin_supporter_memberships(person, started_at, types=None):
    if types is None:
        if person.district:
            types = [Team.Type.REGP, Team.Type.KS_REGP, Team.Type.MS_REGP]
        elif person.region:
            types = [Team.Type.REGP, Team.Type.KS_REGP]
        else:
            types = [Team.Type.REGP]

    if Team.Type.REGP in types:
        regp = Team.objects.get(type=Team.Type.REGP)
        TeamMembership.objects.create(
            person=person,
            team=regp,
            role=TeamMembership.Role.MEMBER,
            started_at=started_at,
        )

    if Team.Type.KS_REGP in types:
        ks_regp = person.region.children.get(type=Team.Type.KS_REGP)
        TeamMembership.objects.create(
            person=person,
            team=ks_regp,
            role=TeamMembership.Role.MEMBER,
            started_at=started_at,
        )

    if Team.Type.MS_REGP in types:
        ms_regp = person.district.children.get(type=Team.Type.MS_REGP)
        TeamMembership.objects.create(
            person=person,
            team=ms_regp,
            role=TeamMembership.Role.MEMBER,
            started_at=started_at,
        )


def end_supporter_memberships(person, ended_at, types=None):
    if types is None:
        types = [Team.Type.REGP, Team.Type.KS_REGP, Team.Type.MS_REGP]

    for tm in TeamMembership.objects.filter(
        person=person,
        team__type__in=types,
        ended_at=None,
        role=TeamMembership.Role.MEMBER,
    ):
        tm.ended_at = ended_at
        tm.save()


def suspend_supporter_memberships(person):
    for tm in TeamMembership.objects.filter(
        person=person,
        team__type__in=[Team.Type.REGP, Team.Type.KS_REGP, Team.Type.MS_REGP],
        ended_at=None,
        is_suspended=False,
        role=TeamMembership.Role.MEMBER,
    ):
        tm.is_suspended = True
        tm.save()


def resume_supporter_memberships(person):
    for tm in TeamMembership.objects.filter(
        person=person,
        team__type__in=[Team.Type.REGP, Team.Type.KS_REGP, Team.Type.MS_REGP],
        ended_at=None,
        is_suspended=True,
        role=TeamMembership.Role.MEMBER,
    ):
        tm.is_suspended = False
        tm.save()


def begin_member_memberships(person, started_at, types=None):
    if types is None:
        if person.district:
            types = [Team.Type.CF, Team.Type.KF, Team.Type.MF]
        elif person.region:
            types = [Team.Type.CF, Team.Type.KF]
        else:
            types = [Team.Type.CF]

    if Team.Type.CF in types:
        cf = Team.objects.get(type=Team.Type.CF)
        TeamMembership.objects.create(
            person=person,
            team=cf,
            role=TeamMembership.Role.MEMBER,
            started_at=started_at,
        )

    if Team.Type.KF in types:
        kf = person.region.children.get(type=Team.Type.KF)
        TeamMembership.objects.create(
            person=person,
            team=kf,
            role=TeamMembership.Role.MEMBER,
            started_at=started_at,
        )

    if Team.Type.MF in types:
        mf = person.district.children.get(type=Team.Type.MF)
        TeamMembership.objects.create(
            person=person,
            team=mf,
            role=TeamMembership.Role.MEMBER,
            started_at=started_at,
        )


def end_member_memberships(person, ended_at, types=None):
    if types is None:
        types = [Team.Type.CF, Team.Type.KF, Team.Type.MF]

    for tm in TeamMembership.objects.filter(
        person=person,
        team__type__in=types,
        ended_at=None,
        role=TeamMembership.Role.MEMBER,
    ):
        tm.ended_at = ended_at
        tm.save()


def suspend_member_memberships(person):
    for tm in TeamMembership.objects.filter(
        person=person,
        team__type__in=[Team.Type.CF, Team.Type.KF, Team.Type.MF],
        ended_at=None,
        is_suspended=False,
        role=TeamMembership.Role.MEMBER,
    ):
        tm.is_suspended = True
        tm.save()


def resume_member_memberships(person):
    for tm in TeamMembership.objects.filter(
        person=person,
        team__type__in=[Team.Type.CF, Team.Type.KF, Team.Type.MF],
        ended_at=None,
        is_suspended=True,
        role=TeamMembership.Role.MEMBER,
    ):
        tm.is_suspended = False
        tm.save()


def end_all_memberships(person, ended_at):
    for tm in TeamMembership.objects.filter(person=person, ended_at=None):
        tm.ended_at = ended_at
        tm.save()


def begin_guest_membership(person, started_at):
    if person.guest_team.type == Team.Type.KS:
        team = person.guest_team.children.get(type=Team.Type.KF)
    else:
        team = person.guest_team.children.get(type=Team.Type.MF)

    TeamMembership.objects.create(
        person=person,
        team=team,
        role=TeamMembership.Role.GUEST_MEMBER,
        started_at=started_at,
    )


def end_guest_memberships(person, ended_at):
    for tm in TeamMembership.objects.filter(
        person=person, role=TeamMembership.Role.GUEST_MEMBER, ended_at=None
    ):
        tm.ended_at = ended_at
        tm.save()


def suspend_guest_memberships(person):
    for tm in TeamMembership.objects.filter(
        person=person,
        team__type__in=[Team.Type.KF, Team.Type.MF],
        ended_at=None,
        is_suspended=False,
        role=TeamMembership.Role.GUEST_MEMBER,
    ):
        tm.is_suspended = True
        tm.save()


def resume_guest_memberships(person):
    for tm in TeamMembership.objects.filter(
        person=person,
        team__type__in=[Team.Type.KF, Team.Type.MF],
        ended_at=None,
        is_suspended=True,
        role=TeamMembership.Role.GUEST_MEMBER,
    ):
        tm.is_suspended = False
        tm.save()


def process_team_membership(event):
    """
    Vyhodnotí a provede změny zařazení osoby do týmů na základě PersonEvent.
    """
    if event.event == event.Event.SUPPORTER_BEGIN:
        begin_supporter_memberships(event.person, event.date)

    elif event.event in [
        event.Event.SUPPORTER_END,
        event.Event.SUPPORTER_END_UNVERIFIED,
    ]:
        end_supporter_memberships(event.person, event.date - relativedelta(days=1))

    elif event.event == event.Event.SUPPORTER_SUSPENSION_BEGIN:
        suspend_supporter_memberships(event.person)

    elif event.event == event.Event.SUPPORTER_SUSPENSION_END:
        resume_supporter_memberships(event.person)

    elif event.event == event.Event.MEMBERSHIP_BEGIN:
        end_supporter_memberships(event.person, event.date - relativedelta(days=1))
        begin_member_memberships(event.person, event.date)

    elif event.event in [event.Event.MEMBERSHIP_END, event.Event.MEMBERSHIP_EXPULSED]:
        end_member_memberships(event.person, event.date - relativedelta(days=1))
        end_guest_memberships(event.person, event.date - relativedelta(days=1))

    elif event.event in [event.Event.SUSPENSION_BEGIN, event.Event.SUSPENSION_PAYMENT]:
        suspend_member_memberships(event.person)
        suspend_guest_memberships(event.person)

    elif event.event in [
        event.Event.SUSPENSION_END,
        event.Event.SUSPENSION_PAYMENT_END,
    ]:
        if event.person.status == event.person.Status.MEMBER:
            resume_member_memberships(event.person)
            resume_guest_memberships(event.person)

    elif event.event == event.Event.GUEST_MEMBERSHIP_BEGIN:
        begin_guest_membership(event.person, event.date)

    elif event.event == event.Event.GUEST_MEMBERSHIP_END:
        end_guest_memberships(event.person, event.date - relativedelta(days=1))

    elif event.event == event.Event.DEATH:
        end_all_memberships(event.person, event.date - relativedelta(days=1))


def transfer_membership(person, new_team, transfer_date):
    """
    Přesune osobu do jiného sdužení a změní zařazení v příslušných týmech, pokud
    se jedná o člena nebo RegP.
    """
    old_team = person.home_team
    person.home_team = new_team
    person.save()

    end_date = transfer_date - relativedelta(days=1)

    if person.status in [person.Status.SUPPORTER, person.Status.SUSPENDED_SUPPORTER]:
        if not old_team:
            end_types = None
            if new_team.type == Team.Type.MS:
                begin_types = [Team.Type.KS_REGP, Team.Type.MS_REGP]
            elif new_team.type == Team.Type.KS:
                begin_types = [Team.Type.KS_REGP]
        elif old_team.type == Team.Type.MS and new_team.type == Team.Type.MS:
            if old_team.parent == new_team.parent:
                end_types = [Team.Type.MS_REGP]
                begin_types = [Team.Type.MS_REGP]
            else:
                end_types = [Team.Type.MS_REGP, Team.Type.KS_REGP]
                begin_types = [Team.Type.MS_REGP, Team.Type.KS_REGP]
        elif old_team.type == Team.Type.MS and new_team.type == Team.Type.KS:
            if old_team.parent == new_team:
                end_types = [Team.Type.MS_REGP]
                begin_types = None
            else:
                end_types = [Team.Type.MS_REGP, Team.Type.KS_REGP]
                begin_types = [Team.Type.KS_REGP]
        elif old_team.type == Team.Type.KS and new_team.type == Team.Type.MS:
            if old_team == new_team.parent:
                end_types = None
                begin_types = [Team.Type.MS_REGP]
            else:
                end_types = [Team.Type.KS_REGP]
                begin_types = [Team.Type.KS_REGP, Team.Type.MS_REGP]
        else:
            end_types = [Team.Type.KS_REGP]
            begin_types = [Team.Type.KS_REGP]

        if end_types:
            end_supporter_memberships(person, end_date, end_types)
        if begin_types:
            begin_supporter_memberships(person, transfer_date, begin_types)

        if person.status == person.Status.SUSPENDED_SUPPORTER:
            suspend_supporter_memberships(person)

    if person.status in [person.Status.MEMBER, person.Status.SUSPENDED_MEMBER]:
        if not old_team:
            end_types = None
            if new_team.type == Team.Type.MS:
                begin_types = [Team.Type.KF, Team.Type.MF]
            elif new_team.type == Team.Type.KS:
                begin_types = [Team.Type.KF]
        elif old_team.type == Team.Type.MS and new_team.type == Team.Type.MS:
            if old_team.parent == new_team.parent:
                end_types = [Team.Type.MF]
                begin_types = [Team.Type.MF]
            else:
                end_types = [Team.Type.MF, Team.Type.KF]
                begin_types = [Team.Type.MF, Team.Type.KF]
        elif old_team.type == Team.Type.MS and new_team.type == Team.Type.KS:
            if old_team.parent == new_team:
                end_types = [Team.Type.MF]
                begin_types = None
            else:
                end_types = [Team.Type.MF, Team.Type.KF]
                begin_types = [Team.Type.KF]
        elif old_team.type == Team.Type.KS and new_team.type == Team.Type.MS:
            if old_team == new_team.parent:
                end_types = None
                begin_types = [Team.Type.MF]
            else:
                end_types = [Team.Type.KF]
                begin_types = [Team.Type.KF, Team.Type.MF]
        else:
            end_types = [Team.Type.KF]
            begin_types = [Team.Type.KF]

        if end_types:
            end_member_memberships(person, end_date, end_types)
        if begin_types:
            begin_member_memberships(person, transfer_date, begin_types)

        if person.status == person.Status.SUSPENDED_MEMBER:
            suspend_member_memberships(person)
