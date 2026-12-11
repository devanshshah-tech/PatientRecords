from django.conf import settings


def deployment_mode(request):
    return {'app_name': settings.APP_NAME,
            'preview_mode': settings.PREVIEW_MODE, 'uploads_enabled': settings.CLINICAL_UPLOADS_ENABLED,
            'workspaces_enabled': settings.HOSPITAL_WORKSPACES_ENABLED}
