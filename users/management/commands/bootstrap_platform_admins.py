import os

from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError
from django.core.validators import validate_email
from django.db import transaction

from users.models import PlatformAdministrator


class Command(BaseCommand):
    help = 'Register initial platform administrator enrollments from private environment configuration.'

    def handle(self, *args, **options):
        emails = {email.strip().lower() for email in
                  os.getenv('PLATFORM_SUPERADMIN_EMAILS', '').split(',') if email.strip()}
        if len(emails) != 2:
            raise CommandError('Configure the two initial addresses in PLATFORM_SUPERADMIN_EMAILS.')
        try:
            for email in emails:
                validate_email(email)
        except ValidationError:
            raise CommandError('Invalid platform administrator email configuration.') from None
        with transaction.atomic():
            for email in sorted(emails):
                PlatformAdministrator.objects.get_or_create(email=email)
        self.stdout.write(self.style.SUCCESS('Initial platform administrator enrollments are registered.'))
