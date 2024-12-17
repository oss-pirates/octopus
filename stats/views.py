from dateutil.relativedelta import relativedelta
from django.utils import timezone
from django.views.generic import TemplateView

from organization.models import Team

from .person_events import get_person_events_stats
from .utils import membership_applications_count, ratio


class StatsMainView(TemplateView):
    template_name = "stats/main.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update(self.kwargs["admin_site"].each_context(self.request))
        context["title"] = "Statistiky"
        return context


class StatsApplicationsKoKSView(TemplateView):
    template_name = "stats/applications_koks.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update(self.kwargs["admin_site"].each_context(self.request))
        context["title"] = "Práce s lidmi KoKS"
        context["data"] = self.get_data()
        return context

    def get_data(self):
        midnight = timezone.now().replace(hour=0, minute=0, second=0)
        week_ago = midnight - relativedelta(days=7)
        two_weeks_ago = midnight - relativedelta(days=14)
        month_ago = midnight - relativedelta(months=1)
        half_year_ago = midnight - relativedelta(months=6)
        year_ago = midnight - relativedelta(years=1)

        data = []
        for team in Team.objects.filter(type=Team.Type.KS):

            ma_week_nn = membership_applications_count(team, True, week_ago)
            ma_week_wn = membership_applications_count(team, False, week_ago)
            ma_two_weeks_nn = membership_applications_count(team, True, two_weeks_ago)
            ma_two_weeks_wn = membership_applications_count(team, False, two_weeks_ago)
            ma_month_nn = membership_applications_count(team, True, month_ago)
            ma_month_wn = membership_applications_count(team, False, month_ago)
            ma_half_year_nn = membership_applications_count(team, True, half_year_ago)
            ma_half_year_wn = membership_applications_count(team, False, half_year_ago)
            ma_year_nn = membership_applications_count(team, True, year_ago)
            ma_year_wn = membership_applications_count(team, False, year_ago)
            ma_all_nn = membership_applications_count(team, True)
            ma_all_wn = membership_applications_count(team, False)

            data.append(
                {
                    "name": team.name,
                    "ma_week_nn": ma_week_nn,
                    "ma_week_wn": ma_week_wn,
                    "ma_week_ratio": ratio(ma_week_nn, ma_week_wn),
                    "ma_two_weeks_nn": ma_two_weeks_nn,
                    "ma_two_weeks_wn": ma_two_weeks_wn,
                    "ma_two_weeks_ratio": ratio(ma_two_weeks_nn, ma_two_weeks_wn),
                    "ma_month_nn": ma_month_nn,
                    "ma_month_wn": ma_month_wn,
                    "ma_month_ratio": ratio(ma_month_nn, ma_month_wn),
                    "ma_half_year_nn": ma_half_year_nn,
                    "ma_half_year_wn": ma_half_year_wn,
                    "ma_half_year_ratio": ratio(ma_half_year_nn, ma_half_year_wn),
                    "ma_year_nn": ma_year_nn,
                    "ma_year_wn": ma_year_wn,
                    "ma_year_ratio": ratio(ma_year_nn, ma_year_wn),
                    "ma_all_nn": ma_all_nn,
                    "ma_all_wn": ma_all_wn,
                    "ma_all_ratio": ratio(ma_all_nn, ma_all_wn),
                }
            )

        return data


class StatsApplicationsPOSView(TemplateView):
    template_name = "stats/applications_pos.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update(self.kwargs["admin_site"].each_context(self.request))
        context["title"] = "Práce s lidmi POS"
        return context


class StatsApplicationsVerificationsView(TemplateView):
    template_name = "stats/applications_verifications.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update(self.kwargs["admin_site"].each_context(self.request))
        context["title"] = "Ověření totožnosti"
        return context


class StatsPersonEventsView(TemplateView):
    template_name = "stats/person_events.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update(self.kwargs["admin_site"].each_context(self.request))
        context["title"] = "Události osob"
        context["headers"], context["data"] = get_person_events_stats()
        return context
