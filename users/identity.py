"""Consistent account labels for the application and allauth notifications."""
from allauth.core import context

from .access import can_review, can_submit
from .workspace_access import platform_status, workspace_display_role


def display_name(user):
    return user.get_full_name().strip() or 'Your account'


def display_role(user):
    if user.is_active and user.is_staff and user.has_perm('users.change_assistantaccess'):
        return 'Admin'
    if can_review(user):
        return 'Doctor'
    return 'Assistant' if can_submit(user) else 'Access inactive'


def request_display_role(request):
    match = getattr(request, 'resolver_match', None)
    platform = platform_status(request)
    if platform:
        return 'Platform administrator' if platform == 'active' else 'Platform invitation pending'
    hospital_id = match.kwargs.get('hospital_id') if match else None
    return workspace_display_role(request, hospital_id=hospital_id) or display_role(request.user)


def user_display(user):
    request = context.request
    if request and request.user.is_authenticated and request.user.pk == user.pk:
        role = request_display_role(request)
    else:
        role = display_role(user)
    return f'{display_name(user)} ({role})'
