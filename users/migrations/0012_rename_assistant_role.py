import django.db.models.deletion
import django.db.models.functions.text
from django.db import migrations, models


def rename_detail_key(rows, source, target):
    last_pk = None
    while True:
        batch_query = rows.filter(details__has_key=source).only("pk", "details").order_by("pk")
        if last_pk is not None:
            batch_query = batch_query.filter(pk__gt=last_pk)
        batch = list(batch_query[:250])
        if not batch:
            return
        for row in batch:
            value = row.details.pop(source)
            if target in row.details and row.details[target] != value:
                raise ValueError("Conflicting assistant fields in a record. Resolve the conflict before migrating.")
            row.details[target] = value
        rows.bulk_update(batch, ["details"])
        last_pk = batch[-1].pk


def rename_role(apps, schema_editor, source, target):
    database = schema_editor.connection.alias
    for model in ("HospitalMembership", "HospitalInvitation"):
        apps.get_model("users", model).objects.using(database).filter(role=source).update(role=target)

    types = apps.get_model("contenttypes", "ContentType").objects.using(database)
    content_types = list(types.filter(app_label="users", model__in=[f"{source}access", f"{target}access"]))
    if len(content_types) > 1:
        raise ValueError("Conflicting access content types. Resolve the conflict before migrating.")
    if content_types:
        content_type = content_types[0]
        if content_type.model != f"{target}access":
            types.filter(pk=content_type.pk).update(model=f"{target}access")
        permissions = apps.get_model("auth", "Permission").objects.using(database).filter(content_type=content_type)
        for action in ("add", "change", "delete", "view"):
            permissions.filter(codename=f"{action}_{source}access").update(
                codename=f"{action}_{target}access", name=f"Can {action} {target} access",
            )

    visits = apps.get_model("users", "Visit").objects.using(database)
    rename_detail_key(visits, f"name_of_{source}", f"name_of_{target}")
    setup_events = apps.get_model("users", "AuditEvent").objects.using(database).filter(action="account_setup")
    rename_detail_key(setup_events, f"{source}_user_id", f"{target}_user_id")


def forwards(apps, schema_editor):
    rename_role(apps, schema_editor, "intern", "assistant")


def backwards(apps, schema_editor):
    rename_role(apps, schema_editor, "assistant", "intern")


class Migration(migrations.Migration):

    dependencies = [
        ("users", "0011_configure_original_capture_doctors"),
        ("auth", "0012_alter_user_first_name_max_length"),
        ("contenttypes", "0002_remove_content_type_name"),
    ]

    operations = [
        migrations.RenameModel(
            old_name="InternAccess",
            new_name="AssistantAccess",
        ),
        migrations.RemoveConstraint(
            model_name="assistantaccess",
            name="unique_intern_email_casefold",
        ),
        migrations.RenameField(
            model_name="hospitalassignment",
            old_name="intern",
            new_name="assistant",
        ),
        migrations.AlterField(
            model_name="hospitalassignment",
            name="assistant",
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.PROTECT,
                related_name="assistant_assignments",
                to="users.hospitalmembership",
            ),
        ),
        migrations.AlterField(
            model_name="hospitalinvitation",
            name="role",
            field=models.CharField(
                choices=[
                    ("owner", "Hospital administrator"),
                    ("manager", "Hospital access manager"),
                    ("doctor", "Doctor"),
                    ("assistant", "Assistant"),
                ],
                max_length=12,
            ),
        ),
        migrations.AlterField(
            model_name="hospitalmembership",
            name="role",
            field=models.CharField(
                choices=[
                    ("owner", "Hospital administrator"),
                    ("manager", "Hospital access manager"),
                    ("doctor", "Doctor"),
                    ("assistant", "Assistant"),
                ],
                max_length=12,
            ),
        ),
        migrations.AddConstraint(
            model_name="assistantaccess",
            constraint=models.UniqueConstraint(
                django.db.models.functions.text.Lower("email"),
                name="unique_assistant_email_casefold",
            ),
        ),
        migrations.AlterModelOptions(
            name="assistantaccess",
            options={"verbose_name_plural": "assistant access grants"},
        ),
        migrations.RunPython(forwards, backwards),
    ]
