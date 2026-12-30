from django.db import migrations, models

LEGAL_FIELDS = ['privacy_policy', 'terms_and_conditions', 'cancellation_policy', 'model_withdrawal_form']


def copy_legal_documents_to_shop(apps, schema_editor):
    ShopSection = apps.get_model('shop', 'ShopSection')
    Shop = apps.get_model('shop', 'Shop')
    section = ShopSection.objects.order_by('pk').first()
    if section is None:
        return
    values = {name: getattr(section, name) for name in LEGAL_FIELDS}
    Shop.objects.update_or_create(pk=1, defaults=values)


def copy_legal_documents_to_shop_sections(apps, schema_editor):
    ShopSection = apps.get_model('shop', 'ShopSection')
    Shop = apps.get_model('shop', 'Shop')
    shop = Shop.objects.filter(pk=1).first()
    if shop is None:
        return
    values = {name: getattr(shop, name) for name in LEGAL_FIELDS}
    ShopSection.objects.update(**values)


class Migration(migrations.Migration):

    dependencies = [
        ('shop', '0007_shopsection_cancellation_policy_and_more'),
    ]

    operations = [
        migrations.CreateModel(
            name='Shop',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('privacy_policy', models.FileField(upload_to='legal_documents')),
                ('terms_and_conditions', models.FileField(upload_to='legal_documents')),
                ('cancellation_policy', models.FileField(upload_to='legal_documents')),
                ('model_withdrawal_form', models.FileField(upload_to='legal_documents')),
            ],
            options={
                'abstract': False,
            },
        ),
        # Give the fields a default so that reversing the RemoveField operations
        # can add the NOT NULL columns back to existing ShopSection rows.
        migrations.AlterField(
            model_name='shopsection',
            name='privacy_policy',
            field=models.FileField(default='', upload_to='legal_documents'),
        ),
        migrations.AlterField(
            model_name='shopsection',
            name='terms_and_conditions',
            field=models.FileField(default='', upload_to='legal_documents'),
        ),
        migrations.AlterField(
            model_name='shopsection',
            name='cancellation_policy',
            field=models.FileField(default='', upload_to='legal_documents'),
        ),
        migrations.AlterField(
            model_name='shopsection',
            name='model_withdrawal_form',
            field=models.FileField(default='', upload_to='legal_documents'),
        ),
        migrations.RunPython(copy_legal_documents_to_shop, copy_legal_documents_to_shop_sections),
        migrations.RemoveField(
            model_name='shopsection',
            name='privacy_policy',
        ),
        migrations.RemoveField(
            model_name='shopsection',
            name='terms_and_conditions',
        ),
        migrations.RemoveField(
            model_name='shopsection',
            name='cancellation_policy',
        ),
        migrations.RemoveField(
            model_name='shopsection',
            name='model_withdrawal_form',
        ),
    ]
