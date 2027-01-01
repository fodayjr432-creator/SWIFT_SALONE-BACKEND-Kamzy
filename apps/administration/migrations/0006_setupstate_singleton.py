from django.db import migrations


def _ensure_singleton(apps, schema_editor):
    schema_editor.execute(
        """
        INSERT INTO public.setup_state
            (id, is_setup_required, setup_in_progress, version, created_at, updated_at)
        VALUES (1, true, false, 1, now(), now())
        ON CONFLICT (id) DO NOTHING
        """
    )


def _noop(apps, schema_editor):
    pass


class Migration(migrations.Migration):
    dependencies = [
        ("administration", "0005_setupattempt"),
    ]

    operations = [
        migrations.RunPython(_ensure_singleton, _noop),
    ]