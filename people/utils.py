from simple_history.models import HistoricalRecords


def make_name(parts, degree_after_name=None):
    """
    S částí jména vytvoří string. Pokud část chybí, vynechá ji.
    """
    name = " ".join(part for part in parts if part)
    return f"{name}, {degree_after_name}" if degree_after_name else name


class ProxyAwareHistoricalRecords(HistoricalRecords):
    """
    Úprava pro použítí v proxy modelech.

    https://github.com/jazzband/django-simple-history/issues/544#issuecomment-590687675
    """

    def get_meta_options(self, model, *args, **kwargs):
        meta_options = super().get_meta_options(model, *args, **kwargs)
        if model._meta.proxy:
            meta_options["managed"] = False
        return meta_options
