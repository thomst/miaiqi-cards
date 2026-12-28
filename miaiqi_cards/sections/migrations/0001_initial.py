import django.db.models.deletion
from django.db import migrations, models


def move_content_types(apps, schema_editor, old_app, new_app):
    ContentType = apps.get_model('contenttypes', 'ContentType')
    ContentType.objects.filter(
        app_label=old_app,
        model__in=['textsection', 'footersection'],
    ).update(app_label=new_app)


def forwards(apps, schema_editor):
    move_content_types(apps, schema_editor, 'website', 'sections')


def backwards(apps, schema_editor):
    move_content_types(apps, schema_editor, 'sections', 'website')


class Migration(migrations.Migration):

    initial = True

    dependencies = [
        ('contenttypes', '0002_remove_content_type_name'),
        ('simple_page', '0001_initial'),
        ('website', '0007_move_sections_to_sections_app'),
    ]

    operations = [
        migrations.SeparateDatabaseAndState(
            state_operations=[
                migrations.CreateModel(
                    name='FooterSection',
                    fields=[
                        ('section_ptr', models.OneToOneField(auto_created=True, on_delete=django.db.models.deletion.CASCADE, parent_link=True, primary_key=True, serialize=False, to='simple_page.section')),
                        ('name', models.CharField(blank=True, max_length=100)),
                        ('body', models.TextField(blank=True)),
                    ],
                    bases=('simple_page.section',),
                ),
                migrations.CreateModel(
                    name='TextSection',
                    fields=[
                        ('section_ptr', models.OneToOneField(auto_created=True, on_delete=django.db.models.deletion.CASCADE, parent_link=True, primary_key=True, serialize=False, to='simple_page.section')),
                        ('title', models.CharField(max_length=255)),
                        ('body', models.TextField(blank=True)),
                    ],
                    bases=('simple_page.section',),
                ),
            ],
            database_operations=[
                migrations.RunSQL(
                    sql='ALTER TABLE website_textsection RENAME TO sections_textsection',
                    reverse_sql='ALTER TABLE sections_textsection RENAME TO website_textsection',
                ),
                migrations.RunSQL(
                    sql='ALTER TABLE website_footersection RENAME TO sections_footersection',
                    reverse_sql='ALTER TABLE sections_footersection RENAME TO website_footersection',
                ),
            ],
        ),
        migrations.RunPython(forwards, backwards),
    ]
