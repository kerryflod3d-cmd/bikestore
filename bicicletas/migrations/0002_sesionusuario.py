from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ("bicicletas", "0001_initial"),
    ]
    operations = [
        migrations.CreateModel(
            name="SesionUsuario",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("session_key", models.CharField(editable=False, max_length=40, unique=True)),
                ("creada", models.DateTimeField(auto_now_add=True)),
                ("expira", models.DateTimeField()),
                ("revocada", models.DateTimeField(blank=True, null=True)),
                ("usuario", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="sesiones_bikestore", to=settings.AUTH_USER_MODEL)),
            ],
            options={"ordering": ["-creada"], "verbose_name": "Sesión de usuario", "verbose_name_plural": "Sesiones de usuario"},
        ),
    ]
