from django.db import migrations, models

class Migration(migrations.Migration):
    dependencies = [('startups', '0002_startup_owner')]
    operations = [
        migrations.AddField(model_name='startup', name='services', field=models.TextField(blank=True)),
        migrations.AddField(model_name='startup', name='logo_data', field=models.BinaryField(null=True, editable=False)),
        migrations.AddField(model_name='startup', name='logo_name', field=models.CharField(max_length=120, blank=True, editable=False)),
        migrations.AddField(model_name='startup', name='portfolio_data', field=models.BinaryField(null=True, editable=False)),
        migrations.AddField(model_name='startup', name='portfolio_name', field=models.CharField(max_length=120, blank=True, editable=False)),
    ]
