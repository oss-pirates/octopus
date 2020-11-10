def contains_in_order(collection, item_earlier, item_later):
    """
    Vrací true pokud jsou prvky v kolekci v daném pořadí.
    """
    return collection.index(item_earlier) < collection.index(item_later)
