from datetime import timedelta

from django.core.management import call_command
from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from django.test import TransactionTestCase
from django.utils import timezone


class AssistantRoleMigrationTests(TransactionTestCase):
    old_version = "0011_configure_original_capture_doctors"
    new_version = "0012_rename_assistant_role"

    def migrate(self, version):
        call_command("migrate", "users", version, interactive=False, verbosity=0)
        return MigrationExecutor(connection).loader.project_state([
            ("users", version),
            ("auth", "0012_alter_user_first_name_max_length"),
            ("contenttypes", "0002_remove_content_type_name"),
        ]).apps

    def test_rename_preserves_records_and_grants_in_both_directions(self):
        self.addCleanup(self.migrate, self.new_version)
        before = self.migrate(self.old_version)
        user = before.get_model("auth", "User").objects.create(username="synthetic")
        hospital = before.get_model("users", "Hospital").objects.create(name="Synthetic Hospital")
        member_model = before.get_model("users", "HospitalMembership")
        staff = member_model.objects.create(hospital=hospital, user=user, role="intern")
        doctor_user = before.get_model("auth", "User").objects.create(username="synthetic-doctor")
        doctor = member_model.objects.create(hospital=hospital, user=doctor_user, role="doctor", can_treat=True)
        invite = before.get_model("users", "HospitalInvitation").objects.create(
            hospital=hospital, email="invitee@example.test", role="intern",
        )
        event = before.get_model("users", "HospitalEvent").objects.create(
            hospital=hospital, name="Synthetic OPD", kind="opd",
        )
        started = timezone.now()
        expires = started + timedelta(days=14)
        rotation = before.get_model("users", "HospitalAssignment").objects.create(
            event=event, doctor=doctor, intern=staff, starts_at=started, ends_at=expires,
        )
        grant = before.get_model("users", "InternAccess").objects.create(
            email="synthetic@example.test", batch="2026-2027", starts_at=started, expires_at=expires,
            revoked=True, reason="Synthetic reason",
        )
        content_type = before.get_model("contenttypes", "ContentType").objects.get(
            app_label="users", model="internaccess",
        )
        permission = before.get_model("auth", "Permission").objects.get(
            content_type=content_type, codename="change_internaccess",
        )
        group = before.get_model("auth", "Group").objects.create(name="Synthetic reviewer group")
        group.permissions.add(permission)
        doctor_user.user_permissions.add(permission)
        patient = before.get_model("users", "Patient").objects.create(patient_id="000001", hospital=hospital)
        visit = before.get_model("users", "Visit").objects.create(
            patient=patient, submitted_by=user, treating_doctor=doctor, case_year="2026",
            consent_confirmed=True, details={"name_of_intern": "Synthetic name", "diagnosis": "Synthetic reason"},
        )
        photo = before.get_model("users", "Photo").objects.create(
            visit=visit, image="photos/synthetic.jpg", size_bytes=1,
        )
        audit = before.get_model("users", "AuditEvent").objects.create(
            actor=doctor_user, action="account_setup", details={"intern_user_id": user.pk, "reason": "Synthetic reason"},
        )

        for version, role, access_model in (
            (self.new_version, "assistant", "AssistantAccess"),
            (self.old_version, "intern", "InternAccess"),
        ):
            current = self.migrate(version)
            stored_grant = current.get_model("users", access_model).objects.get(pk=grant.pk)
            self.assertEqual(
                (stored_grant.starts_at, stored_grant.expires_at, stored_grant.revoked, stored_grant.batch,
                 stored_grant.email, stored_grant.reason),
                (started, expires, True, "2026-2027", "synthetic@example.test", "Synthetic reason"),
            )
            self.assertEqual(current.get_model("users", "HospitalMembership").objects.get(pk=staff.pk).role, role)
            self.assertEqual(current.get_model("users", "HospitalInvitation").objects.get(pk=invite.pk).role, role)
            stored_rotation = current.get_model("users", "HospitalAssignment").objects.get(pk=rotation.pk)
            self.assertEqual(getattr(stored_rotation, f"{role}_id"), staff.pk)
            self.assertEqual(stored_rotation.doctor_id, doctor.pk)
            stored_type = current.get_model("contenttypes", "ContentType").objects.get(pk=content_type.pk)
            self.assertEqual(stored_type.model, f"{role}access")
            stored_permission = current.get_model("auth", "Permission").objects.get(pk=permission.pk)
            self.assertEqual(stored_permission.codename, f"change_{role}access")
            self.assertEqual(stored_permission.content_type_id, content_type.pk)
            self.assertTrue(current.get_model("auth", "Group").objects.get(pk=group.pk)
                            .permissions.filter(pk=permission.pk).exists())
            self.assertTrue(current.get_model("auth", "User").objects.get(pk=doctor_user.pk)
                            .user_permissions.filter(pk=permission.pk).exists())
            stored_visit = current.get_model("users", "Visit").objects.get(pk=visit.pk)
            self.assertEqual(stored_visit.details, {f"name_of_{role}": "Synthetic name", "diagnosis": "Synthetic reason"})
            self.assertEqual(stored_visit.submitted_by_id, user.pk)
            self.assertEqual(current.get_model("users", "Photo").objects.get(pk=photo.pk).image.name, "photos/synthetic.jpg")
            self.assertEqual(current.get_model("users", "AuditEvent").objects.get(pk=audit.pk).details,
                             {f"{role}_user_id": user.pk, "reason": "Synthetic reason"})
