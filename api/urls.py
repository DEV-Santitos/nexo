from django.urls import include, path
from rest_framework.routers import DefaultRouter
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

from . import views

router = DefaultRouter()
router.register("proyectos", views.ProjectViewSet, basename="api-project")
router.register("retos", views.ChallengeViewSet, basename="api-challenge")

urlpatterns = [
    path("token/", TokenObtainPairView.as_view(), name="token_obtain_pair"),
    path("token/refresh/", TokenRefreshView.as_view(), name="token_refresh"),
    path("yo/", views.me, name="api-me"),
    path("", include(router.urls)),
]
