from django.shortcuts import redirect
from django.views.generic import DetailView, TemplateView

from organization.models import Team, TeamMembership
from people.models import Person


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
            teammembership__team=self.object.children.get(type=Team.KF)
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
            teammembership__team=self.object.children.get(type=Team.MF)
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
