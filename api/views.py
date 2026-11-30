from django.db.models import Q
from rest_framework import permissions, viewsets
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response

from challenges.models import Challenge
from projects.models import Project
from subscriptions.utils import has_premium

from .serializers import ChallengeSerializer, ProjectSerializer


class ProjectViewSet(viewsets.ReadOnlyModelViewSet):
    """GET /api/proyectos/?q=django&status=prototipo"""

    serializer_class = ProjectSerializer

    def get_queryset(self):
        qs = Project.objects.filter(is_published=True).select_related(
            "category", "owner__student_profile__institution", "owner__student_profile__career"
        ).prefetch_related("stages")
        q = self.request.query_params.get("q")
        if q:
            qs = qs.filter(Q(title__icontains=q) | Q(summary__icontains=q) | Q(technologies__icontains=q))
        status = self.request.query_params.get("status")
        if status:
            qs = qs.filter(status=status)
        return qs


class ChallengeViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = ChallengeSerializer
    queryset = Challenge.objects.filter(status="open").select_related("company__company_profile")


@api_view(["GET"])
@permission_classes([permissions.IsAuthenticated])
def me(request):
    u = request.user
    return Response({"email": u.email, "role": u.role, "name": u.display_name, "premium": has_premium(u)})
