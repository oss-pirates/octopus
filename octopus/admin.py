from functools import partial

from django.conf import settings
from django.contrib.admin import AdminSite
from django.urls import path
from django.views.generic.base import RedirectView

from applications.views import (
    ApplicationDeactivateView,
    ApplicationReactivateView,
    MembershipApplicationConfirmView,
    MembershipApplicationPdfView,
    MembershipApplicationProcessView,
    MembershipApplicationRejectView,
    SupporterApplicationProcessView,
    SupporterApplicationRejectView,
    VerificationApplicationProcessView,
)
from comments.views import CommentAuthorAutocomplete, DatedNoteAuthorAutocomplete
from elections.views import (
    AffiliationAutocomplete,
    CandidateDeclarationPdfView,
    CandidatesListAutocomplete,
    CandidatesListPdfView,
    CandidatesListPrintView,
    ElectionAutocomplete,
    NominatedByAutocomplete,
)
from emails.views import EmailAccountAutocomplete, ResetEmailAccountPasswordView
from messaging.views import (
    AddRecipientsToMessageView,
    MessageCancelSendView,
    MessagePersonRecipientAutocomplete,
    MessageSendView,
    MessageTemplateUserAutocomplete,
    MessageUserAutocomplete,
    VotingMessageCancelSendView,
    VotingMessageSendView,
)
from organization.views import (
    GroupAutocomplete,
    GroupConfigAutocomplete,
    GroupForMessagingAutocomplete,
    RegionsAndDistrictsAutocomplete,
    TeamForMessagingAutocomplete,
    TeamHasEditableMembersAutocomplete,
    TeamMembershipRoleAutocomplete,
    TeamSubtypesAutocomplete,
    TeamWithParentAdminedAutocomplete,
    TeamWithParentAutocomplete,
)
from payments.views import (
    PaymentIgnoreView,
    PaymentPairingView,
    PaymentReturnView,
    PaymentUnpairingView,
)
from people.views import (
    NalodeniTagAutocomplete,
    PersonActionsView,
    PersonApplicationsView,
    PersonExtendedAutocomplete,
    PersonForMesagingAutocomplete,
    PersonFullHistoryView,
    PersonWithTeamAutocomplete,
    ProblemTagAutocomplete,
    SkillTagAutocomplete,
    SystemTagAutocomplete,
)
from stats.views import (
    StatsApplicationsKoKSView,
    StatsApplicationsPOSView,
    StatsApplicationsVerificationsView,
    StatsMainView,
    StatsPersonEventsView,
)
from sync.views import ZulipChannelsAutocomplete
from users.config import GROUP_NAME_KOKS

from .home import (
    applications_overview,
    display_names_for_approval,
    new_registrations,
    payments_to_process,
    recent_consents_changes,
)
from .models import News
from .views import HelpView, UserAuthGroupChangeView


def apps_sort(priority_list, app):
    try:
        return (priority_list.index(app["app_label"]), app["app_label"])
    except ValueError:
        return (len(priority_list), app["app_label"])


def models_sort(priority_list, model):
    try:
        return (priority_list.index(model["object_name"]), model["name"])
    except ValueError:
        return (len(priority_list), model["name"])


class OctopusAdminSite(AdminSite):
    site_header = "Chobotnice"
    site_title = "Chobotnice"
    site_url = None
    index_title = "Vítejte v Chobotnici"
    final_catch_all_view = False

    def get_app_list(self, request, app_label=None):
        app_list = super().get_app_list(request, app_label)
        # jen trochu přehážeme pořadí aplikací a modelů na úvodní stránce adminu
        app_list.sort(key=partial(apps_sort, settings.OCTOPUS_APPS_ORDER))
        for app in app_list:
            if app["app_label"] in settings.OCTOPUS_APP_MODELS_ORDER:
                priority_list = settings.OCTOPUS_APP_MODELS_ORDER[app["app_label"]]
                app["models"].sort(key=partial(models_sort, priority_list))
        return app_list

    def index(self, request, extra_context=None):
        extra_context = extra_context or {}

        extra_context["news"] = News.objects.filter(show_on_dashboard=True)

        if request.user.has_perm("payments.can_pair_payments"):
            extra_context["show_payments_to_process"] = True
            extra_context["payments_to_process"] = payments_to_process()

        if request.user.has_perm("people.approve_display_name"):
            extra_context["show_display_names_for_approval"] = True
            extra_context["display_names_for_approval"] = display_names_for_approval()

        # Check only for process_verification because not everybody has also
        # persmissions for processing other applications but we want to show them.
        if request.user.has_perm("applications.process_verification"):
            extra_context["show_applications"] = True
            extra_context["applications"] = applications_overview(request.user)

        gconfig = request.user.get_active_group_config()

        if gconfig.name == GROUP_NAME_KOKS:
            regions = request.user.get_active_regions()

            extra_context["show_new_registrations"] = True
            extra_context["new_registrations"] = new_registrations(regions)

            extra_context["show_recent_consents_changes"] = True
            extra_context["recent_consents_changes"] = recent_consents_changes(regions)

        return super().index(request, extra_context)

    def make_url(self, url, view_class, name, params=None):
        if params:
            params["admin_site"] = self
        else:
            params = {"admin_site": self}
        return path(url, self.admin_view(view_class.as_view()), params, name=name)

    @staticmethod
    def make_redirect(url, pattern_name):
        return path(
            url,
            RedirectView.as_view(pattern_name=f"admin:{pattern_name}"),
        )

    def get_urls(self):
        urls = [
            ###################################################################
            # octopus
            ###################################################################
            self.make_url(
                "user_group_change/<int:id>/",
                UserAuthGroupChangeView,
                "user_group_change",
            ),
            self.make_url("help/", HelpView, "help"),
            ###################################################################
            # applications
            ###################################################################
            self.make_url(
                "applications/verificationapplication/<int:id>/process/",
                VerificationApplicationProcessView,
                "verification_process",
            ),
            self.make_url(
                "applications/verificationapplication/<int:id>/deactivate/",
                ApplicationDeactivateView,
                "verification_deactivate",
                {"application_type": "verification"},
            ),
            self.make_url(
                "applications/verificationapplication/<int:id>/reactivate/",
                ApplicationReactivateView,
                "verification_reactivate",
                {"application_type": "verification"},
            ),
            self.make_url(
                "applications/supporterapplication/<int:id>/process/",
                SupporterApplicationProcessView,
                "supporter_application_process",
            ),
            self.make_url(
                "applications/supporterapplication/<int:id>/reject/",
                SupporterApplicationRejectView,
                "supporter_application_reject",
            ),
            self.make_url(
                "applications/supporterapplication/<int:id>/deactivate/",
                ApplicationDeactivateView,
                "supporter_application_deactivate",
                {"application_type": "supporter"},
            ),
            self.make_url(
                "applications/supporterapplication/<int:id>/reactivate/",
                ApplicationReactivateView,
                "supporter_application_reactivate",
                {"application_type": "supporter"},
            ),
            self.make_url(
                "applications/membershipapplication/<int:id>/process/",
                MembershipApplicationProcessView,
                "membership_application_process",
            ),
            self.make_url(
                "applications/membershipapplication/<int:id>/confirm/",
                MembershipApplicationConfirmView,
                "membership_application_confirm",
            ),
            self.make_url(
                "applications/membershipapplication/<int:id>/reject/",
                MembershipApplicationRejectView,
                "membership_application_reject",
            ),
            self.make_url(
                "applications/membershipapplication/<int:id>/export_pdf/",
                MembershipApplicationPdfView,
                "membership_application_pdf",
            ),
            self.make_url(
                "applications/membershipapplication/<int:id>/deactivate/",
                ApplicationDeactivateView,
                "membership_application_deactivate",
                {"application_type": "membership"},
            ),
            self.make_url(
                "applications/membershipapplication/<int:id>/reactivate/",
                ApplicationReactivateView,
                "membership_application_reactivate",
                {"application_type": "membership"},
            ),
            ###################################################################
            # people
            ###################################################################
            self.make_url(
                "people/person/<int:pk>/actions/", PersonActionsView, "person_actions"
            ),
            self.make_url(
                "people/person/<int:pk>/full_history/",
                PersonFullHistoryView,
                "person_full_history",
            ),
            self.make_url(
                "people/person/<int:pk>/applications/",
                PersonApplicationsView,
                "person_applications",
            ),
            self.make_url(
                "_tags/person_system_tags/", SystemTagAutocomplete, "person_system_tags"
            ),
            self.make_url(
                "_tags/person_problem_tags/",
                ProblemTagAutocomplete,
                "person_problem_tags",
            ),
            self.make_url(
                "_tags/person_nalodeni_tags/",
                NalodeniTagAutocomplete,
                "person_nalodeni_tags",
            ),
            self.make_url(
                "_tags/person_skill_tags/", SkillTagAutocomplete, "person_skill_tags"
            ),
            self.make_url(
                "_autocomplete/person_with_team/",
                PersonWithTeamAutocomplete,
                "person_with_team_autocomplete",
            ),
            self.make_url(
                "_autocomplete/person_extended/",
                PersonExtendedAutocomplete,
                "person_extended_autocomplete",
            ),
            self.make_url(
                "_autocomplete/person_for_messaging/",
                PersonForMesagingAutocomplete,
                "person_for_messaging_autocomplete",
            ),
            ###################################################################
            # payments
            ###################################################################
            self.make_url(
                "payments/payment/<int:id>/pairing/",
                PaymentPairingView,
                "payment_pairing",
            ),
            self.make_url(
                "payments/payment/<int:id>/return/", PaymentReturnView, "payment_return"
            ),
            self.make_url(
                "payments/payment/<int:id>/ignore/", PaymentIgnoreView, "payment_ignore"
            ),
            self.make_url(
                "payments/payment/<int:id>/unpair/",
                PaymentUnpairingView,
                "payment_unpairing",
            ),
            ###################################################################
            # elections
            ###################################################################
            self.make_url(
                "candidate_declaration_pdf/empty/",
                CandidateDeclarationPdfView,
                "candidate_declaration_pdf",
                {"empty": True},
            ),
            self.make_url(
                "candidate_declaration_pdf/<int:id>/",
                CandidateDeclarationPdfView,
                "candidate_declaration_pdf",
            ),
            self.make_url(
                "_autocomplete/election/", ElectionAutocomplete, "election_autocomplete"
            ),
            self.make_url(
                "_autocomplete/candidates_list/",
                CandidatesListAutocomplete,
                "candidates_list_autocomplete",
            ),
            self.make_url(
                "elections/candidateslist/<int:pk>/print/",
                CandidatesListPrintView,
                "candidates_list_print",
            ),
            self.make_url(
                "elections/candidateslist/<int:pk>/pdf/",
                CandidatesListPdfView,
                "candidates_list_pdf",
            ),
            self.make_url(
                "_autocomplete/nominated_by/",
                NominatedByAutocomplete,
                "nominated_by_autocomplete",
            ),
            self.make_url(
                "_autocomplete/affiliation/",
                AffiliationAutocomplete,
                "affiliation_autocomplete",
            ),
            ###################################################################
            # organization
            ###################################################################
            self.make_url(
                "_autocomplete/team_with_parent/",
                TeamWithParentAutocomplete,
                "team_with_parent_autocomplete",
            ),
            self.make_url(
                "_autocomplete/team_with_parent_admined/",
                TeamWithParentAdminedAutocomplete,
                "team_with_parent_admined_autocomplete",
            ),
            self.make_url(
                "_autocomplete/team_has_editable_members/",
                TeamHasEditableMembersAutocomplete,
                "team_has_editable_members_autocomplete",
            ),
            self.make_url(
                "_autocomplete/team_for_messaging/",
                TeamForMessagingAutocomplete,
                "team_for_messaging_autocomplete",
            ),
            self.make_url(
                "_autocomplete/regions_and_districts/",
                RegionsAndDistrictsAutocomplete,
                "regions_and_districts_autocomplete",
            ),
            self.make_url(
                "_autocomplete/team_subtypes/",
                TeamSubtypesAutocomplete,
                "team_subtypes_autocomplete",
            ),
            self.make_url(
                "_autocomplete/team_membership_role/",
                TeamMembershipRoleAutocomplete,
                "team_membership_role_autocomplete",
            ),
            self.make_url(
                "_autocomplete/group/", GroupAutocomplete, "group_autocomplete"
            ),
            self.make_url(
                "_autocomplete/group_for_messaging/",
                GroupForMessagingAutocomplete,
                "group_for_messaging_autocomplete",
            ),
            self.make_url(
                "_autocomplete/group_config/",
                GroupConfigAutocomplete,
                "group_config_autocomplete",
            ),
            ###################################################################
            # comments
            ###################################################################
            self.make_url(
                "_autocomplete/comment_author/",
                CommentAuthorAutocomplete,
                "comment_author_autocomplete",
            ),
            self.make_url(
                "_autocomplete/date_note_author/",
                DatedNoteAuthorAutocomplete,
                "dated_note_author_autocomplete",
            ),
            ###################################################################
            # emails
            ###################################################################
            self.make_url(
                "emails/emailaccount/<int:id>/smtp_reset/",
                ResetEmailAccountPasswordView,
                "reset_email_account_password",
            ),
            self.make_url(
                "_autocomplete/email_account/",
                EmailAccountAutocomplete,
                "email_account_autocomplete",
            ),
            ###################################################################
            # messaging
            ###################################################################
            self.make_url(
                "messaging/message/<int:pk>/send/",
                MessageSendView,
                "messaging_message_send",
            ),
            self.make_url(
                "messaging/message/<int:pk>/cancel_send/",
                MessageCancelSendView,
                "messaging_message_cancel_send",
            ),
            self.make_url(
                "messaging/votingmessage/<int:pk>/send/",
                VotingMessageSendView,
                "messaging_votingmessage_send",
            ),
            self.make_url(
                "messaging/votingmessage/<int:pk>/cancel_send/",
                VotingMessageCancelSendView,
                "messaging_votingmessage_cancel_send",
            ),
            self.make_url(
                "_autocomplete/message_user/",
                MessageUserAutocomplete,
                "message_user_autocomplete",
            ),
            self.make_url(
                "_autocomplete/message_template_user/",
                MessageTemplateUserAutocomplete,
                "message_template_user_autocomplete",
            ),
            self.make_url(
                "_autocomplete/message_person_recipient/",
                MessagePersonRecipientAutocomplete,
                "message_person_recipient_autocomplete",
            ),
            self.make_url(
                "messaging/add_recipients_to_message/",
                AddRecipientsToMessageView,
                "add_recipients_to_message",
            ),
            ###################################################################
            # sync
            ###################################################################
            self.make_url(
                "_autocomplete/zulip_channels/",
                ZulipChannelsAutocomplete,
                "zulip_channels_autocomplete",
            ),
            ###################################################################
            # stats
            ###################################################################
            self.make_url("stats/", StatsMainView, "stats_main"),
            self.make_url(
                "stats/applications_koks/",
                StatsApplicationsKoKSView,
                "stats_applications_koks",
            ),
            self.make_url(
                "stats/applications_pos/",
                StatsApplicationsPOSView,
                "stats_applications_pos",
            ),
            self.make_url(
                "stats/applications_verifications/",
                StatsApplicationsVerificationsView,
                "stats_applications_verifications",
            ),
            self.make_url(
                "stats/person_events/", StatsPersonEventsView, "stats_person_events"
            ),
            ###################################################################
            # redirects from old url patterns
            ###################################################################
            self.make_redirect(
                "verification_process/<int:id>/", "verification_process"
            ),
            self.make_redirect(
                "supporter_application_process/<int:id>/",
                "supporter_application_process",
            ),
            self.make_redirect(
                "membership_application_process/<int:id>/",
                "membership_application_process",
            ),
            self.make_redirect(
                "membership_application_confirm/<int:id>/",
                "membership_application_confirm",
            ),
            self.make_redirect(
                "membership_application_pdf/<int:id>/", "membership_application_pdf"
            ),
            self.make_redirect("person_actions/<int:pk>/", "person_actions"),
            self.make_redirect("person_applications/<int:pk>/", "person_applications"),
            self.make_redirect("payment_pairing/<int:id>/", "payment_pairing"),
            self.make_redirect("payment_return/<int:id>/", "payment_return"),
            self.make_redirect("payment_ignore/<int:id>/", "payment_ignore"),
        ]
        return urls + super().get_urls()
