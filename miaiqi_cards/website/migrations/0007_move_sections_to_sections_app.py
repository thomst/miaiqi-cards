from django.db import migrations


class Migration(migrations.Migration):
    """
    Hands TextSection and FooterSection over to the `sections` app.
    The tables are kept and renamed by sections.0001_initial.
    """

    dependencies = [
        ('website', '0006_delete_welcomesection'),
    ]

    operations = [
        migrations.SeparateDatabaseAndState(
            state_operations=[
                migrations.DeleteModel(
                    name='FooterSection',
                ),
                migrations.DeleteModel(
                    name='TextSection',
                ),
            ],
        ),
    ]
