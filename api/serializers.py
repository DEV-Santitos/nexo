from rest_framework import serializers

from challenges.models import Challenge
from projects import permissions as perms
from projects.models import Project


class ProjectSerializer(serializers.ModelSerializer):
    """Devuelve solo lo que el usuario puede ver (mismas reglas que la web)."""

    category = serializers.StringRelatedField()
    author = serializers.CharField(source="owner.display_name")
    institution = serializers.CharField(source="owner.student_profile.institution", default=None)
    career = serializers.CharField(source="owner.student_profile.career", default=None)
    technologies = serializers.ListField(source="technologies_list")
    url = serializers.SerializerMethodField()

    class Meta:
        model = Project
        fields = ["id", "title", "category", "status", "summary", "problem", "objective", "justification",
                  "technologies", "author", "institution", "career", "created_at", "url"]

    def get_url(self, obj):
        request = self.context.get("request")
        return request.build_absolute_uri(obj.get_absolute_url()) if request else obj.get_absolute_url()

    def to_representation(self, obj):
        data = super().to_representation(obj)
        user = self.context["request"].user
        if perms.can_see_technical(user, obj):
            data.update({
                "architecture": obj.architecture,
                "technical_requirements": obj.technical_requirements,
                "impact_metrics": obj.impact_metrics,
                "documentation": obj.documentation,
                "timeline": [
                    {"stage": s.get_kind_display(), "title": s.title, "date": s.date, "description": s.description}
                    for s in obj.stages.all()
                ],
            })
        if perms.can_see_links(user, obj):
            data.update({"repo_url": obj.repo_url, "demo_url": obj.demo_url})
        return data


class ChallengeSerializer(serializers.ModelSerializer):
    company = serializers.CharField(source="company.display_name")
    skills = serializers.ListField(source="skills_list")

    class Meta:
        model = Challenge
        fields = ["id", "title", "company", "modality", "description", "objectives", "skills", "team_size", "deadline", "status"]
