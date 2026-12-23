from django import forms
from .models import Bicicleta

class BicicletaCrearForm(forms.ModelForm):
    """Fuente única de validación para las pantallas y la API."""
    class Meta:
        model = Bicicleta
        fields = ["marca", "modelo", "tipo", "aro", "color", "precio", "stock", "descripcion"]
        labels = {"precio": "Precio (CLP)", "aro": "Aro (pulgadas)", "descripcion": "Descripción"}
        widgets = {
            "marca": forms.TextInput(attrs={"placeholder": "Ej. Trek", "autocomplete": "off", "list": "marcas-existentes"}),
            "modelo": forms.TextInput(attrs={"placeholder": "Ej. Marlin 5", "autocomplete": "off"}),
            "color": forms.TextInput(attrs={"placeholder": "Ej. Negro mate"}),
            "precio": forms.NumberInput(attrs={"min": 1, "max": Bicicleta.MAX_PRECIO, "step": 1, "placeholder": "399990", "inputmode": "numeric"}),
            "stock": forms.NumberInput(attrs={"min": 0, "max": Bicicleta.MAX_STOCK, "step": 1, "inputmode": "numeric"}),
            "descripcion": forms.Textarea(attrs={"rows": 5, "placeholder": "Características, materiales o detalles del modelo…", "maxlength": 1000}),
        }
        help_texts = {"precio": "Pesos chilenos, sin decimales.", "stock": "Unidades disponibles.", "descripcion": "Opcional · máximo 1.000 caracteres."}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["tipo"].choices = [("", "Selecciona una categoría")] + Bicicleta.TIPOS
        self.fields["aro"].choices = [("", "Selecciona el tamaño")] + Bicicleta.AROS

    def clean(self):
        data = super().clean()
        for name in ("marca","modelo","color"):
            if isinstance(data.get(name), str):
                data[name] = " ".join(data[name].split())
                if not data[name]:
                    self.add_error(name, "Completa este campo.")
        return data

class BicicletaEditarForm(BicicletaCrearForm):
    class Meta(BicicletaCrearForm.Meta):
        help_texts = {**BicicletaCrearForm.Meta.help_texts,
                      "precio": "Actualiza el precio de venta en CLP.",
                      "stock": "Cantidad disponible tras el ajuste."}
