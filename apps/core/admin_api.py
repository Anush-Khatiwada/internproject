from django.contrib.auth import get_user_model
from django.shortcuts import get_object_or_404
from rest_framework import filters, generics, mixins, serializers, viewsets
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.content.models import Exercise, SupportTopic, TalkRequest
from apps.crisis.models import CrisisResource
from apps.professionals.models import Professional

from .permissions import IsAdminRole

User = get_user_model()


class UserRowSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ("id", "email", "role", "is_active")
        read_only_fields = ("id", "email", "role")


class UserListView(generics.ListAPIView):
    queryset = User.objects.order_by("email")
    serializer_class = UserRowSerializer
    permission_classes = [IsAdminRole]
    filter_backends = [filters.SearchFilter]
    search_fields = ["email"]


class UserDetailView(generics.UpdateAPIView):
    """Activate or deactivate. Admin accounts are managed in Django admin only."""
    queryset = User.objects.exclude(role="admin").exclude(is_staff=True)
    serializer_class = UserRowSerializer
    permission_classes = [IsAdminRole]
    http_method_names = ["patch", "options"]


class TalkRowSerializer(serializers.ModelSerializer):
    email = serializers.EmailField(source="user.email", read_only=True)

    class Meta:
        model = TalkRequest
        fields = ("id", "email", "message", "preferred_language", "status", "created_at")


class TalkListView(generics.ListAPIView):
    queryset = TalkRequest.objects.filter(status="pending").select_related("user").order_by("created_at")
    serializer_class = TalkRowSerializer
    permission_classes = [IsAdminRole]


class TalkMatchView(APIView):
    permission_classes = [IsAdminRole]

    def post(self, request, pk):
        talk = get_object_or_404(TalkRequest, pk=pk, status="pending")
        chosen = str(request.data.get("professional_id", ""))
        if not chosen.isdigit():
            return Response({"detail": "professional_id is required."}, status=400)
        talk.matched_professional = get_object_or_404(
            Professional, pk=chosen, verification_status="verified", is_accepting_clients=True)
        talk.status = "matched"
        talk.save(update_fields=["matched_professional", "status"])
        return Response(TalkRowSerializer(talk).data)


def content_viewset(model_class, names, localized=(), lists=()):
    def validate(self, attrs):
        for name in (*localized, *lists):
            if name not in attrs:
                continue
            value = attrs[name]
            kind = list if name in lists else str
            english = value.get("en") if isinstance(value, dict) else None
            if not english or not all(
                    isinstance(v, kind) and (kind is str or all(isinstance(i, str) for i in v))
                    for v in value.values()):
                raise serializers.ValidationError({name: "English text is required."})
        return attrs

    meta = type("Meta", (), {"model": model_class, "fields": ("id", *names)})
    serializer = type(f"{model_class.__name__}Admin", (serializers.ModelSerializer,),
                      {"Meta": meta, "validate": validate})
    # No delete: items are hidden with is_active so history is kept.
    return type(f"{model_class.__name__}AdminViewSet",
                (mixins.ListModelMixin, mixins.CreateModelMixin, mixins.UpdateModelMixin, viewsets.GenericViewSet),
                {"queryset": model_class.objects.all().order_by(
                    "priority" if model_class is CrisisResource else "order", "id"),
                 "serializer_class": serializer, "permission_classes": [IsAdminRole]})


TopicViewSet = content_viewset(SupportTopic, ("section", "title", "body", "order", "is_active"), ("title", "body"))
ExerciseViewSet = content_viewset(
    Exercise, ("category", "title", "description", "steps", "duration_minutes", "order", "is_active"),
    ("title", "description"), ("steps",))
CrisisViewSet = content_viewset(
    CrisisResource, ("name", "phone", "alt_phone", "description", "region", "is_24_7", "priority", "is_active"),
    ("description",))
