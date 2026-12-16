from django.db import migrations, models
from django.db.models import Count, Q
import django.core.validators


def comprobar_datos(apps, schema_editor):
    """Detenerse antes de tocar el esquema si existen datos incompatibles."""
    Bicicleta = apps.get_model("bicicletas", "Bicicleta")
    qs = Bicicleta.objects.using(schema_editor.connection.alias)
    fuera = list(qs.filter(Q(precio__lt=10000) | Q(precio__gt=20000000) |
                           Q(stock__lt=0) | Q(stock__gt=500)).values_list("pk", flat=True)[:20])
    if fuera:
        raise RuntimeError(f"Corrige precio/stock de las bicicletas ID {fuera} antes de migrar. No se modificaron datos.")
    campos = ("marca", "modelo", "tipo", "aro", "color")
    repetidas = qs.order_by().values(*campos).annotate(total=Count("pk")).filter(total__gt=1)
    if repetidas.exists():
        raise RuntimeError("Hay referencias duplicadas. Resuelvelas antes de migrar. No se modificaron datos.")
    for bici in qs.iterator():
        for campo, minimo in (("marca", 2), ("modelo", 1), ("color", 2)):
            valor = getattr(bici, campo)
            if valor != " ".join(valor.split()) or len(valor) < minimo or not any(c.isalnum() for c in valor):
                raise RuntimeError(f"Corrige el campo {campo} de la bicicleta ID {bici.pk} antes de migrar.")
        if len(bici.descripcion) > 1000:
            raise RuntimeError(f"Reduce la descripcion de la bicicleta ID {bici.pk} antes de migrar.")


class Migration(migrations.Migration):
    dependencies = [("bicicletas", "0002_sesionusuario")]
    operations = [
        migrations.RunPython(comprobar_datos, migrations.RunPython.noop),
        migrations.AlterField(model_name="bicicleta", name="marca", field=models.CharField(max_length=60, validators=[django.core.validators.MinLengthValidator(2), django.core.validators.RegexValidator(regex=r"[^\W_]", message="Introduce al menos una letra o un número.")])),
        migrations.AlterField(model_name="bicicleta", name="modelo", field=models.CharField(max_length=100, validators=[django.core.validators.MinLengthValidator(1), django.core.validators.RegexValidator(regex=r"[^\W_]", message="Introduce al menos una letra o un número.")])),
        migrations.AlterField(model_name="bicicleta", name="color", field=models.CharField(max_length=50, validators=[django.core.validators.MinLengthValidator(2), django.core.validators.RegexValidator(regex=r"[^\W_]", message="Introduce al menos una letra o un número.")])),
        migrations.AlterField(model_name="bicicleta", name="precio", field=models.DecimalField(max_digits=10, decimal_places=0, validators=[django.core.validators.MinValueValidator(10000), django.core.validators.MaxValueValidator(20000000)])),
        migrations.AlterField(model_name="bicicleta", name="stock", field=models.PositiveIntegerField(default=0, validators=[django.core.validators.MaxValueValidator(500)])),
        migrations.AlterField(model_name="bicicleta", name="descripcion", field=models.TextField(blank=True, max_length=1000)),
        migrations.AddConstraint(model_name="bicicleta", constraint=models.CheckConstraint(condition=Q(precio__gte=10000, precio__lte=20000000), name="bicicleta_precio_rango")),
        migrations.AddConstraint(model_name="bicicleta", constraint=models.CheckConstraint(condition=Q(stock__gte=0, stock__lte=500), name="bicicleta_stock_rango")),
        migrations.AddConstraint(model_name="bicicleta", constraint=models.UniqueConstraint(fields=("marca", "modelo", "tipo", "aro", "color"), name="bicicleta_referencia_unica", violation_error_message="Ya existe una bicicleta con la misma marca, modelo, tipo, aro y color.")),
    ]
