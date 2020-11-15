def contains_in_order(collection, item_earlier, item_later):
    """
    Vrací true pokud jsou prvky v kolekci v daném pořadí.
    """
    return collection.index(item_earlier) < collection.index(item_later)


def make_name(parts):
    """
    S částí jména vytvoří string. Pokud část chybí, vynechá ji.
    """
    return " ".join(name for name in parts if name)
