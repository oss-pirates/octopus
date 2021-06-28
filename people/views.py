from dal import autocomplete
from django.contrib import messages
from django.shortcuts import redirect
from django.utils.html import format_html
from django.views.generic import TemplateView
from django.views.generic.detail import SingleObjectMixin

from applications.models import (
    MembershipApplication,
    SupporterApplication,
    VerificationApplication,
)
from octopus.utils import running_in_test_env
from organization.utils import transfer_person

from .forms import PersonTransferForm
from .models import Person, ProblemTag, SystemTag


class PersonActionsView(SingleObjectMixin, TemplateView):
    template_name = "admin/person_actions.html"
    model = Person

    def get(self, request, *args, **kwargs):
        self.object = self.get_object()
        return super().get(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update(self.kwargs["admin_site"].each_context(self.request))
        context["running_in_test_env"] = running_in_test_env()

        context["person"] = self.object
        context[
            "has_verification_application"
        ] = VerificationApplication.objects.filter(
            person=self.object, status=VerificationApplication.NEW
        ).exists()

        if self.request.user.has_perm("people.transfer_person"):
            context["transfer_form"] = PersonTransferForm()
        else:
            context["transfer_form"] = None

        return context

    def post(self, request, *args, **kwargs):
        person = self.get_object()

        if "_create_verification" in request.POST:
            VerificationApplication.create(
                person, request.user, "vytvořena v Chobotnici"
            )
            messages.success(
                request, f"Žádost ověření totožnosti osoby {person} byla vytvořena."
            )
            return redirect("admin:applications_verificationapplication_changelist")

        if "_create_supporter_application" in request.POST:
            try:
                SupporterApplication.create(
                    person, request.user, "vytvořena v Chobotnici"
                )
            except Exception as exc:
                messages.error(request, exc)
                return redirect("admin:person_actions", pk=person.id)

            messages.success(
                request, f"Žádost stát se RegP osoby {person} byla vytvořena."
            )
            return redirect("admin:applications_supporterapplication_changelist")

        if "_create_membership_application" in request.POST:
            try:
                MembershipApplication.create(
                    person, request.user, "vytvořena v Chobotnici"
                )
            except Exception as exc:
                messages.error(request, exc)
                return redirect("admin:person_actions", pk=person.id)

            messages.success(
                request, f"Žádost stát se členem osoby {person} byla vytvořena."
            )
            return redirect("admin:applications_membershipapplication_changelist")

        if "_transfer" in request.POST:
            if self.request.user.has_perm("people.transfer_person"):
                form = PersonTransferForm(request.POST)
                if form.is_valid():
                    transfer_person(
                        person, form.cleaned_data["home_team"], request.user
                    )
                    messages.success(
                        request, f"Domácí sdružení osoby {person} bylo změněno."
                    )
                    return redirect("admin:people_person_change", object_id=person.id)
            messages.error(request, "Neplatná akce!")
            return redirect("admin:person_actions", pk=person.id)

        raise NotImplementedError()


class SystemTagAutocomplete(autocomplete.Select2QuerySetView):
    def get_queryset(self):
        if not self.request.user.is_authenticated:
            return SystemTag.objects.none()
        qs = SystemTag.objects.all()
        if self.q:
            qs = qs.filter(name__istartswith=self.q)
        return qs


class ProblemTagAutocomplete(autocomplete.Select2QuerySetView):
    def get_queryset(self):
        if not self.request.user.is_authenticated:
            return ProblemTag.objects.none()
        qs = ProblemTag.objects.all()
        if self.q:
            qs = qs.filter(name__istartswith=self.q)
        return qs


class PersonExtendedAutocomplete(autocomplete.Select2QuerySetView):
    def get_queryset(self):
        if not self.request.user.is_authenticated:
            return Person.objects.none()
        qs = Person.objects.all().select_related("home_team__parent")
        if self.q:
            qs = qs.simple_search(self.q)
        return qs

    def get_result_label(self, item):
        return format_html(
            "{} {} &nbsp;|&nbsp; VS {} &nbsp;|&nbsp; {}",
            item.status_mark(),
            item,
            item.forum_id,
            item.home_team_full_name(),
        )
