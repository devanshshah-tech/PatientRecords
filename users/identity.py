"""Consistent account labels for the application and allauth notifications."""
from django.conf import settings

from .access import can_review, can_submit


def display_name(user):
    return user.get_full_name().strip() or 'Your account'


def display_role(user):
    if can_review(user):
        return 'Doctor/Admin'
    return 'Intern' if can_submit(user) else 'Access inactive'


def user_display(user):
    role = display_role(user)
    if settings.HOSPITAL_WORKSPACES_ENABLED and role == 'Access inactive':
        return display_name(user)
    return f'{display_name(user)} ({role})'
