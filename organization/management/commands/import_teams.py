import math

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from sqlalchemy import create_engine, text

from ...models import Team

regions = [
    # (people_db_id, name, shortcut)
    (130100, "Praha", "PHA"),
    (130200, "Karlovarský kraj", "KVK"),
    (130300, "Olomoucký kraj", "OLK"),
    (130400, "Moravskoslezský kraj", "MSK"),
    (130500, "Zlínský kraj", "ZLK"),
    (130600, "Jihomoravský kraj", "JHM"),
    (130700, "Vysočina", "VYS"),
    (130800, "Pardubický kraj", "PAK"),
    (130900, "Královéhradecký kraj", "KHK"),
    (131000, "Ústecký kraj", "ULK"),
    (131100, "Liberecký kraj", "LBK"),
    (131200, "Jihočeský kraj", "JHC"),
    (131300, "Plzeňský kraj", "PLK"),
    (131400, "Středočeský kraj", "STC"),
]

departments = [
    ("AO", "Administrativní odbor"),
    ("TO", "Technický odbor"),
    ("PO", "Personální odbor"),
    ("MO", "Mediální odbor"),
    ("ZO", "Zahraniční odbor"),
]


def print_log(team, created):
    if created:
        print("+", team)
    else:
        print(" ", team)


def create_root_teams():
    party, created = Team.objects.get_or_create(
        type=Team.PARTY,
        defaults={
            "type": Team.PARTY,
            "name": "Piráti",
            "shortcut": "Piráti",
        },
    )
    print_log(party, created)

    cf, created = Team.objects.get_or_create(
        type=Team.CF,
        defaults={
            "type": Team.CF,
            "name": "Celostátní fórum",
            "shortcut": "CF",
            "parent": party,
        },
    )
    print_log(cf, created)

    rp, created = Team.objects.get_or_create(
        type=Team.RP,
        defaults={
            "type": Team.RP,
            "name": "Republikové předsednictvo",
            "shortcut": "RP",
            "parent": cf,
        },
    )
    print_log(rp, created)

    rv, created = Team.objects.get_or_create(
        type=Team.RV,
        defaults={
            "type": Team.RV,
            "name": "Republikový výbor",
            "shortcut": "RV",
            "parent": cf,
        },
    )
    print_log(rv, created)

    jrv, created = Team.objects.get_or_create(
        type=Team.JRV,
        defaults={
            "type": Team.JRV,
            "name": "Jednatelé",
            "shortcut": "JRV",
            "parent": rv,
        },
    )
    print_log(jrv, created)

    kk, created = Team.objects.get_or_create(
        type=Team.KK,
        defaults={
            "type": Team.KK,
            "name": "Kontrolní komise",
            "shortcut": "KK",
            "parent": cf,
        },
    )
    print_log(kk, created)

    rk, created = Team.objects.get_or_create(
        type=Team.RK,
        defaults={
            "type": Team.RK,
            "name": "Rozhodčí komise",
            "shortcut": "RK",
            "parent": cf,
        },
    )
    print_log(rk, created)

    kan, created = Team.objects.get_or_create(
        type=Team.TEAM,
        shortcut="KaS",
        defaults={
            "type": Team.TEAM,
            "name": "Kancelář strany",
            "shortcut": "KaS",
            "parent": cf,
        },
    )
    print_log(kan, created)

    regp, created = Team.objects.get_or_create(
        type=Team.REGP,
        shortcut="RegP",
        defaults={
            "type": Team.REGP,
            "name": "Registrovaní příznivci",
            "shortcut": "RegP",
            "parent": party,
        },
    )
    print_log(regp, created)

    for shortcut, name in departments:
        dep, created = Team.objects.get_or_create(
            type=Team.DEPARTMENT,
            shortcut=shortcut,
            defaults={
                "type": Team.DEPARTMENT,
                "name": name,
                "shortcut": shortcut,
                "parent": cf,
            },
        )
        print_log(dep, created)

        if shortcut == "TO":
            team, created = Team.objects.get_or_create(
                type=Team.TEAM,
                shortcut="TO admin",
                defaults={
                    "type": Team.TEAM,
                    "name": "Administrátoři TO",
                    "shortcut": "TO admin",
                    "parent": dep,
                },
            )
            print_log(team, created)

        if shortcut == "AO":
            team, created = Team.objects.get_or_create(
                type=Team.TEAM,
                shortcut="AO admin",
                defaults={
                    "type": Team.TEAM,
                    "name": "Správci AO",
                    "shortcut": "AO admin",
                    "parent": dep,
                },
            )
            print_log(team, created)

    return party


def create_regions(party):
    out = {}
    for id, name, shortcut in regions:
        ks, created = Team.objects.get_or_create(
            people_db_id=id,
            type=Team.KS,
            defaults={
                "type": Team.KS,
                "people_db_id": id,
                "name": f"KS {name}",
                "shortcut": shortcut,
                "parent": party,
            },
        )
        print_log(ks, created)

        kf, created = Team.objects.get_or_create(
            parent=ks,
            type=Team.KF,
            defaults={
                "type": Team.KF,
                "name": f"KF {name}",
                "shortcut": f"KF {shortcut}",
                "parent": ks,
            },
        )
        print_log(kf, created)

        pks, created = Team.objects.get_or_create(
            parent=kf,
            type=Team.PKS,
            defaults={
                "type": Team.PKS,
                "name": f"PKS {name}",
                "shortcut": f"PKS {shortcut}",
                "parent": kf,
            },
        )
        print_log(pks, created)

        regp, created = Team.objects.get_or_create(
            parent=ks,
            type=Team.KS_REGP,
            defaults={
                "type": Team.KS_REGP,
                "name": f"RegP {name}",
                "shortcut": f"RegP {shortcut}",
                "parent": ks,
            },
        )
        print_log(regp, created)

        koks, created = Team.objects.get_or_create(
            parent=ks,
            type=Team.KOKS,
            defaults={
                "type": Team.KOKS,
                "name": f"KoKs {name}",
                "shortcut": f"KoKs {shortcut}",
                "parent": ks,
            },
        )
        print_log(koks, created)

        out[id] = ks

    return out


def get_districts(conn):
    results = conn.execute(text("SELECT * FROM ms"))
    return results.fetchall()


def create_districts(districts_data, regions):
    for old in districts_data:
        name = old.name.strip()

        if old.id > 99000000:
            name = name[10:]
            region_id = int(math.floor((old.id - 99000000) / 100) * 100)
            deleted = True
        else:
            region_id = int(math.floor(old.id / 100) * 100)
            deleted = False

        ms, created = Team.objects.get_or_create(
            people_db_id=old.id,
            type=Team.MS,
            defaults={
                "name": f"Zrušeno - MS {name}" if deleted else f"MS {name}",
                "people_db_id": old.id,
                "type": Team.MS,
                "parent": regions[region_id],
                "is_terminated": deleted,
            },
        )
        print_log(ms, created)

        if deleted:
            continue

        mf, created = Team.objects.get_or_create(
            parent=ms,
            type=Team.MF,
            defaults={
                "type": Team.MF,
                "name": f"MF {name}",
                "parent": ms,
            },
        )
        print_log(mf, created)

        pms, created = Team.objects.get_or_create(
            parent=mf,
            type=Team.PMS,
            defaults={
                "type": Team.PMS,
                "name": f"PMS {name}",
                "parent": mf,
            },
        )
        print_log(pms, created)

        regp, created = Team.objects.get_or_create(
            parent=ms,
            type=Team.MS_REGP,
            defaults={
                "type": Team.MS_REGP,
                "name": f"RegP {name}",
                "parent": ms,
            },
        )
        print_log(regp, created)


class Command(BaseCommand):
    help = "Vytvoří a naimportuje základní týmy"

    def handle(self, *args, **options):
        if not settings.PEOPLE_DB_DSN:
            raise CommandError("V konfiguraci chybí PEOPLE_DB_DSN.")

        party = create_root_teams()
        regions = create_regions(party)

        engine = create_engine(settings.PEOPLE_DB_DSN)
        with engine.connect() as conn:
            districts_data = get_districts(conn)

        create_districts(districts_data, regions)
