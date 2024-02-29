import logging

from . import config
from .models import Group, GroupMembership, Team

logger = logging.getLogger()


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


def make_election_group_shortcut(election, prefix=None):
    if election.type not in [
        election.Type.EUROPEAN,
        election.Type.PARLIMENT,
        election.Type.REGIONAL,
        election.Type.SENATE,
    ]:
        raise NotImplementedError()

    if prefix is None:
        prefix = config.CANDIDATED_GROUP_MAIN_TEAM_SHORTCUT

    parts = [
        prefix,
        config.CANDIDATES_GROUP_SHORTCUT,
        f"{election.type}-{election.year}",
    ]
    return "_".join(parts).lower()


def make_candidates_list_group_shortcut(candidates_list):
    prefix = None
    if candidates_list.team:
        prefix = candidates_list.team.shortcut
    return make_election_group_shortcut(candidates_list.election, prefix)


def get_election_group(election):
    shortcut = make_election_group_shortcut(election)
    try:
        return Group.objects.get(shortcut=shortcut)
    except Group.DoesNotExist:
        name = config.CANDIDATES_GROUP_NAME.format(
            election_name=election.get_type_display(), election_year=election.year
        )
        team = Team.objects.get(shortcut=config.CANDIDATED_GROUP_MAIN_TEAM_SHORTCUT)
        return Group.objects.create(
            shortcut=shortcut,
            system_identifier=config.CANDIDATES_GROUP_SYSTEM_IDENTIFIER,
            management=Group.Management.AUTO,
            name=name,
            team=team,
        )


def get_candidates_list_group(candidates_list):
    shortcut = make_candidates_list_group_shortcut(candidates_list)
    name = config.CANDIDATES_GROUP_NAME.format(
        election_name=candidates_list.election.get_type_display(),
        election_year=candidates_list.election.year,
    )
    if candidates_list.team:
        name = f"{name} - {candidates_list.team.name}"

    group, _ = Group.objects.get_or_create(
        shortcut=shortcut,
        defaults={
            "system_identifier": config.CANDIDATES_GROUP_SYSTEM_IDENTIFIER,
            "management": Group.Management.AUTO,
            "name": name,
            "team": candidates_list.team,
        },
    )
    return group


def add_candidate_to_candidates_groups(candidate):
    if not candidate.person:
        logger.warning(
            "Tried to add candidate without person into candidates group.",
            extra={"candidate_id": candidate.id},
        )
        return

    expected_groups = set(
        (
            get_election_group(candidate.candidates_list.election),
            get_candidates_list_group(candidate.candidates_list),
        )
    )
    for group in expected_groups:
        GroupMembership.objects.get_or_create(
            person=candidate.person, is_auto=True, group=group
        )


def remove_candidate_from_candidates_groups(candidate):
    expected_groups = set(
        (
            get_election_group(candidate.candidates_list.election),
            get_candidates_list_group(candidate.candidates_list),
        )
    )
    for gm in GroupMembership.objects.filter(
        person=candidate.person, group__in=expected_groups
    ):
        gm.delete()
