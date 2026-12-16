from django import forms
from .models import Bicicleta
from .validators import (PRECIO_MIN, PRECIO_MAX, STOCK_MAX, DESCRIPCION_MAX,
                         normalizar_nombre)


class NombreFormField(forms.CharField):
    def to_python(self, value):
        return normalizar_nombre(super().to_python(value))


class BicicletaCrearForm(forms.ModelForm):
    """Registra una bicicleta y aplica las reglas del modelo antes de guardar."""

    marca = NombreFormField(min_length=2, max_length=60)
    modelo = NombreFormField(min_length=1, max_length=100)
    color = NombreFormField(min_length=2, max_length=50)

    class Meta:
        model = Bicicleta
        fields = ["marca", "modelo", "tipo", "aro", "color", "precio", "stock", "descripcion"]
        labels = {"precio": "Precio (CLP)", "aro": "Aro (pulgadas)", "descripcion": "Descripción"}
        widgets = {
            "precio": forms.NumberInput(attrs={"min": PRECIO_MIN, "max": PRECIO_MAX, "step": 1}),
            "stock": forms.NumberInput(attrs={"min": 0, "max": STOCK_MAX, "step": 1}),
            "descripcion": forms.Textarea(attrs={"rows": 3, "maxlength": DESCRIPCION_MAX}),
        }
        help_texts = {
            "precio": "Entre $10.000 y $20.000.000 CLP, sin decimales.",
            "stock": "Entre 0 y 500 unidades por referencia.",
            "descripcion": "Máximo 1.000 caracteres.",
        }


class BicicletaEditarForm(BicicletaCrearForm):
    """La edición aplica las mismas reglas que la creación."""
