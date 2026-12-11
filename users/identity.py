"""Consistent account labels for the application and allauth notifications."""
from allauth.core import context

from .access import can_review, can_submit
from .workspace_access import platform_status, workspace_display_role


def display_name(user):
    return user.get_full_name().strip() or 'Your account'


def display_role(user):
    if can_review(user):
        return 'Doctor/Admin'
    return 'Assistant' if can_submit(user) else 'Access inactive'


def user_display(user):
    role = display_role(user)
    request = context.request
    if request and request.user.is_authenticated and request.user.pk == user.pk:
        platform = platform_status(request)
        if platform:
            role = 'Platform administrator' if platform == 'active' else 'Platform invitation pending'
        else:
            role = workspace_display_role(request) or role
    return f'{display_name(user)} ({role})'
