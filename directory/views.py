from datetime import date

from django.core.paginator import Paginator
from django.db.models import Subquery
from django.shortcuts import redirect
from django.urls import reverse
from django.views.generic import DetailView, RedirectView, TemplateView

from organization.models import Team, TeamMembership
from people.models import Person
from profiles.models import Profile
from shared.sanitizers import extract_text
from shared.search import search

from .forms import SearchForm
from .utils import VisibilityMixin


class HomeView(TemplateView):
    template_name = "directory/home.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["members_count"] = Person.objects.members().count()
        context["suspended_members_count"] = Person.objects.filter(
            status=Person.Status.SUSPENDED_MEMBER
        ).count()
        context["supporters_count"] = Person.objects.supporters().count()
        context["search_form"] = SearchForm()
        return context


class AreaIndexView(TemplateView):
    template_name = "directory/area_index.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        regions = Team.objects.live().filter(type=Team.Type.KS)
        districts = Team.objects.live().filter(type=Team.Type.MS)
        for region in regions:
            region.districts = [d for d in districts if d.region_id == region.id]

        context["regions"] = regions
        return context


class AreaDetailView(VisibilityMixin, DetailView):
    model = Team

    def get_template_names(self):
        if self.object.type == Team.Type.KS:
            return ["directory/area_detail_region.html"]
        return ["directory/area_detail_district.html"]

    def set_region_context(self, context):
        context["districts"] = self.object.children.live().filter(type=Team.Type.MS)

        context["leaders"] = (
            TeamMembership.objects.active()
            .filter(team__type=Team.Type.PKS, team__region=self.object)
            .exclude(role=TeamMembership.Role.ASSISTANT)
            .select_related("person", "team")
        )

        context["members"] = Person.objects.filter(
            id__in=Subquery(
                TeamMembership.objects.active()
                .filter(
                    team__type=Team.Type.KF,
                    team__region=self.object,
                    person__status=Person.Status.MEMBER,
                )
                .values("person_id")
            )
        )

        context["suspended_members"] = Person.objects.filter(
            id__in=Subquery(
                TeamMembership.objects.active()
                .filter(
                    team__type=Team.Type.KF,
                    team__region=self.object,
                    person__status=Person.Status.SUSPENDED_MEMBER,
                )
                .values("person_id")
            )
        )

        context["supporters"] = Person.objects.filter(
            id__in=Subquery(
                TeamMembership.objects.active()
                .filter(
                    team__type=Team.Type.KS_REGP,
                    team__region=self.object,
                    person__status=Person.Status.SUPPORTER,
                )
                .values("person_id")
            )
        )

        context["suspended_supporters"] = Person.objects.filter(
            id__in=Subquery(
                TeamMembership.objects.active()
                .filter(
                    team__type=Team.Type.KS_REGP,
                    team__region=self.object,
                    person__status=Person.Status.SUSPENDED_SUPPORTER,
                )
                .values("person_id")
            )
        )

        context["koks"] = (
            TeamMembership.objects.active()
            .filter(
                team__type=Team.Type.KOKS,
                team__region=self.object,
            )
            .select_related("person", "team")
        )

    def set_district_context(self, context):
        context["leaders"] = (
            TeamMembership.objects.active()
            .filter(team__type=Team.Type.PMS, team__district=self.object)
            .exclude(role=TeamMembership.Role.ASSISTANT)
            .select_related("person", "team")
        )

        context["members"] = Person.objects.filter(
            id__in=Subquery(
                TeamMembership.objects.active()
                .filter(
                    team__type=Team.Type.MF,
                    team__district=self.object,
                    person__status=Person.Status.MEMBER,
                )
                .values("person_id")
            )
        )

        context["suspended_members"] = Person.objects.filter(
            id__in=Subquery(
                TeamMembership.objects.active()
                .filter(
                    team__type=Team.Type.MF,
                    team__district=self.object,
                    person__status=Person.Status.SUSPENDED_MEMBER,
                )
                .values("person_id")
            )
        )

        context["supporters"] = Person.objects.filter(
            id__in=Subquery(
                TeamMembership.objects.active()
                .filter(
                    team__type=Team.Type.MS_REGP,
                    team__district=self.object,
                    person__status=Person.Status.SUPPORTER,
                )
                .values("person_id")
            )
        )

        context["suspended_supporters"] = Person.objects.filter(
            id__in=Subquery(
                TeamMembership.objects.active()
                .filter(
                    team__type=Team.Type.MS_REGP,
                    team__district=self.object,
                    person__status=Person.Status.SUSPENDED_SUPPORTER,
                )
                .values("person_id")
            )
        )

        context["koks"] = (
            TeamMembership.objects.active()
            .filter(
                team__type=Team.Type.KOKS,
                team__region=self.object.region,
            )
            .select_related("person", "team")
        )

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        if self.object.type == Team.Type.KS:
            self.set_region_context(context)
        elif self.object.type == Team.Type.MS:
            self.set_district_context(context)

        context["leaders_expected_end_at"] = None
        if context["leaders"]:
            expected_ends = [
                l.expected_end_at for l in context["leaders"] if l.expected_end_at
            ]
            if expected_ends:
                end = max(expected_ends)
                context["leaders_expected_end_at"] = end
                context["leaders_expired"] = end < date.today()
            else:
                context["leaders_expected_end_at"] = None
                context["leaders_expired"] = None

        return context

    def get(self, request, *args, **kwargs):
        response = super().get(request, *args, **kwargs)
        if self.object.type not in [Team.Type.KS, Team.Type.MS]:
            return redirect("directory:area_index")
        return response


class PersonDetailView(VisibilityMixin, DetailView):
    model = Person
    template_name = "directory/person_detail.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        political_profile = (
            self.object.profile_set.live().filter(kind=Profile.Kind.POLITICAL).first()
        )
        pirate_profile = (
            self.object.profile_set.live().filter(kind=Profile.Kind.PIRATE).first()
        )
        context["political_profile"] = political_profile
        context["pirate_profile"] = pirate_profile
        context["is_koks"] = (
            self.object.teammembership_set.active()
            .filter(team__type=Team.Type.KOKS)
            .exists()
        )
        return context

    def get(self, request, *args, **kwargs):
        response = super().get(request, *args, **kwargs)
        if not self.object.is_visible_in_directory:
            return redirect("directory:home")
        return response


class ProfileDetailView(DetailView):
    model = Profile
    template_name = "directory/profile_detail.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["show_contacts"] = (
            self.object.email
            or self.object.phone
            or self.object.facebook_url
            or self.object.twitter_url
            or self.object.instagram_url
            or self.object.mastodon_url
            or self.object.youtube_url
            or self.object.web_url
            or self.object.calendar_url
            or self.object.person.has_pseudonym
        )
        return context

    def get(self, request, *args, **kwargs):
        response = super().get(request, *args, **kwargs)
        if self.object.is_deleted:
            return redirect(
                reverse("directory:person_detail", kwargs={"pk": self.object.person.pk})
            )
        return response


class SearchView(TemplateView):
    template_name = "directory/search.html"
    paginate_by = 10
    orphans = 3

    PERSON_SEARCH_FIELDS = (
        "official_last_name",
        "official_first_name",
        "display_last_name",
        "display_first_name",
        "username",
    )

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        query = extract_text(self.request.GET.get("q", ""))
        if query:
            form = SearchForm({"q": query})
        else:
            form = SearchForm()

        try:
            page_num = int(self.request.GET.get("p", 1))
        except ValueError:
            page_num = 1

        people = Person.objects.none()
        teams = Team.objects.none()

        if form.is_valid():
            people = Person.objects.filter(
                status__in=[Person.Status.MEMBER, Person.Status.SUPPORTER]
            )
            people = search(people, form.cleaned_data["q"], self.PERSON_SEARCH_FIELDS)

            if page_num == 1:
                teams = Team.objects.live().filter(
                    type__in=[Team.Type.KS, Team.Type.MS],
                    name__icontains=form.cleaned_data["q"],
                )

        paginator = Paginator(people, self.paginate_by, orphans=self.orphans)

        context["form"] = form
        context["query"] = query
        context["people"] = paginator.get_page(page_num)
        context["teams"] = teams
        return context


class OldInstitutionRedirectView(RedirectView):
    def get_redirect_url(self, *args, **kwargs):
        try:
            team = Team.objects.get(lide_db_id=kwargs["id"])
            return reverse("directory:area_detail", kwargs={"pk": team.pk})
        except Team.DoesNotExist:
            pass
        return reverse("directory:area_index")


class OldPersonRedirectView(RedirectView):
    def get_redirect_url(self, *args, **kwargs):
        try:
            person = Person.objects.get(lide_db_id=kwargs["id"])
            return reverse("directory:person_detail", kwargs={"pk": person.pk})
        except Person.DoesNotExist:
            pass
        return reverse("directory:home")


class OldProfileRedirectView(RedirectView):
    def get_redirect_url(self, *args, **kwargs):
        try:
            profile = Profile.objects.get(lide_db_id=kwargs["id"])
            return reverse("directory:profile_detail", kwargs={"pk": profile.pk})
        except Profile.DoesNotExist:
            pass
        return reverse("directory:home")
