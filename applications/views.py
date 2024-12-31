import logging

from django.contrib import messages
from django.shortcuts import redirect
from django.urls import reverse
from django.views import View
from django.views.generic import FormView, TemplateView
from django_weasyprint import WeasyTemplateResponseMixin

from shared.utils import running_in_test_env

from .forms import (
    MembershipApplicationConfirmForm,
    MembershipApplicationProcessForm,
    MembershipApplicationRejectForm,
    SupporterApplicationProcessForm,
    SupporterApplicationRejectForm,
    VerificationApplicationProcessForm,
)
from .models import MembershipApplication, SupporterApplication, VerificationApplication

logger = logging.getLogger()


class VerificationApplicationProcessView(FormView):
    template_name = "admin/verification_application_process.html"
    form_class = VerificationApplicationProcessForm

    def get_success_url(self):
        return reverse("admin:applications_verificationapplication_changelist")

    def get_verification(self):
        return VerificationApplication.objects.select_related("person").get(
            id=self.kwargs["id"]
        )

    def get(self, request, *args, **kwargs):
        try:
            verification = self.get_verification()
        except VerificationApplication.DoesNotExist:
            logger.exception("VerificationApplication does not exists.")
            messages.warning(self.request, "Žádost neexistuje.")
            return redirect(self.get_success_url())

        if not verification.can_process(self.request.user):
            logger.warning(
                "Missing permissions for processing verifications.",
                extra={
                    "user_id": self.request.user.id,
                    "verification_id": self.kwargs["id"],
                },
            )
            messages.warning(
                self.request, "Nemáte oprávnění ke zpracování této žádosti."
            )
            return redirect(self.get_success_url())

        return super().get(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update(self.kwargs["admin_site"].each_context(self.request))
        context["title"] = "Ověření totožnosti osoby"
        context["verification"] = self.get_verification()

        if running_in_test_env():
            context["form"].fields[
                "provided_secret_key"
            ].help_text = "AUTOMATICKY VYPLNĚN POUZE V TESTOVACÍ CHOBOTNICI!"

        return context

    def get_initial(self):
        verification = self.get_verification()
        person = verification.person

        initial = super().get_initial()
        initial["official_first_name"] = person.official_first_name
        initial["official_last_name"] = person.official_last_name
        initial["degree_before_name"] = person.degree_before_name
        initial["degree_after_name"] = person.degree_after_name
        initial["birth_date"] = person.birth_date

        if running_in_test_env():
            initial["provided_secret_key"] = verification.secret_key

        return initial

    def form_valid(self, form):
        verification = self.get_verification()

        provided_secret_key = form.cleaned_data["provided_secret_key"]
        if provided_secret_key != verification.secret_key:
            form.add_error("provided_secret_key", "Ověřovací kód nesouhlasí.")
            return self.form_invalid(form)

        try:
            verification.approve(self.request.user)
        except ValueError as err:
            form.add_error(None, str(err))
            return self.form_invalid(form)

        person = verification.person
        person.degree_before_name = form.cleaned_data["degree_before_name"]
        person.degree_after_name = form.cleaned_data["degree_after_name"]
        person.official_first_name = form.cleaned_data["official_first_name"]
        person.official_last_name = form.cleaned_data["official_last_name"]
        person.birth_date = form.cleaned_data["birth_date"]
        person._change_reason = "Ověření totožnosti."
        person.save()

        messages.success(
            self.request, f"Ověření totožnosti {verification.person} proběhlo úspěšně"
        )
        return super().form_valid(form)


class SupporterApplicationProcessView(FormView):
    template_name = "admin/supporter_application_process.html"
    form_class = SupporterApplicationProcessForm

    def get_success_url(self):
        return reverse("admin:applications_supporterapplication_changelist")

    def get_supporter_application(self):
        return SupporterApplication.objects.select_related("person", "team").get(
            id=self.kwargs["id"]
        )

    def get(self, request, *args, **kwargs):
        try:
            self.application = self.get_supporter_application()
        except SupporterApplication.DoesNotExist:
            logger.exception("SupporterApplication does not exists.")
            messages.warning(self.request, "Žádost neexistuje.")
            return redirect(self.get_success_url())

        if not self.application.can_process(self.request.user):
            logger.warning(
                "Missing permissions for processing supporter application.",
                extra={
                    "user_id": self.request.user.id,
                    "supporter_application_id": self.kwargs["id"],
                },
            )
            messages.warning(
                self.request, "Nemáte oprávnění ke zpracování této žádosti."
            )
            return redirect(self.get_success_url())

        return super().get(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update(self.kwargs["admin_site"].each_context(self.request))
        context["title"] = "Registrace příznivce"
        context["application"] = self.application
        return context

    def form_valid(self, form):
        application = self.get_supporter_application()

        try:
            application.approve(self.request.user)
        except ValueError as err:
            form.add_error(None, str(err))
            return self.form_invalid(form)

        messages.success(
            self.request, f"Registrace příznivce {application.person} proběhla úspěšně"
        )
        return super().form_valid(form)


class SupporterApplicationRejectView(FormView):
    template_name = "admin/supporter_application_reject.html"
    form_class = SupporterApplicationRejectForm

    def get_success_url(self):
        return reverse("admin:applications_supporterapplication_changelist")

    def get_supporter_application(self):
        return SupporterApplication.objects.select_related("person", "team").get(
            id=self.kwargs["id"]
        )

    def get(self, request, *args, **kwargs):
        try:
            self.application = self.get_supporter_application()
        except SupporterApplication.DoesNotExist:
            logger.exception("SupporterApplication does not exists.")
            messages.warning(self.request, "Žádost neexistuje.")
            return redirect(self.get_success_url())

        if not self.application.can_process(self.request.user):
            logger.warning(
                "Missing permissions for processing supporter application.",
                extra={
                    "user_id": self.request.user.id,
                    "supporter_application_id": self.kwargs["id"],
                },
            )
            messages.warning(self.request, "Nemáte oprávnění k zamítnutí této žádosti.")
            return redirect(self.get_success_url())

        return super().get(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update(self.kwargs["admin_site"].each_context(self.request))
        context["title"] = "Zamítnout registraci příznivce"
        context["application"] = self.application
        return context

    def form_valid(self, form):
        application = self.get_supporter_application()

        try:
            application.reject(self.request.user, form.cleaned_data["rejection_reason"])
        except ValueError as err:
            form.add_error(None, str(err))
            return self.form_invalid(form)

        messages.success(
            self.request,
            f"Zamítnutí registrace příznivce {application.person} proběhla úspěšně",
        )
        return super().form_valid(form)


class MembershipApplicationProcessView(FormView):
    template_name = "admin/membership_application_process.html"
    form_class = MembershipApplicationProcessForm

    def get_success_url(self):
        return reverse("admin:applications_membershipapplication_changelist")

    def get_membership_application(self):
        return MembershipApplication.objects.select_related("person", "team").get(
            id=self.kwargs["id"]
        )

    def get(self, request, *args, **kwargs):
        try:
            self.application = self.get_membership_application()
        except MembershipApplication.DoesNotExist:
            logger.exception("MembershipApplication does not exists.")
            messages.warning(self.request, "Žádost neexistuje.")
            return redirect(self.get_success_url())

        if not self.application.can_process(self.request.user):
            logger.warning(
                "Missing permissions for processing membership application.",
                extra={
                    "user_id": self.request.user.id,
                    "membership_application_id": self.kwargs["id"],
                },
            )
            messages.warning(
                self.request, "Nemáte oprávnění ke schválení této žádosti."
            )
            return redirect(self.get_success_url())

        return super().get(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update(self.kwargs["admin_site"].each_context(self.request))
        context["title"] = "Schválit přihlášku člena"
        context["application"] = self.application
        return context

    def form_valid(self, form):
        application = self.get_membership_application()

        try:
            application.approve(self.request.user, form.cleaned_data["acceptation_url"])
        except ValueError as err:
            form.add_error(None, str(err))
            return self.form_invalid(form)

        messages.success(
            self.request,
            f"Schválení žádosti o členství {application.person} proběhlo úspěšně",
        )
        return super().form_valid(form)


class MembershipApplicationConfirmView(FormView):
    template_name = "admin/membership_application_confirm.html"
    form_class = MembershipApplicationConfirmForm

    def get_success_url(self):
        return reverse("admin:applications_membershipapplication_changelist")

    def get_membership_application(self):
        return MembershipApplication.objects.select_related("person", "team").get(
            id=self.kwargs["id"]
        )

    def get(self, request, *args, **kwargs):
        try:
            self.application = self.get_membership_application()
        except MembershipApplication.DoesNotExist:
            logger.exception("MembershipApplication does not exists.")
            messages.warning(self.request, "Žádost neexistuje.")
            return redirect(self.get_success_url())

        if not self.application.can_confirm(self.request.user):
            logger.warning(
                "Missing permissions for confirming membership application.",
                extra={
                    "user_id": self.request.user.id,
                    "membership_application_id": self.kwargs["id"],
                },
            )
            messages.warning(self.request, "Nemáte oprávnění k potvrzení této žádosti.")
            return redirect(self.get_success_url())

        return super().get(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update(self.kwargs["admin_site"].each_context(self.request))
        context["title"] = "Schválit přijetí člena"
        context["application"] = self.application
        return context

    def form_valid(self, form):
        application = self.get_membership_application()

        try:
            application.confirm(self.request.user)
        except ValueError as err:
            form.add_error(None, str(err))
            return self.form_invalid(form)

        messages.success(
            self.request,
            f"Potvrzení žádosti o členství {application.person} proběhlo úspěšně",
        )
        return super().form_valid(form)


class MembershipApplicationPdfView(WeasyTemplateResponseMixin, TemplateView):
    template_name = "applications/membership_application_pdf.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["person"] = self.application.person
        context["application"] = self.application
        return context

    def get_pdf_filename(self):
        return f"prihlaska_pirati_{self.application.id}.pdf"

    def get_membership_application(self):
        return MembershipApplication.objects.select_related("person", "team").get(
            id=self.kwargs["id"]
        )

    def get(self, request, *args, **kwargs):
        try:
            self.application = self.get_membership_application()
        except MembershipApplication.DoesNotExist:
            logger.exception("MembershipApplication does not exists.")
            messages.warning(self.request, "Žádost neexistuje.")
            return redirect(
                reverse("admin:applications_membershipapplication_changelist")
            )

        if self.application.status not in [
            MembershipApplication.Status.NEW,
            MembershipApplication.Status.APPROVED,
        ]:
            logger.exception("MembershipApplication is not in process.")
            messages.warning(
                self.request, "Žádost již není rozpracovaná a nelze vytisknout."
            )
            return redirect(
                reverse(
                    "admin:applications_membershipapplication_change",
                    args=(self.application.id,),
                )
            )

        if self.application.can_process(request.user):
            return super().get(request, *args, **kwargs)

        logger.warning(
            "Missing permissions for printing membership application.",
            extra={
                "user_id": self.request.user.id,
                "membership_application_id": self.kwargs["id"],
            },
        )
        messages.warning(self.request, "Nemáte oprávnění k tisku této žádosti.")
        return redirect(
            reverse(
                "admin:applications_membershipapplication_change",
                args=(self.application.id,),
            )
        )


class MembershipApplicationRejectView(FormView):
    template_name = "admin/membership_application_reject.html"
    form_class = MembershipApplicationRejectForm

    def get_success_url(self):
        return reverse("admin:applications_membershipapplication_changelist")

    def get_membership_application(self):
        return MembershipApplication.objects.select_related("person", "team").get(
            id=self.kwargs["id"]
        )

    def get(self, request, *args, **kwargs):
        try:
            self.application = self.get_membership_application()
        except MembershipApplication.DoesNotExist:
            logger.exception("MembershipApplication does not exists.")
            messages.warning(self.request, "Žádost neexistuje.")
            return redirect(self.get_success_url())

        if not self.application.can_process(self.request.user):
            logger.warning(
                "Missing permissions for rejecting membership application.",
                extra={
                    "user_id": self.request.user.id,
                    "membership_application_id": self.kwargs["id"],
                },
            )
            messages.warning(self.request, "Nemáte oprávnění k zamítnutí této žádosti.")
            return redirect(self.get_success_url())

        return super().get(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update(self.kwargs["admin_site"].each_context(self.request))
        context["title"] = "Zamítnout přihlášku člena"
        context["application"] = self.application
        return context

    def form_valid(self, form):
        application = self.get_membership_application()

        try:
            application.reject(
                self.request.user,
                form.cleaned_data["acceptation_url"],
                form.cleaned_data["rejection_reason"],
            )
        except ValueError as err:
            form.add_error(None, str(err))
            return self.form_invalid(form)

        messages.success(
            self.request,
            f"Zamítnutí žádosti o členství {application.person} proběhlo úspěšně",
        )
        return super().form_valid(form)


class ApplicationDeactivateView(View):
    def get(self, request, id, *args, **kwargs):
        if kwargs["application_type"] == "verification":
            application = VerificationApplication.objects.get(id=id)
            response = redirect(
                "admin:applications_verificationapplication_change", object_id=id
            )
        elif kwargs["application_type"] == "supporter":
            application = SupporterApplication.objects.get(id=id)
            response = redirect(
                "admin:applications_supporterapplication_change", object_id=id
            )
        elif kwargs["application_type"] == "membership":
            application = MembershipApplication.objects.get(id=id)
            response = redirect(
                "admin:applications_membershipapplication_change", object_id=id
            )
        else:
            return redirect(request.META.get("HTTP_REFERER") or "admin:index")

        if not application.can_deactivate(request.user):
            messages.error(request, f"Nemáte oprávnění měnit {application}.")
            return response

        if application.status == application.Status.NEW:
            application.deactivate(request.user)
            messages.success(request, f"{application} byla změněna na neaktivní.")
        else:
            messages.error(
                request,
                f"{application} není nová. Na neaktivní lze změnit pouze nové žádosti.",
            )
        return response


class ApplicationReactivateView(View):
    def get(self, request, id, *args, **kwargs):
        if kwargs["application_type"] == "verification":
            application = VerificationApplication.objects.get(id=id)
            response = redirect(
                "admin:applications_verificationapplication_change", object_id=id
            )
        elif kwargs["application_type"] == "supporter":
            application = SupporterApplication.objects.get(id=id)
            response = redirect(
                "admin:applications_supporterapplication_change", object_id=id
            )
        elif kwargs["application_type"] == "membership":
            application = MembershipApplication.objects.get(id=id)
            response = redirect(
                "admin:applications_membershipapplication_change", object_id=id
            )
        else:
            return redirect(request.META.get("HTTP_REFERER") or "admin:index")

        if not application.can_deactivate(request.user):
            messages.error(request, f"Nemáte oprávnění měnit {application}.")
            return response

        if application.status == application.Status.INACTIVE:
            application.reactivate(request.user)
            messages.success(request, f"{application} byla změněna na novou.")
        else:
            messages.error(
                request,
                f"{application} není neaktivní. Na novou lze změnit pouze neaktivní žádosti.",
            )
        return response
