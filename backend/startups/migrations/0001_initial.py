from django.db import migrations, models

class Migration(migrations.Migration):
    initial = True
    dependencies = []
    operations = [
        migrations.CreateModel(name='Technology', fields=[('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')), ('name', models.CharField(max_length=80, unique=True)), ('category', models.CharField(max_length=40))]),
        migrations.CreateModel(name='Startup', fields=[('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')), ('name', models.CharField(max_length=120, unique=True)), ('industry', models.CharField(max_length=80)), ('location', models.CharField(max_length=100)), ('description', models.TextField()), ('website', models.URLField(blank=True)), ('is_verified', models.BooleanField(default=False)), ('technologies', models.ManyToManyField(related_name='startups', to='startups.technology'))]),
    ]
