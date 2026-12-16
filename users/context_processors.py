from django.conf import settings
from django.utils.functional import lazy

from .identity import request_display_role


def signed_in_identity(request):
    if not getattr(request, 'user', None) or not request.user.is_authenticated:
        return {}
    return {'signed_in_role': lazy(request_display_role, str)(request)}


def deployment_mode(request):
    return {'app_name': settings.APP_NAME,
            'preview_mode': settings.PREVIEW_MODE, 'uploads_enabled': settings.CLINICAL_UPLOADS_ENABLED,
            'workspaces_enabled': settings.HOSPITAL_WORKSPACES_ENABLED}
