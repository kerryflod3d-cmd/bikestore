
from django.conf import settings
from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator, MinLengthValidator
from .validators import (PRECIO_MIN, PRECIO_MAX, STOCK_MAX, DESCRIPCION_MAX,
                         CAMPOS_REFERENCIA, MENSAJE_DUPLICADO, texto_con_alfanumerico)


class Bicicleta(models.Model):

    # Catálogos de valores permitidos para formularios y serializadores.
    TIPOS = [
        ("mtb", "Mountain Bike"),
        ("urbana", "Urbana"),
        ("ruta", "Ruta"),
        ("bmx", "BMX"),
        ("electrica", "Eléctrica"),
        ("infantil", "Infantil"),
    ]

    AROS = [
        ("12", "12 pulgadas"),
        ("14", "14 pulgadas"),
        ("16", "16 pulgadas"),
        ("18", "18 pulgadas"),
        ("20", "20 pulgadas"),
        ("24", "24 pulgadas"),
        ("26", "26 pulgadas"),
        ("27.5", "27.5 pulgadas"),
        ("28", "28 pulgadas"),
        ("29", "29 pulgadas"),
    ]

    marca = models.CharField(max_length=60, validators=[MinLengthValidator(2), texto_con_alfanumerico])
    modelo = models.CharField(max_length=100, validators=[MinLengthValidator(1), texto_con_alfanumerico])

    tipo = models.CharField(
        max_length=20,
        choices=TIPOS
    )

    # El aro se guarda como texto para admitir medidas como 27.5.
    aro = models.CharField(
        max_length=4,
        choices=AROS
    )

    color = models.CharField(max_length=50, validators=[MinLengthValidator(2), texto_con_alfanumerico])

    # El precio se almacena en pesos chilenos enteros y debe ser positivo.
    precio = models.DecimalField(
        max_digits=10,
        decimal_places=0,
        validators=[MinValueValidator(PRECIO_MIN), MaxValueValidator(PRECIO_MAX)]
    )

    stock = models.PositiveIntegerField(default=0, validators=[MaxValueValidator(STOCK_MAX)])

    descripcion = models.TextField(blank=True, max_length=DESCRIPCION_MAX)

    fecha_registro = models.DateTimeField(
        auto_now_add=True
    )

    class Meta:
        ordering = ["marca", "modelo"]
        verbose_name = "Bicicleta"
        verbose_name_plural = "Bicicletas"

        # Las restricciones SQL protegen también las escrituras que no pasan por formularios.
        constraints = [
            models.CheckConstraint(
                condition=models.Q(precio__gt=0),
                name="bicicleta_precio_positivo"
            ),
            models.CheckConstraint(condition=models.Q(precio__gte=PRECIO_MIN, precio__lte=PRECIO_MAX), name="bicicleta_precio_rango"),
            models.CheckConstraint(condition=models.Q(stock__gte=0, stock__lte=STOCK_MAX), name="bicicleta_stock_rango"),
            models.UniqueConstraint(fields=CAMPOS_REFERENCIA, name="bicicleta_referencia_unica", violation_error_message=MENSAJE_DUPLICADO)
        ]

    def __str__(self):
        return f"{self.marca} {self.modelo}"


class SesionUsuario(models.Model):
    """Registro administrativo de sesiones web; nunca exponer session_key al cliente."""
    # Cada sesión pertenece a una cuenta; al eliminarla se eliminan sus registros.
    usuario = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
                                related_name="sesiones_bikestore")
    session_key = models.CharField(max_length=40, unique=True, editable=False)
    creada = models.DateTimeField(auto_now_add=True)
    expira = models.DateTimeField()
    # Un valor nulo indica que no hubo revocación explícita.
    revocada = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-creada"]
        verbose_name = "Sesión de usuario"
        verbose_name_plural = "Sesiones de usuario"

    def __str__(self):
        return f"Sesión {self.pk} de {self.usuario}"
