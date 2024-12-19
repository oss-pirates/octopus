from people.models import Person


class VisibilityMixin:
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["visibility_choices"] = Person.Visibility
        if self.request.user.is_anonymous:
            context["visibility"] = Person.Visibility.SHOW_TO_ANYONE
        else:
            person = self.request.user.person
            if person.is_member_like:
                context["visibility"] = Person.Visibility.SHOW_TO_MEMBERS
            elif person.is_supporter_like:
                context["visibility"] = Person.Visibility.SHOW_TO_SUPPORTERS
            else:
                context["visibility"] = Person.Visibility.SHOW_TO_LOGGED_IN
        return context
