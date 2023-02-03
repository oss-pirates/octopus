from functools import cached_property

from django.shortcuts import redirect

from applications.models import MembershipApplication


class ActiveMembershipApplicationMixin:
    @cached_property
    def active_membership_application(self):
        try:
            return MembershipApplication.objects.get(
                status__in=[
                    MembershipApplication.Status.NEW,
                    MembershipApplication.Status.INACTIVE,
                    MembershipApplication.Status.APPROVED,
                    MembershipApplication.Status.DONE,
                ],
                person=self.request.user.person,
            )
        except MembershipApplication.DoesNotExist:
            return None


class AnonymousRequiredMixin:
    def dispatch(self, request, *args, **kwargs):
        if request.user.is_authenticated:
            return redirect("onboarding:home")
        return super().dispatch(request, *args, **kwargs)
