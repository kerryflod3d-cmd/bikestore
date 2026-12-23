from django.core.validators import MinValueValidator, MaxValueValidator
from django.db import models
from django.db.models.functions import Length, Trim
from django.db.models.lookups import LessThanOrEqual, GreaterThan

class Bicicleta(models.Model):
    """Una referencia del inventario, no una unidad individual."""
    TIPOS = [
        ("mtb", "Mountain Bike"), ("urbana", "Urbana"), ("ruta", "Ruta"),
        ("bmx", "BMX"), ("electrica", "Eléctrica"), ("infantil", "Infantil"),
    ]
    AROS = [(a, f"{a} pulgadas") for a in ("12","14","16","18","20","24","26","27.5","28","29")]
    MAX_PRECIO = 9999999999
    MAX_STOCK = 1000000
    marca = models.CharField(max_length=60)
    modelo = models.CharField(max_length=100)
    tipo = models.CharField(max_length=20, choices=TIPOS)
    aro = models.CharField(max_length=4, choices=AROS)
    color = models.CharField(max_length=50)
    precio = models.DecimalField(max_digits=10, decimal_places=0,
        validators=[MinValueValidator(1), MaxValueValidator(MAX_PRECIO)])
    stock = models.PositiveIntegerField(default=0, validators=[MaxValueValidator(MAX_STOCK)])
    descripcion = models.TextField(blank=True, max_length=1000)
    version = models.PositiveIntegerField(default=1, editable=False)
    fecha_registro = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["marca", "modelo", "pk"]
        verbose_name = "Bicicleta"
        verbose_name_plural = "Bicicletas"
        constraints = [
            models.CheckConstraint(condition=models.Q(precio__gt=0), name="bicicleta_precio_positivo"),
            models.CheckConstraint(condition=models.Q(stock__gte=0, stock__lte=1000000), name="bicicleta_stock_rango"),
            models.CheckConstraint(condition=models.Q(precio__lte=9999999999), name="bicicleta_precio_maximo"),
            models.CheckConstraint(condition=models.Q(tipo__in=["mtb","urbana","ruta","bmx","electrica","infantil"]), name="bicicleta_tipo_valido"),
            models.CheckConstraint(condition=models.Q(aro__in=["12","14","16","18","20","24","26","27.5","28","29"]), name="bicicleta_aro_valido"),
            models.CheckConstraint(condition=models.Q(version__gte=1), name="bicicleta_version_valida"),
            models.CheckConstraint(condition=LessThanOrEqual(Length("descripcion"), 1000), name="bicicleta_descripcion_max"),
            models.CheckConstraint(condition=LessThanOrEqual(Length("marca"),60) & LessThanOrEqual(Length("modelo"),100) & LessThanOrEqual(Length("color"),50), name="bicicleta_textos_max"),
            models.CheckConstraint(condition=GreaterThan(Length(Trim("marca")),0) & GreaterThan(Length(Trim("modelo")),0) & GreaterThan(Length(Trim("color")),0), name="bicicleta_textos_trim"),
            models.CheckConstraint(condition=~models.Q(marca="") & ~models.Q(modelo="") & ~models.Q(color=""), name="bicicleta_texto_requerido"),
        ]
        indexes = [models.Index(fields=["tipo", "stock"], name="bicicleta_tipo_stock_idx")]

    def __str__(self):
        return f"{self.marca} {self.modelo}"

class Operacion(models.Model):
    """Bitácora de cambios de aplicación, conserva evidencia incluso al eliminar."""
    ACCIONES = [("crear","Creación"),("editar","Edición"),("eliminar","Eliminación")]
    referencia = models.PositiveBigIntegerField(db_index=True)
    nombre = models.CharField(max_length=161)
    accion = models.CharField(max_length=10, choices=ACCIONES)
    antes = models.JSONField(default=dict)
    despues = models.JSONField(default=dict)
    fecha = models.DateTimeField(auto_now_add=True)
    origen = models.CharField(max_length=10, choices=[("web","Web"),("api","API"),("demo","Demo")])
    class Meta:
        ordering = ["-fecha","-pk"]

class SolicitudCreacion(models.Model):
    """Una clave por intención de creación; conserva respuesta incluso tras eliminar."""
    clave = models.UUIDField(primary_key=True, editable=False)
    huella = models.CharField(max_length=64)
    respuesta = models.JSONField(default=dict)
    fecha = models.DateTimeField(auto_now_add=True)
