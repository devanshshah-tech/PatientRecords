"""Operator-only account provisioning; never grants email verification."""
import uuid

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.core.management.base import BaseCommand, CommandError
from django.core.validators import validate_email
from django.db import transaction

from users.models import AuditEvent, AssistantAccess


class Command(BaseCommand):
    help = 'Provision an admin/doctor and a separate one-year assistant invitation.'

    def add_arguments(self, parser):
        parser.add_argument('--doctor-email', required=True)
        parser.add_argument('--assistant-email', '--intern-email', required=True)

    @transaction.atomic
    def handle(self, *args, **options):
        doctor_email = options['doctor_email'].strip().lower()
        assistant_email = options['assistant_email'].strip().lower()
        for email in (doctor_email, assistant_email):
            validate_email(email)
        if doctor_email == assistant_email:
            raise CommandError('Doctor and assistant must be separate accounts.')
        User = get_user_model()

        def account(email):
            matches = list(User.objects.filter(email__iexact=email)[:2])
            if len(matches) > 1:
                raise CommandError('Ambiguous account email; resolve duplicates before provisioning.')
            if matches:
                if not matches[0].is_active:
                    raise CommandError('An account is inactive; review it before provisioning.')
                return matches[0]
            return User.objects.create_user(username='account-' + uuid.uuid4().hex, email=email, password=None)

        doctor, assistant = account(doctor_email), account(assistant_email)
        if assistant.is_staff or assistant.is_superuser or assistant.get_all_permissions():
            raise CommandError('Assistant account already has permissions; review them before provisioning.')
        doctor.is_staff = True
        doctor.save(update_fields=['is_staff'])
        permissions = Permission.objects.filter(content_type__app_label='users',
            codename__in=['compare_patients', 'add_assistantaccess', 'change_assistantaccess',
                'view_assistantaccess', 'delete_assistantaccess', 'view_auditevent'])
        doctor.user_permissions.add(*permissions)
        grant, created = AssistantAccess.objects.get_or_create(email=assistant_email,
            defaults={'reason': 'Operator-authorized local sign-in setup'})
        if grant.revoked:
            raise CommandError('Existing assistant invitation is revoked; extend/reactivate explicitly.')
        AuditEvent.objects.create(actor=doctor, action='account_setup', object_id=str(doctor.pk),
            details={'assistant_user_id': assistant.pk, 'grant_id': grant.pk, 'grant_created': created,
                'reason': 'Operator-authorized admin/doctor and assistant setup'})
        self.stdout.write(self.style.SUCCESS('Admin/doctor permissions and assistant invitation configured. Existing grant dates preserved. Google must verify identity at login.'))
