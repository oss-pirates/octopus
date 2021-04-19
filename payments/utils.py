from datetime import date


def next_year(date_obj):
    """
    Vrátí date za rok od zadané hodnoty
    """
    if date_obj.month == 2 and date_obj.day == 29:
        return date(date_obj.year + 1, date_obj.month, date_obj.day - 1)
    return date(date_obj.year + 1, date_obj.month, date_obj.day)
