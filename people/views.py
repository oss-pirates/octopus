from datetime import date
from itertools import chain
from operator import itemgetter

from dal import autocomplete
from django.contrib import messages
from django.shortcuts import redirect
from django.utils.html import format_html
from django.utils.safestring import mark_safe
from django.views.generic import TemplateView
from django.views.generic.detail import SingleObjectMixin

from applications.models import (
    MembershipApplication,
    SupporterApplication,
    VerificationApplication,
)
from emails.models import EmailAccount
from emails.utils import make_pirate_email
from notifications.process import send_username_changed_email
from octopus.utils import change_url
from organization.utils import transfer_person
from shared.utils import running_in_test_env
from sync.actions import (
    anonymize_person,
    change_username,
    delete_person,
    pre_anonymize_and_delete_checks,
    reactivate_person,
)
from sync.connections import forum_db, keycloak_api

from .forms import (
    AnonymizePersonForm,
    ChangeUsernameForm,
    ChangeUsernameWithAliasForm,
    DeletePersonForm,
    GuestMembershipForm,
    PersonReactivateForm,
    PersonTransferForm,
)
from .models import (
    NalodeniTag,
    Person,
    PersonEvent,
    ProblemTag,
    SystemTag,
    UsernameLock,
)


class PersonActionsView(SingleObjectMixin, TemplateView):
    template_name = "admin/person_actions.html"
    model = Person

    def get(self, request, *args, **kwargs):
        self.object = self.get_object()
        return super().get(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update(self.kwargs["admin_site"].each_context(self.request))
        context["title"] = "osoba: akce"
        context["running_in_test_env"] = running_in_test_env()

        person = self.object

        context["person"] = person
        context["has_verification_application"] = (
            VerificationApplication.objects.filter(
                person=person, status=VerificationApplication.Status.NEW
            ).exists()
        )

        if self.request.user.has_perm("people.transfer_person"):
            context["transfer_form"] = PersonTransferForm()

        if (
            self.request.user.has_perm("people.transfer_person_limited")
            and person.status == Person.Status.PERSON
        ):
            context["transfer_form"] = PersonTransferForm()

        if (
            self.request.user.has_perm("people.deactivate_person")
            and not person.is_active
        ):
            context["reactivate_form"] = PersonReactivateForm()

        if (
            person.is_member_like
            and not person.is_guest_member
            and self.request.user.has_perm("people.manage_guest_membership")
        ):
            context["guest_membership_form"] = GuestMembershipForm()

        if self.request.user.has_perm("people.change_person_username"):
            if person.pirate_email:
                context["change_username_form"] = ChangeUsernameWithAliasForm(
                    instance=person
                )
            else:
                context["change_username_form"] = ChangeUsernameForm(instance=person)

        if self.request.user.has_perm("people.anonymize_person_in_systems"):
            context["show_anonymize_delete"] = True
            context["anonymize_person_form"] = AnonymizePersonForm(instance=person)

        if self.request.user.has_perm("people.delete_person_from_systems"):
            context["show_anonymize_delete"] = True
            context["delete_person_form"] = DeletePersonForm(instance=person)

        if context.get("show_anonymize_delete", False):
            checks = pre_anonymize_and_delete_checks(person)
            context["pre_anonymize_and_delete_checks"] = checks
            context["can_be_anonymized"] = all(map(itemgetter("anonymize"), checks))
            context["can_be_deleted"] = all(map(itemgetter("delete"), checks))

        return context

    def post(self, request, *args, **kwargs):
        person = self.get_object()

        if "_create_verification" in request.POST:
            return self._create_verification(request, person)

        if "_create_supporter_application" in request.POST:
            return self._create_supporter_application(request, person)

        if "_create_membership_application" in request.POST:
            return self._create_membership_application(request, person)

        if "_transfer" in request.POST:
            return self._transfer(request, person)

        if "_begin_guest_membership" in request.POST:
            return self._begin_guest_membership(request, person)

        if "_change_username" in request.POST:
            return self._change_username(request, person)

        if "_change_username_with_alias" in request.POST:
            return self._change_username(request, person, with_alias=True)

        if "_anonymize_person" in request.POST:
            return self._anonymize_person(request, person)

        if "_delete_person" in request.POST:
            return self._delete_person(request, person)

        if "_reactivate_person" in request.POST:
            return self._reactivate_person(request, person)

        raise NotImplementedError()

    def _create_verification(self, request, person):
        VerificationApplication.create(person, request.user, "vytvořena v Chobotnici")
        messages.success(
            request, f"Žádost ověření totožnosti osoby {person} byla vytvořena."
        )
        return redirect("admin:applications_verificationapplication_changelist")

    def _create_supporter_application(self, request, person):
        try:
            SupporterApplication.create(person, request.user, "vytvořena v Chobotnici")
        except Exception as exc:
            messages.error(request, exc)
            return redirect("admin:person_actions", pk=person.id)

        messages.success(request, f"Žádost stát se RegP osoby {person} byla vytvořena.")
        return redirect("admin:applications_supporterapplication_changelist")

    def _create_membership_application(self, request, person):
        try:
            MembershipApplication.create(person, request.user, "vytvořena v Chobotnici")
        except Exception as exc:
            messages.error(request, exc)
            return redirect("admin:person_actions", pk=person.id)

        messages.success(
            request, f"Žádost stát se členem osoby {person} byla vytvořena."
        )
        return redirect("admin:applications_membershipapplication_changelist")

    def _transfer(self, request, person):
        if (
            self.request.user.has_perm("people.transfer_person")
            or self.request.user.has_perm("people.transfer_person_limited")
            and person.status == Person.Status.PERSON
        ):
            form = PersonTransferForm(request.POST)
            if form.is_valid():
                if form.cleaned_data["home_team"] == person.home_team:
                    messages.error(request, "Nelze přesunout do stejného sdružení.")
                    return redirect("admin:person_actions", pk=person.id)
                transfer_person(person, form.cleaned_data["home_team"], request.user)
                messages.success(
                    request, f"Domácí sdružení osoby {person} bylo změněno."
                )
                return redirect("admin:people_person_change", object_id=person.id)
        messages.error(request, "Neplatná akce!")
        return redirect("admin:person_actions", pk=person.id)

    def _begin_guest_membership(self, request, person):
        if (
            person.is_member_like
            and not person.is_guest_member
            and request.user.has_perm("people.manage_guest_membership")
        ):
            form = GuestMembershipForm(request.POST)
            if form.is_valid():
                guest_team = form.cleaned_data["guest_team"]

                if guest_team == person.home_team:
                    messages.error(
                        request, "Nelze hostovat ve vlastním domácím sdružení."
                    )
                    return redirect("admin:person_actions", pk=person.id)

                if guest_team == person.region:
                    messages.error(
                        request, "Nelze hostovat ve vlastním krajském sdružení."
                    )
                    return redirect("admin:person_actions", pk=person.id)

                person.guest_team = guest_team
                person.save()
                PersonEvent.objects.create(
                    event=PersonEvent.Event.GUEST_MEMBERSHIP_BEGIN,
                    person=person,
                    date=form.cleaned_data["started_at"],
                    note=form.cleaned_data["note"],
                    is_auto=False,
                    set_by=request.user,
                )
                messages.success(
                    request,
                    f"Hostování osoby {person} ve sdružení {guest_team} bylo zahájeno.",
                )
                return redirect("admin:people_person_change", object_id=person.id)

    def _change_username(self, request, person, with_alias=False):
        if self.request.user.has_perm("people.change_person_username"):
            old_username = person.username

            if with_alias:
                form = ChangeUsernameWithAliasForm(request.POST, instance=person)
            else:
                form = ChangeUsernameForm(request.POST, instance=person)

            if form.is_valid():
                username = form.cleaned_data["new_username"]
                if username == old_username:
                    msg = "Nové uživatelské jméno je stejné jako původní."
                    messages.error(request, msg)
                    return redirect("admin:person_actions", pk=person.id)

                if (
                    Person.objects.exclude(id=person.id)
                    .filter(username_clean=username.lower())
                    .exists()
                ):
                    msg = (
                        f'Uživatelské jméno "{username}" je obsazeno jiným uživatelem.'
                    )
                    messages.error(request, msg)
                    return redirect("admin:person_actions", pk=person.id)

                if UsernameLock.objects.filter(
                    username_clean=username.lower()
                ).exists():
                    msg = f'Uživatelské jméno "{username}" je obsazeno.'
                    messages.error(request, msg)
                    return redirect("admin:person_actions", pk=person.id)

                # TODO remove after full sync of people data
                if not keycloak_api.is_username_available(username, person.keycloak_id):
                    msg = f'Uživatelské jméno "{username}" je obsazeno v Keycloaku.'
                    messages.error(request, msg)
                    return redirect("admin:person_actions", pk=person.id)

                # TODO remove after full sync of people data
                if not forum_db.is_username_available(username, person.forum_id):
                    msg = f'Uživatelské jméno "{username}" je obsazeno ve Fóru.'
                    messages.error(request, msg)
                    return redirect("admin:person_actions", pk=person.id)

                email_account = person.get_pirate_email_account()

                change_username(
                    person,
                    username,
                    request.user,
                    form.cleaned_data["history_change_reason"],
                )

                username_lock = None
                if form.cleaned_data["lock_old_username"]:
                    username_lock = UsernameLock.objects.create(
                        username=old_username,
                        person=person,
                        note="Vytvořeno při změně username v akcích osoby.",
                    )

                if email_account:
                    email_account.email = make_pirate_email(person)
                    email_account._change_reason = "změna username"
                    email_account.save()

                if form.cleaned_data.get("create_alias", False):
                    acc = EmailAccount.objects.create(
                        email=make_pirate_email(username=old_username),
                        type=EmailAccount.Type.ALIAS,
                        person=person,
                        has_smtp=False,
                        note="Alias vytvořený při změně username osoby.",
                    )

                    if username_lock:
                        username_lock.email_account = acc
                        username_lock.save()

                if form.cleaned_data["send_notification"]:
                    send_username_changed_email(person, old_username)

                msg = f"Uživatelské jméno osoby {person} bylo změněno."
                messages.success(request, msg)
                return redirect("admin:people_person_change", object_id=person.id)

        messages.error(request, "Neplatná akce!")
        return redirect("admin:person_actions", pk=person.id)

    def _anonymize_person(self, request, person):
        if self.request.user.has_perm("people.anonymize_person_in_systems"):
            form = AnonymizePersonForm(request.POST, instance=person)
            if form.is_valid():
                msg = f"Osoba {person} byly anonymizována."

                anonymize_person(
                    person, request.user, form.cleaned_data["history_change_reason"]
                )

                messages.success(request, msg)
                return redirect("admin:people_person_change", object_id=person.id)

        messages.error(request, "Neplatná akce!")
        return redirect("admin:person_actions", pk=person.id)

    def _delete_person(self, request, person):
        if self.request.user.has_perm("people.delete_person_from_systems"):
            form = DeletePersonForm(request.POST, instance=person)
            if form.is_valid():
                msg = f"Osoba {person} byly smazána."

                delete_person(
                    person, request.user, form.cleaned_data["history_change_reason"]
                )

                messages.success(request, msg)
                return redirect("admin:people_person_changelist")

        messages.error(request, "Neplatná akce!")
        return redirect("admin:person_actions", pk=person.id)

    def _reactivate_person(self, request, person):
        if self.request.user.has_perm("people.deactivate_person"):
            form = PersonReactivateForm(request.POST, instance=person)
            if form.is_valid():
                msg = f"Osoba {person} byly aktivována."

                reactivate_person(
                    person, request.user, form.cleaned_data["history_change_reason"]
                )

                messages.success(request, msg)
                return redirect("admin:people_person_change", object_id=person.id)

        messages.error(request, "Neplatná akce!")
        return redirect("admin:person_actions", pk=person.id)


class PersonApplicationsView(SingleObjectMixin, TemplateView):
    template_name = "admin/person_applications.html"
    model = Person

    def get(self, request, *args, **kwargs):
        self.object = self.get_object()
        return super().get(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update(self.kwargs["admin_site"].each_context(self.request))
        context["title"] = "osoba: žádosti"
        context["person"] = self.object

        applications = list(
            self.object.membershipapplication_set.all().select_related("team")
        )
        applications += list(
            self.object.supporterapplication_set.all().select_related("team")
        )
        applications += list(
            self.object.verificationapplication_set.all().select_related("team")
        )
        applications.sort(key=lambda a: a.created_at)

        for app in applications:
            app.verbose_name = app._meta.verbose_name

        context["applications"] = applications
        return context


class SystemTagAutocomplete(autocomplete.Select2QuerySetView):
    def get_queryset(self):
        qs = SystemTag.objects.all()
        if self.q:
            qs = qs.filter(name__istartswith=self.q)
        return qs


class ProblemTagAutocomplete(autocomplete.Select2QuerySetView):
    def get_queryset(self):
        qs = ProblemTag.objects.all()
        if self.q:
            qs = qs.filter(name__istartswith=self.q)
        return qs


class NalodeniTagAutocomplete(autocomplete.Select2QuerySetView):
    def get_queryset(self):
        qs = NalodeniTag.objects.all()
        if self.q:
            qs = qs.filter(name__istartswith=self.q)
        return qs


class PersonWithTeamAutocomplete(autocomplete.Select2QuerySetView):
    def get_queryset(self):
        qs = Person.objects.all().select_related("home_team__region")

        if self.forwarded.get("exclude_dead", False):
            qs = qs.exclude(status=Person.Status.DEAD)

        if self.forwarded.get("limit_people", False):
            gconfig = self.request.user.get_active_group_config()

            if gconfig.limit_view_by_region(Person):
                qs = qs.filter(region__in=self.request.user.get_active_regions())

            if gconfig.limit_view_by_district(Person):
                qs = qs.filter(district__in=self.request.user.get_active_districts())

        if self.q:
            qs = qs.search(self.q)

        return qs

    def get_result_label(self, item):
        team_name = item.home_team_full_name() if item.home_team else "bez zařazení"
        return format_html(
            '{} <span class="text-quiet">&nbsp;|&nbsp; {}</span>',
            item.name_with_status_mark(),
            team_name,
        )


class PersonExtendedAutocomplete(autocomplete.Select2QuerySetView):
    def get_queryset(self):
        qs = Person.objects.all().select_related("home_team__region")
        if self.q:
            qs = qs.search(self.q)
        return qs

    def get_result_label(self, item):
        team_name = item.home_team_full_name() if item.home_team else "bez zařazení"
        return format_html(
            '{} <span class="text-quiet">&nbsp;|&nbsp; VS {} &nbsp;|&nbsp; {}</span>',
            item.name_with_status_mark(),
            item.forum_id,
            team_name,
        )


class PersonForMesagingAutocomplete(autocomplete.Select2QuerySetView):
    def get_queryset(self):
        qs = (
            Person.objects.active()
            .filter(contact_by_koks=True)
            .select_related("home_team__region")
        )

        gconfig = self.request.user.get_active_group_config()

        if gconfig.limit_messaging_by_region(Person):
            qs = qs.filter(region__in=self.request.user.get_active_regions())

        if gconfig.limit_messaging_by_district(Person):
            qs = qs.filter(district__in=self.request.user.get_active_districts())

        if self.q:
            qs = qs.search(self.q)

        return qs

    def get_result_label(self, item):
        team_name = item.home_team_full_name() if item.home_team else "bez zařazení"
        return format_html(
            '{} <span class="text-quiet">&nbsp;|&nbsp; {}</span>',
            item.name_with_status_mark(),
            team_name,
        )


class PersonFullHistoryView(SingleObjectMixin, TemplateView):
    template_name = "admin/person_full_history.html"
    model = Person

    APPLICATION = "žádost"
    EVENT = "událost osoby"
    NOTIFICATION = "notifikace"
    TEAM_MEMBERSHIP = "členství v týmu"
    NOTE = "datovaná poznámka"
    YEAR_BREAK = "zalomení roku"
    TAGS = "tagy"
    SORT_WEIGHT = [
        TAGS,
        APPLICATION,
        EVENT,
        TEAM_MEMBERSHIP,
        NOTIFICATION,
        NOTE,
        YEAR_BREAK,
    ]

    def get(self, request, *args, **kwargs):
        self.object = self.get_object()
        return super().get(request, *args, **kwargs)

    def person_events(self):
        for e in self.object.personevent_set.all():
            yield (e.date, self.EVENT, e.get_event_display(), e.note, change_url(e))

    def applications(self, model, title):
        last_status = None
        for app in model.history.filter(person=self.object):
            if app.status == last_status:
                continue
            last_status = app.status
            yield (
                app.changed_at.date(),
                self.APPLICATION,
                f"{title} - {app.get_status_display()}",
                app.team.full_name_links(),
                change_url(app, model._meta),
            )

    def notifications(self):
        for n in self.object.notification_set.all():
            yield (
                n.created_at.date(),
                self.NOTIFICATION,
                n.get_type_display(),
                n.subject,
                change_url(n),
            )

    def team_memberships(self):
        for tm in self.object.teammembership_set.all():
            if tm.started_at:
                yield (
                    tm.started_at,
                    self.TEAM_MEMBERSHIP,
                    f"začátek - {tm.get_role_display()}",
                    tm.team.change_link(),
                    change_url(tm),
                )
            if tm.ended_at:
                yield (
                    tm.ended_at,
                    self.TEAM_MEMBERSHIP,
                    f"konec - {tm.get_role_display()}",
                    tm.team.change_link(),
                    change_url(tm),
                )

    def dated_notes(self):
        for n in self.object.datednote_set.all():
            yield (
                n.date,
                self.NOTE,
                n.author_info(),
                n.text_html(),
                change_url(n),
            )

    def tags_log(self):
        for l in self.object.persontagslog_set.all():
            tags = " ".join(
                sorted(
                    format_html(
                        "<span class='full-history__tag-{}'>{}</span>",
                        l.event,
                        t["name"],
                    )
                    for t in l.get_tags()
                )
            )
            yield (
                l.created_at.date(),
                self.TAGS,
                l.user_info(),
                mark_safe(tags),
                None,
            )

    def item_sorter(self, obj):
        return (obj[0], self.SORT_WEIGHT.index(obj[1]))

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update(self.kwargs["admin_site"].each_context(self.request))
        context["title"] = "osoba: transakční historie"

        items = list(
            chain(
                self.applications(VerificationApplication, "ověření totožnosti"),
                self.applications(SupporterApplication, "stát se příznivcem"),
                self.applications(MembershipApplication, "stát se členem"),
                self.person_events(),
                self.notifications(),
                self.team_memberships(),
                self.dated_notes(),
                self.tags_log(),
            )
        )

        years = {item[0].year for item in items} - {date.today().year}
        items += [
            (date(year, 12, 31), self.YEAR_BREAK, None, None, None) for year in years
        ]

        items.sort(key=self.item_sorter, reverse=True)

        context["items"] = items
        context["item_types"] = [
            self.TEAM_MEMBERSHIP,
            self.NOTE,
            self.NOTIFICATION,
            self.TAGS,
            self.EVENT,
            self.APPLICATION,
        ]
        context["year_break"] = self.YEAR_BREAK
        return context
