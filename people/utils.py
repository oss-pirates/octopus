def make_name(parts, degree_after_name=None):
    """
    S částí jména vytvoří string. Pokud část chybí, vynechá ji.
    """
    name = " ".join(part for part in parts if part)
    return f"{name}, {degree_after_name}" if degree_after_name else name
