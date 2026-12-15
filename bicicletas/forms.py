from django import forms
from .models import Bicicleta


class BicicletaCrearForm(forms.ModelForm):
    """Formulario para registrar una bicicleta nueva."""

    # El límite coincide con el entero positivo admitido por el campo del modelo.
    def clean_stock(self):
        stock = self.cleaned_data["stock"]
        if stock > 2147483647:
            raise forms.ValidationError("El stock excede el máximo permitido.")
        return stock

    class Meta:
        model = Bicicleta
        fields = ["marca", "modelo", "tipo", "aro", "color", "precio", "stock", "descripcion"]
        labels = {"precio": "Precio (CLP)", "aro": "Aro (pulgadas)", "descripcion": "Descripción"}
        # Los atributos HTML ayudan al usuario; la validación real ocurre en Django.
        widgets = {
            "precio": forms.NumberInput(attrs={"min": 1, "step": 1}),
            "stock": forms.NumberInput(attrs={"min": 0, "step": 1}),
            "descripcion": forms.Textarea(attrs={"rows": 3}),
        }
        help_texts = {"precio": "Ingresa el precio en pesos chilenos, sin decimales.",
                      "stock": "Cantidad de unidades disponibles."}


class BicicletaEditarForm(BicicletaCrearForm):
    """Formulario de edición: mismos campos y reglas, con ayuda contextual."""

    class Meta(BicicletaCrearForm.Meta):
        help_texts = {"precio": "Actualiza el precio de venta en pesos chilenos.",
                      "stock": "Indica la cantidad actual de unidades disponibles."}
