def make_name(parts):
    """
    S částí jména vytvoří string. Pokud část chybí, vynechá ji.
    """
    return " ".join(name for name in parts if name)
