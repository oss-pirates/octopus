from .applications import (
    ApplicationsView,
    MembershipApplicationPdfView,
    MembershipApplicationView,
    SupporterApplicationView,
)
from .elections import ElectionsView
from .others import HomeView, SystemsView, protected_media_view
from .personal import (
    ConsentsView,
    ContactsView,
    EmailChangeRequestConfirmView,
    EmailChangeRequestResendView,
    MembershipView,
    PersonalDetailsView,
    SkillsAndInterestsView,
    SupporterView,
    payment_image_view,
)
from .profiles import (
    ProfileCreateView,
    ProfileDeleteView,
    ProfilesView,
    ProfileTransferView,
    ProfileUpdateView,
)
from .registration import RegistrationNextView, RegistrationView
