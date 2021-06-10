from django.shortcuts import redirect
from django.urls import reverse
from django.views.generic import DetailView, RedirectView, TemplateView

from organization.models import Team, TeamMembership
from people.models import Person
from profiles.models import Profile


class HomeView(TemplateView):
    template_name = "directory/home.html"


class AreaIndexView(TemplateView):
    template_name = "directory/area_index.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        regions = Team.objects.live().filter(type=Team.KS)
        districts = Team.objects.live().filter(type=Team.MS)
        for region in regions:
            region.districts = [d for d in districts if d.parent_id == region.id]

        context["regions"] = regions
        return context


class AreaDetailView(DetailView):
    model = Team

    def get_template_names(self):
        if self.object.type == Team.KS:
            return ["directory/area_detail_region.html"]
        return ["directory/area_detail_district.html"]

    def set_region_context(self, context):
        context["districts"] = self.object.children.live().filter(type=Team.MS)

        leaders = TeamMembership.objects.filter(
            team__type=Team.PKS, team__parent__parent=self.object
        ).select_related("person")
        context["leaders"] = TeamMembership.sort_members(leaders)

        context["members"] = Person.objects.filter(
            teammembership__team=self.object.children.get(type=Team.KF),
            status=Person.MEMBER,
        )

        context["suspended_members"] = Person.objects.filter(
            teammembership__team=self.object.children.get(type=Team.KF),
            status=Person.SUSPENDED_MEMBER,
        )

        context["supporters"] = Person.objects.filter(
            teammembership__team=self.object.children.get(type=Team.KS_REGP)
        )

    def set_district_context(self, context):
        leaders = TeamMembership.objects.filter(
            team__type=Team.PMS, team__parent__parent=self.object
        ).select_related("person")
        context["leaders"] = TeamMembership.sort_members(leaders)

        context["members"] = Person.objects.filter(
            teammembership__team=self.object.children.get(type=Team.MF),
            status=Person.MEMBER,
        )

        context["suspended_members"] = Person.objects.filter(
            teammembership__team=self.object.children.get(type=Team.MF),
            status=Person.SUSPENDED_MEMBER,
        )

        context["supporters"] = Person.objects.filter(
            teammembership__team=self.object.children.get(type=Team.MS_REGP)
        )

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        if self.object.type == Team.KS:
            self.set_region_context(context)
        elif self.object.type == Team.MS:
            self.set_district_context(context)
        return context

    def get(self, request, *args, **kwargs):
        response = super().get(request, *args, **kwargs)
        if self.object.type not in [Team.KS, Team.MS]:
            return redirect("directory:area_index")
        return response


class PersonDetailView(DetailView):
    model = Person
    template_name = "directory/person_detail.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["profiles"] = self.object.profile_set.all()
        return context

    def get(self, request, *args, **kwargs):
        response = super().get(request, *args, **kwargs)
        if not self.object.is_visible_in_directory:
            return redirect("directory:home")
        return response


class ProfileDetailView(DetailView):
    model = Profile
    template_name = "directory/profile_detail.html"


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
