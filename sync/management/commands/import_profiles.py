import os
from collections import defaultdict
from urllib import request

from django.core.files import File
from django.core.management.base import BaseCommand
from markdownify import markdownify

from people.models import Person
from profiles.models import Profile

from ...lidedb import LideDB


def has_texts(old):
    return any((old.text_short, old.text_long, old.text_why))


def get_kind(old):
    if old.kind == 1:
        return Profile.PERSONAL
    if old.kind == 2:
        return Profile.PIRATE
    if old.kind == 3:
        return Profile.PARLIMENTARY
    if old.kind == 4:
        return Profile.REPRESENTATIVE
    raise ValueError(f"Unknown kind {old.kind} for profile ID {old.id}")


def download_profile_photo(profile, old):
    url = f"https://lide.pirati.cz/media/{old.photo}"
    result = request.urlretrieve(url)
    profile.photo.save(os.path.basename(old.photo).lower(), File(open(result[0], "rb")))
    profile.save()


def to_markdown(value):
    if value:
        return markdownify(value)
    return value


def fill_degrees(person, profile, changed=False):
    if not person.degree_before_name and profile.deg_before:
        person.degree_before_name = profile.deg_before
        changed = True

    if not person.degree_after_name and profile.deg_after:
        person.degree_after_name = profile.deg_after
        changed = True

    return changed


def fill_contacts(person, profile, changed=False):
    if not person.phone and profile.phone:
        person.phone = profile.phone
        person.phone_visibility = Person.SHOW_TO_ANYONE
        changed = True
    elif person.phone and person.phone == profile.phone:
        person.phone_visibility = Person.SHOW_TO_ANYONE
        changed = True

    if not person.contact_email and profile.email:
        person.contact_email = profile.email
        person.contact_email_visibility = Person.SHOW_TO_ANYONE
        changed = True
    elif person.contact_email and person.contact_email == profile.email:
        person.contact_email_visibility = Person.SHOW_TO_ANYONE
        changed = True

    return changed


class Command(BaseCommand):
    help = "Naimportuje profily z lidé."

    def handle(self, *args, **options):
        lide = LideDB()

        report = defaultdict(set)

        for old in lide.get_all_personprofiles():
            try:
                person = Person.objects.get(lide_db_id=old.person_id)
            except Person.DoesNotExist:
                report["missing_person"].add(f"Lide ID {old.person_id}")
                continue

            profile, created = Profile.objects.get_or_create(
                person=person,
                lide_db_id=old.id,
                defaults={
                    "kind": get_kind(old),
                    "deg_before": old.deg_before,
                    "deg_after": old.deg_after,
                    "email": old.email,
                    "phone": old.phone,
                    "facebook_url": old.facebook,
                    "twitter_url": old.twitter,
                    "instagram_url": old.instagram,
                    "office_street": old.off_addr,
                    "office_city": old.off_city,
                    "office_country": old.off_country,
                    "office_zip": old.off_zip,
                    "text_short": to_markdown(old.text_short),
                    "text_long": to_markdown(old.text_long),
                    "text_why": to_markdown(old.text_why),
                },
            )

            if created:
                self.stdout.write(f" + imported {old.id} as {profile.id}")
                if old.photo:
                    try:
                        download_profile_photo(profile, old)
                        self.stdout.write(f" + photo for {profile.id}")
                    except:
                        report["failed_photo"].add(
                            f"Profile ID {old.id} photo: {old.photo}"
                        )

                changed = fill_degrees(person, profile)
                changed = fill_contacts(person, profile, changed)
                if changed:
                    person.save()

            else:
                self.stdout.write(f" . skipped existing {old.id}")

        # hotovo

        self.stdout.write("\n----------------------\n\n")
        for key, values in report.items():
            self.stdout.write(f"\n{key} ({len(values)}):\n\n")
            for val in sorted(values):
                self.stdout.write(val)
