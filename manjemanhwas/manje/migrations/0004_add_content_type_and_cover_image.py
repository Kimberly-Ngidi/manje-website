from django.db import migrations, models


def set_existing_content_type(apps, schema_editor):
    # Use the historical model to perform safe data migration
    Series = apps.get_model('manje', 'Series')
    # Set existing NULL/empty content_type values to 'manga'
    Series.objects.filter(content_type__isnull=True).update(content_type='manga')


class Migration(migrations.Migration):

    dependencies = [
        ('manje', '0003_chapter_deleted_at_chapter_deleted_by_and_more'),
    ]

    operations = [
        # Add content_type as nullable so SQLite can add the column safely.
        migrations.AddField(
            model_name='series',
            name='content_type',
            field=models.CharField(max_length=20, null=True, blank=True),
        ),
        # Add cover_image as nullable ImageField (blank allowed).
        migrations.AddField(
            model_name='series',
            name='cover_image',
            field=models.ImageField(upload_to='covers/', null=True, blank=True),
        ),
        # Data migration: set existing rows content_type to 'manga'
        migrations.RunPython(set_existing_content_type, reverse_code=migrations.RunPython.noop),
        # NOTE: We intentionally leave content_type nullable to keep this
        # migration safe for SQLite. If you later want to make it non-nullable
        # and set a model default, create a follow-up migration that alters
        # the field after ensuring all rows have a non-null value.
    ]
from django.db import migrations, models


def set_existing_content_type_to_manga(apps, schema_editor):
    # Use the historical model
    Series = apps.get_model('manje', 'Series')
    # Set content_type='manga' for rows where it's NULL or empty
    for s in Series.objects.filter(content_type__isnull=True) | Series.objects.filter(content_type=''):
        s.content_type = 'manga'
        s.save(update_fields=['content_type'])


class Migration(migrations.Migration):

    dependencies = [
        ('manje', '0003_chapter_deleted_at_chapter_deleted_by_and_more'),
    ]

    operations = [
        # 1) Add the new content_type column as NULLABLE so SQLite can add it
        migrations.AddField(
            model_name='series',
            name='content_type',
            field=models.CharField(max_length=20, null=True),
        ),
        # 2) Add cover_image as nullable (text path) — safe for SQLite
        migrations.AddField(
            model_name='series',
            name='cover_image',
            field=models.ImageField(upload_to='covers/', null=True, blank=True),
        ),
        # 3) Data migration: set existing NULL content_type values to 'manga'
        migrations.RunPython(set_existing_content_type_to_manga, reverse_code=migrations.RunPython.noop),
        # 4) Make content_type non-nullable and set a default for future rows.
        #    We set default='story' to match the model's normal default; the
        #    data migration above ensures existing rows have a value ('manga').
        migrations.AlterField(
            model_name='series',
            name='content_type',
            field=models.CharField(max_length=20, default='story'),
        ),
    ]
