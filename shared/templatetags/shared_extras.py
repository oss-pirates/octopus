from django import template
from django.utils.safestring import mark_safe
from markdownx.utils import markdownify

from octopus.utils import bool_icon as bool_icon_
from octopus.utils import bool_icon_alt as bool_icon_alt_
from people.models import Person

register = template.Library()


@register.filter
def markdown(value):
    return mark_safe(markdownify(value))


@register.filter
def bool_icon(value):
    return bool_icon_(value)


@register.filter
def bool_icon_alt(value):
    return bool_icon_alt_(value)


@register.simple_tag
def gender_title(person, default, male, female):
    if person.gender == Person.Gender.MALE:
        return male
    if person.gender == Person.Gender.FEMALE:
        return female
    return default
