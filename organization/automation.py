from .models import Team, TeamMembership


def set_supporter_memberships(person):
    if person.district:
        ms_regp = person.district.children.get(type=Team.MS_REGP)
        TeamMembership.objects.create(
            person=person, team=ms_regp, role=TeamMembership.MEMBER
        )

    ks_regp = person.region.children.get(type=Team.KS_REGP)
    TeamMembership.objects.create(
        person=person, team=ks_regp, role=TeamMembership.MEMBER
    )

    regp = Team.objects.get(type=Team.REGP)
    TeamMembership.objects.create(person=person, team=regp, role=TeamMembership.MEMBER)


def delete_supporter_memberships(person):
    for tm in TeamMembership.objects.filter(
        person=person, team__type__in=[Team.REGP, Team.KS_REGP, Team.MS_REGP]
    ):
        tm.delete()


def suspend_supporter_memberships(person):
    for tm in TeamMembership.objects.filter(
        person=person, team__type__in=[Team.REGP, Team.KS_REGP, Team.MS_REGP]
    ):
        tm.is_suspended = True
        tm.save()


def resume_supporter_memberships(person):
    for tm in TeamMembership.objects.filter(
        person=person, team__type__in=[Team.REGP, Team.KS_REGP, Team.MS_REGP]
    ):
        tm.is_suspended = False
        tm.save()


def set_member_memberships(person):
    if person.district:
        mf = person.district.children.get(type=Team.MF)
        TeamMembership.objects.create(
            person=person, team=mf, role=TeamMembership.MEMBER
        )

    kf = person.region.children.get(type=Team.KF)
    TeamMembership.objects.create(person=person, team=kf, role=TeamMembership.MEMBER)

    cf = Team.objects.get(type=Team.CF)
    TeamMembership.objects.create(person=person, team=cf, role=TeamMembership.MEMBER)


def delete_member_memberships(person):
    for tm in TeamMembership.objects.filter(
        person=person, team__type__in=[Team.CF, Team.KF, Team.MF]
    ):
        tm.delete()


def suspend_member_memberships(person):
    for tm in TeamMembership.objects.filter(
        person=person, team__type__in=[Team.CF, Team.KF, Team.MF]
    ):
        tm.is_suspended = True
        tm.save()


def resume_member_memberships(person):
    for tm in TeamMembership.objects.filter(
        person=person, team__type__in=[Team.CF, Team.KF, Team.MF]
    ):
        tm.is_suspended = False
        tm.save()


def process_team_membership(event):
    """
    Vyhodnotí a provede změny zařazení osoby do týmů na základě PersonEvent.
    """
    if event.event in event.SUPPORTER_BEGIN:
        set_supporter_memberships(event.person)

    elif event.event in [event.SUPPORTER_END, event.SUPPORTER_END_UNVERIFIED]:
        delete_supporter_memberships(event.person)

    elif event.event == event.SUPPORTER_SUSPENSION_BEGIN:
        suspend_supporter_memberships(event.person)

    elif event.event == event.SUPPORTER_SUSPENSION_END:
        resume_supporter_memberships(event.person)

    elif event.event == event.MEMBERSHIP_BEGIN:
        delete_supporter_memberships(event.person)
        set_member_memberships(event.person)

    elif event.event == event.MEMBERSHIP_END:
        delete_member_memberships(event.person)
        if event.person.status == event.person.SUPPORTER:
            set_supporter_memberships(event.person)

    elif event.event in [event.SUSPENSION_BEGIN, event.SUSPENSION_PAYMENT]:
        suspend_member_memberships(event.person)

    elif event.event in [event.SUSPENSION_END, event.SUSPENSION_PAYMENT_END]:
        if event.person.status == event.person.MEMBER:
            resume_member_memberships(event.person)

    elif event.event == event.MEMBERSHIP_EXPULSED:
        delete_member_memberships(event.person)

    elif event.event == event.DEATH:
        for tm in TeamMembership.objects.filter(person=event.person):
            tm.delete()


def transfer_membership(person, new_team):
    """
    Přesune osobu do jiného sdužení a změní zařazení v příslušných týmech, pokud
    se jedná o člena nebo RegP.
    """
    person.home_team = new_team
    person.save()

    if person.status == person.SUPPORTER:
        delete_supporter_memberships(person)
        set_supporter_memberships(person)

    elif person.status == person.SUSPENDED_SUPPORTER:
        delete_supporter_memberships(person)
        set_supporter_memberships(person)
        suspend_supporter_memberships(person)

    elif person.status == person.MEMBER:
        delete_member_memberships(person)
        set_member_memberships(person)

    elif person.status == person.SUSPENDED_MEMBER:
        delete_member_memberships(person)
        set_member_memberships(person)
        suspend_member_memberships(person)
