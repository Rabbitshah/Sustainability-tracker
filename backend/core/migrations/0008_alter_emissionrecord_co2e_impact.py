from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("core", "0007_uploadedfile_status"),
    ]

    operations = [
        migrations.AlterField(
            model_name="emissionrecord",
            name="co2e_impact",
            field=models.DecimalField(decimal_places=5, default=0, max_digits=12),
        ),
    ]
