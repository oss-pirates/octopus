INDEPENDENT_PARTY_SHORTCUT = "NK"

DEFAULT_PARTIES = (
    {
        "shortcut": "Piráti",
        "name": "Česká pirátská strana",
        "order": 1,
    },
    {
        "shortcut": INDEPENDENT_PARTY_SHORTCUT,
        "name": "Nezávislý kandidát",
        "order": 2,
        "can_affiliate": False,
    },
    {
        "shortcut": "BEZPP",
        "name": "Bez politické příslušnosti",
        "order": 3,
        "can_nominate": False,
    },
)
