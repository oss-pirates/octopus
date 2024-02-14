from . import config
from .models import Group, GroupMembership, Team


def get_party_contact_by_koks_group():
    try:
        return Group.objects.get(shortcut=config.PIR_CONTACT_BY_KOKS_SHORTCUT)
    except Group.DoesNotExist:
        team = Team.objects.get(shortcut=config.PIR_CONTACT_BY_KOKS_TEAM_SHORTCUT)
        return Group.objects.create(
            system_identifier=config.CONTACT_BY_KOKS_SYSTEM_IDENTIFIER,
            management=Group.Management.AUTO,
            shortcut=config.PIR_CONTACT_BY_KOKS_SHORTCUT,
            name=config.PIR_CONTACT_BY_KOKS_NAME,
            team=team,
        )


def get_region_contact_by_koks_group(region):
    shortcut = config.KS_CONTACT_BY_KOKS_SHORTCUT.format(
        team_shortcut=region.shortcut
    ).lower()
    group, _ = Group.objects.get_or_create(
        shortcut=shortcut,
        defaults={
            "system_identifier": config.CONTACT_BY_KOKS_SYSTEM_IDENTIFIER,
            "management": Group.Management.AUTO,
            "name": config.KS_CONTACT_BY_KOKS_NAME.format(
                team_shortcut=region.shortcut
            ),
            "team": region,
        },
    )
    return group


def get_district_contact_by_koks_group(district):
    shortcut = config.MS_CONTACT_BY_KOKS_SHORTCUT.format(
        team_shortcut=district.shortcut
    ).lower()
    group, _ = Group.objects.get_or_create(
        shortcut=shortcut,
        defaults={
            "system_identifier": config.CONTACT_BY_KOKS_SYSTEM_IDENTIFIER,
            "management": Group.Management.AUTO,
            "name": config.MS_CONTACT_BY_KOKS_NAME.format(
                team_shortcut=district.shortcut
            ),
            "team": district,
        },
    )
    return group


def refresh_contact_by_koks_groups(person):
    if (
        not person.is_active
        or not person.contact_by_koks
        or person.status != person.Status.PERSON
    ):
        for gm in GroupMembership.objects.filter(
            person=person,
            group__system_identifier=config.CONTACT_BY_KOKS_SYSTEM_IDENTIFIER,
        ):
            gm.delete()

        return

    groups = set(
        Group.objects.filter(
            system_identifier=config.CONTACT_BY_KOKS_SYSTEM_IDENTIFIER,
            membership__person=person,
        )
    )

    expected_groups = {get_party_contact_by_koks_group()}
    if person.region:
        expected_groups.add(get_region_contact_by_koks_group(person.region))
    if person.district:
        expected_groups.add(get_district_contact_by_koks_group(person.district))

    if person.is_active and person.contact_by_koks:
        # add to expected groups
        for group in expected_groups - groups:
            GroupMembership.objects.get_or_create(
                person=person, is_auto=True, group=group
            )

        # clean from old groups
        for group in groups - expected_groups:
            gm = GroupMembership.objects.get(person=person, group=group)
            gm.delete()
