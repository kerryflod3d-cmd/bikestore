from rest_framework import serializers
from .models import Bicicleta


class BicicletaSerializer(serializers.ModelSerializer):
    stock = serializers.IntegerField(min_value=0, max_value=2147483647, required=True)

    class Meta:
        model = Bicicleta
        fields = ("id", "marca", "modelo", "tipo", "aro", "color", "precio", "stock", "descripcion", "fecha_registro")
        read_only_fields = ("id", "fecha_registro")
